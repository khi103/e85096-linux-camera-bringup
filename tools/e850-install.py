#!/usr/bin/env python3
"""Assemble the E850-96 OV5647 payload on an unprivileged Linux host."""

import argparse
import concurrent.futures
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import runpy
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
PROFILE = BASE / "release" / "ov5647"
DESKTOP = TOOLS / "desktop"
MANIFESTS = {
    "sources.json": "e11631e14866aa02b044f1cf860c4bee2b40b19e7fbb0ebd851cc8ce3c079f13",
    "host-inputs.json": "6ff1d2c743b1bfba8041f0c7345a590704611b06f1e0f9f02ac929f5f777ab7c",
    "debian.tsv": "0f4d2cccc779fbfd458d4606e7d010a676eba0a37a70a6a6a477fabfbe0c4dea",
    "packages.tsv": "b8e7baed6e5104320738cb601a53cd08ec266994c399261e191852afc7dc0b6e",
    "camera.json": "554c568d95fd7bde67958c3605edc1cc5407f4205f1000786b96099f3c1816d3",
    "initramfs-files.tsv": "177001fe028d5d81130c221e78b025ca8eee56851c3a39a02041671159c8d5cb",
    "services.tsv": "8e0f19c34b4daf10cd6f2aefe4977f25e549d825f1788caad512668cc4996eb7",
}
ALLOWED = {"deb.debian.org", "gitlab.com", "raw.githubusercontent.com",
           "ports.ubuntu.com", "pkgs.tailscale.com"}
REMOTE = {"iptables", "libip4tc2", "libip6tc2", "libxtables12"}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def regular(path):
    return (path.resolve(strict=True) == path.absolute()
            and stat.S_ISREG(path.lstat().st_mode))


def inside(name):
    p = PurePosixPath(name)
    need(str(p) == name and name and not p.is_absolute() and ".." not in p.parts
         and re.fullmatch(r"[A-Za-z0-9_@./+~-]+", name) and name != ".", "잘못된 경로")
    return name


def read_profile(name):
    p = PROFILE / name
    need(regular(p), name)
    data = p.read_bytes()
    need(sha(data) == MANIFESTS[name], "배포 목록 불일치 " + name)
    return data


def table(name):
    return list(csv.DictReader(io.StringIO(read_profile(name).decode()), delimiter="\t"))


def inputs():
    files = {}
    for name in ("sources.json", "host-inputs.json"):
        for key, value in json.loads(read_profile(name)).items():
            need(key not in files, key)
            files[key] = value
    system = {row["package"]: (row["version"], row["architecture"])
              for row in table("packages.tsv")}
    debs = {}
    for row in table("debian.tsv"):
        name = row["package"]
        need(name not in debs, "중복 패키지 " + name)
        if name in system:
            need((row["version"], row["architecture"]) == system[name], name)
        url = row["url"]
        key = "debs/" + url.rsplit("/", 1)[1]
        need(key not in files and key.endswith(".deb"), key)
        debs[name] = key
        files[key] = dict(url=url, bytes=int(row["bytes"]), sha256=row["sha256"])
    need(len(system) == 375 and set(debs) == system.keys() | REMOTE
         and len(debs) == 377 and len(files) == 401, "패키지 구성")
    for name, entry in files.items():
        inside(name)
        url = urlsplit(entry["url"])
        need(url.scheme == "https" and url.netloc in ALLOWED and not url.query
             and not url.fragment and 0 < entry["bytes"] <= 64 * 1024**2
             and re.fullmatch("[0-9a-f]{64}", entry["sha256"]), name)
    return files, debs, system


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def check(path, key, pin):
    need(regular(path) and path.stat().st_size == pin["bytes"], "길이 또는 경로 " + key)
    with path.open("rb") as stream:
        need(hashlib.file_digest(stream, "sha256").hexdigest() == pin["sha256"],
             "해시 불일치 " + key)


def obtain(cache, key, pin, offline):
    dest = cache / pin["sha256"]
    if not os.path.lexists(dest):
        need(not offline, "오프라인 입력 없음 " + key)
        with tempfile.NamedTemporaryFile(dir=cache) as tmp:
            with build_opener(NoRedirect).open(pin["url"], timeout=45) as src:
                need(src.status == 200 and src.url == pin["url"], key)
                while chunk := src.read(256 * 1024):
                    need(tmp.tell() + len(chunk) <= pin["bytes"], "길이 초과 " + key)
                    tmp.write(chunk)
            tmp.flush()
            os.fsync(tmp.fileno())
            check(Path(tmp.name), key, pin)
            try:
                os.link(tmp.name, dest)
            except FileExistsError:
                pass  # Another caller must have produced the same digest.
    check(dest, key, pin)
    return dest


def download(cache, files, offline):
    # These are immutable, hash-pinned public downloads, never target commands.
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    need(cache.resolve(strict=True) == cache.absolute() and cache.is_dir()
         and cache.stat().st_uid == os.getuid() and not cache.stat().st_mode & 0o077,
         "WSL 개인 캐시 경로와 권한을 확인하세요")
    found, failed = {}, {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        work = {pool.submit(obtain, cache, n, e, offline): n for n, e in files.items()}
        for future in concurrent.futures.as_completed(work):
            key = work[future]
            try:
                found[key] = future.result()
            except (OSError, ValueError, RuntimeError) as exc:
                failed[key] = str(exc)
    for key, msg in sorted(failed.items()):
        print("INPUT_ERROR", key, msg, file=sys.stderr)
    need(len(found) == len(files), f"입력 {len(found)}/{len(files)}개 확인")
    print("INPUTS_OK", len(found), "bytes", sum(v["bytes"] for v in files.values()), flush=True)
    return found


def compile_camera(paths, scratch):
    # The local header guard in e850-isp-frame.c selects the exact N23 ABI.
    for header in ("fimc-is-metadata_exynos3830.h", "ExynosCameraConfig.h"):
        shutil.copyfile(paths["headers/" + header], scratch / header)
    sys.path.insert(0, str(DESKTOP))
    try:
        tuning = runpy.run_path(str(DESKTOP / "e850_ov5647_setfile.py"))
    finally:
        sys.path.pop(0)
    mcsc = runpy.run_path(str(TOOLS / "boot-stabilization/e850-mcsc.py"))["mcsc_v820"]()
    sensor = tuning["compose_fixed_light"](
        paths["camera/setfile_5e9.bin"].read_bytes(), mcsc,
        paths["camera/ov5647.json"], neutral_control=True)
    compiler = "/usr/bin/aarch64-linux-gnu-gcc"
    for name, sources in (("isp.so", ["e850-isp-frame.c", "e850-isp-session.c"]),
                          ("e850-nv12.so", ["e850-nv12.c"])):
        subprocess.run([compiler, "-O2", "-Wall", "-Wextra", "-Werror", "-fPIC", "-shared",
                        "-I", str(DESKTOP), "-I", str(scratch), "-Wl,-z,defs,-z,now,-z,relro",
                        *sources, "-o", str(scratch / name)], check=True, timeout=60,
                       cwd=DESKTOP, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    items = {}
    for key, expected in json.loads(read_profile("camera.json")).items():
        inside(key)
        if key == "setfile_ov5647.bin":
            data = sensor
        elif key in ("is_lib.bin", "is_rta.bin"):
            data = paths["camera/" + key].read_bytes()
        elif key.endswith(".so"):
            data = (scratch / key).read_bytes()
        elif key == "e850-ov-raw-pair.py":
            data = (TOOLS / "functional-acceptance" / key).read_bytes()
        else:
            data = (DESKTOP / key).read_bytes()
        need([len(data), sha(data)] == expected, f"카메라 버전 불일치 {key} {sha(data)}")
        items[key] = data
    need(len(items) == 15, "카메라 파일 개수")
    return items


def read_tar_member(archive, name, limit):
    only, = [e for e in archive if e.name == name]
    need(only.isreg() and 0 < only.size <= limit, name)
    with archive.extractfile(only) as stream:
        data = stream.read(limit + 1)
    need(len(data) == only.size, name)
    return data


def deb_file(deb, name):
    content = subprocess.check_output(["/usr/bin/dpkg-deb", "--fsys-tarfile", str(deb)], timeout=30)
    with tarfile.open(fileobj=io.BytesIO(content), mode="r:") as archive:
        return read_tar_member(archive, "./" + inside(name), 4 * 1024**2)


def early_inputs(paths, debs):
    result = {"bin/busybox": deb_file(paths["tools/busybox.deb"], "bin/busybox")}
    for name in ("lib/firmware/regulatory.db", "lib/firmware/regulatory.db.p7s"):
        result[name] = deb_file(paths[debs["wireless-regdb"]], name + "-upstream")
    index = {e["path"]: e for e in table("initramfs-files.tsv")}
    for name, data in result.items():
        need(len(data) == int(index[name]["bytes"]) and sha(data) == index[name]["sha256"], name)
    return result


def add_bytes(root, name, data, mode=0o644):
    dest = root / inside(name)
    dest.parent.mkdir(exist_ok=True, parents=True)
    need(dest.parent.resolve(strict=True) == dest.parent, name)
    with dest.open("xb") as out:
        out.write(data)
        os.fchmod(out.fileno(), mode)
    need(regular(dest) and dest.read_bytes() == data, name)


def remote_inputs(root, paths, debs):
    remote = root / "rootfs/opt/e850-remote"
    remote.mkdir(mode=0o700, parents=True)
    pins = {"tailscale": "d260234fea46a964294aa893207d5b1ad8c38e04f5a025a70487ffc3ad53967b",
            "tailscaled": "f0e9465e0ecf2fdc7a2761de795f2038f71c713042f070fc2051dde86f562174"}
    with tarfile.open(paths["tools/tailscale.tgz"], "r:gz") as archive:
        for name, digest in pins.items():
            data = read_tar_member(archive, "tailscale_1.106.6_arm64/" + name, 128 * 1024**2)
            need(sha(data) == digest, name)
            add_bytes(remote, name, data, 0o755)
    for name in sorted(REMOTE):
        subprocess.run(["/usr/bin/dpkg-deb", "-x", paths[debs[name]], remote],
                       check=True, timeout=30)
    for tool in ("iptables", "ip6tables"):
        for suffix in ("", "-save", "-restore"):
            link = remote / "usr/sbin" / (tool + suffix)
            link.symlink_to(tool + "-legacy" + suffix)
            need(link.is_file() and link.resolve().is_relative_to(remote), "xtables 경로")
    for name in ("e850-access.py", "e850-dhcp-dns.py"):
        add_bytes(remote, name, (DESKTOP / name).read_bytes())
    add_bytes(root, "windows/Open-E850.ps1", (DESKTOP / "Open-E850.ps1").read_bytes())


def services(root):
    system = root / "rootfs/etc/systemd/system"
    platform = PROFILE / "platform"
    selected = {}
    for entry in table("services.tsv"):
        name = entry["unit"]
        source = entry["source"]
        if name == "e850-hdmi.service":
            # Historical fb0 holder was disabled. The active bridge owns HDMI.
            continue
        if name == "e850-wifi.service":
            data = (platform / name).read_bytes()
            need(sha(data) == "773095d1405dde8c688febfe7f1b213496cb108a012c4705ee9480a27dba54e8", name)
        else:
            data = (BASE / inside(source)).read_bytes()
            need(sha(data) == entry["sha256"], name)
        if name == "e850-platform.service":
            data = (platform / "e850-platform-direct.service").read_bytes()
            need(sha(data) == "33eb1f67db35f422be0df60c2a44f5ec41c818dbe5b8e432a9bc70604280df86", name)
        add_bytes(system, name, data)
        selected[name] = sha(data)
    need(len(selected) == 16, "서비스 수")
    for name in ("e850-desktop.py", "e850-xfce.py"):
        add_bytes(root, "rootfs/usr/local/bin/" + name, (DESKTOP / name).read_bytes())
    for name in ("PowerOff.desktop", "e850-power.py", "install-icon.py"):
        add_bytes(root, "rootfs/opt/e850-power/" + name, (DESKTOP / name).read_bytes())
    policy = runpy.run_path(str(TOOLS / "platform/e850-thermal-policy.py"))
    kinfo = policy["migrate"]("e850-debug-kinfo.py", (TOOLS / "platform/e850-debug-kinfo.py").read_bytes())
    old_plan = b"422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16"
    plan = b"e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a"
    startup = b"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f"
    need(kinfo.count(old_plan) == 1 and kinfo.count(startup) == 1, "debug-kinfo 버전")
    add_bytes(root, "rootfs/usr/local/libexec/e850-debug-kinfo.py", kinfo.replace(old_plan, plan))
    add_bytes(root, "rootfs/usr/local/libexec/e850-wlan-boot.py", (platform / "e850-wlan-boot.py").read_bytes())
    network = "rootfs/etc/systemd/network/20-wlan0.network"
    add_bytes(root, network, (platform / "20-wlan0.network").read_bytes())
    settings = TOOLS / "functional-acceptance/wlan-boot/30-e850-link-owner.conf"
    for source in (settings, DESKTOP / "40-remote-gateway.conf"):
        add_bytes(root, network + ".d/" + source.name, source.read_bytes())
    for name, digest in (("startup.py", startup), ("startup-plan.json", plan)):
        data = (platform / name).read_bytes()
        need(sha(data).encode() == digest, name)
        add_bytes(root, "rootfs/opt/e850-platform/" + name, data, 0o600)
    hdmi = (platform / "hdmi.py").read_bytes()
    need(sha(hdmi) == "961314017a9f97db6df3db9247c987b630bf79a32c4529176a49c83a0ef17d47",
         "HDMI 버전")
    add_bytes(root, "rootfs/opt/e850-hdmi-init/startup.py", hdmi, 0o600)
    return selected


def populate(root, paths, debs, system, cams):
    for key, path in sorted(paths.items()):
        if key.startswith("debs/"):
            # Keep the original Debian packages, with dpkg scripts and notices.
            add_bytes(root, key, path.read_bytes())
        elif key.startswith("wifi/"):
            add_bytes(root, "rootfs/vendor/etc/" + key, path.read_bytes())
        elif key.startswith(("camera/", "headers/", "notices/")):
            add_bytes(root, "source/" + key, path.read_bytes())
    wifi = root / "rootfs/vendor/etc/wifi"
    entries = {str(p.relative_to(wifi)): [p.stat().st_size, sha(p.read_bytes())]
               for p in wifi.rglob("*") if p.is_file()}
    digest = sha(json.dumps(entries, sort_keys=True, separators=(",", ":")).encode())
    need(len(entries) == 10 and digest == "3fac29025e983fc376339698b901471e4d99c0073e357e26c48f786cbff68254",
         "무선 펌웨어 묶음")
    etc = root / "rootfs/usr/lib/etc"
    etc.mkdir(parents=True)
    (etc / "wifi").symlink_to("../../../vendor/etc/wifi")
    need((etc / "wifi").samefile(wifi), "무선 펌웨어 링크")
    add_bytes(root, "rootfs/EFI/firmware/ldfw.bin", paths["boot/ldfw.img"].read_bytes())
    for name, data in early_inputs(paths, debs).items():
        add_bytes(root, "initramfs/" + name, data, 0o755 if name == "bin/busybox" else 0o644)
    isp = root / "rootfs/opt/e850-isp"
    for name, data in cams.items():
        if name.endswith(".bin"):
            add_bytes(isp, "firmware/" + name, data, 0o600)
        elif name.endswith(".so"):
            # Xfce loads only the display converter. The capture service runs as root.
            add_bytes(isp, name, data, 0o644 if name == "e850-nv12.so" else 0o600)
        elif not name.endswith(".service"):
            add_bytes(isp, name, data)
    # The active broker owns both sockets. An older module pair can only pass
    # the RAW-only service's separate ExecCondition on the matching kernel.
    for name in ("e850-preview.py", "e850-camera.py", "install-icon.py",
                 "e850-ov-raw-pair.py", "OV5647.desktop"):
        raw = cams.get(name) or (DESKTOP / name).read_bytes()
        add_bytes(root, "rootfs/opt/e850-camera/" + name, raw)
    remote_inputs(root, paths, debs)
    chosen = services(root)
    for name in MANIFESTS:
        add_bytes(root, "manifest/" + name, read_profile(name))
    return {"system_packages": sorted(system), "services": chosen,
            "wifi_sha256": digest, "camera_files": len(cams),
            "status": "HOST_PAYLOAD", "target_writes": False}


DESKTOP_FILES = (
    "usr/local/bin/e850-desktop.py", "usr/local/bin/e850-xfce.py",
    "opt/e850-camera/install-icon.py", "opt/e850-camera/OV5647.desktop",
    "opt/e850-camera/e850-preview.py", "opt/e850-isp/install-icon.py",
    "opt/e850-isp/OV5647-ISP.desktop", "opt/e850-isp/e850-preview.py",
    "opt/e850-isp/e850-nv12.so", "opt/e850-power/install-icon.py",
    "opt/e850-power/PowerOff.desktop", "opt/e850-power/e850-power.py",
)
CAPTURE_FILES = (
    "opt/e850-isp/isp.so", "opt/e850-isp/firmware/is_lib.bin",
    "opt/e850-isp/firmware/is_rta.bin", "opt/e850-isp/firmware/setfile_ov5647.bin",
)


def check_desktop_access(entries, prefix=""):
    # Check the installed root:root modes, not os.access() as the staging user.
    required = {name: ("file", 0o644) for name in DESKTOP_FILES}
    for name in DESKTOP_FILES:
        for parent in PurePosixPath(name).parents:
            if parent.parts:
                required[str(parent)] = ("dir", 0o755)
    required["opt/e850-isp/firmware"] = ("dir", 0o700)
    required.update({name: ("file", 0o600) for name in CAPTURE_FILES})
    for name, (kind, mode) in required.items():
        entry = entries.get(prefix + name)
        need(entry and tuple(entry[:2]) == (kind, mode),
             f"Xfce/ISP 설치 권한 /{name} expected {kind} {mode:04o}")
    return required.keys()


def catalog(root):
    result = {}
    private = {"rootfs/opt/e850-isp/firmware", "rootfs/opt/e850-remote",
               "rootfs/opt/e850-platform", "rootfs/opt/e850-hdmi-init",
               "rootfs/opt/e850-gpu-r38p0", "rootfs/opt/e850-gpu-r38p0-deps"}
    for p in sorted(root.rglob("*")):
        name = inside(str(p.relative_to(root)))
        if p.is_symlink():
            link = os.readlink(p)
            need(not os.path.isabs(link) and p.resolve(strict=True).is_relative_to(root),
                 "외부 링크 " + name)
            result[name] = ["link", 0o777, link]
        elif p.is_dir():
            result[name] = ["dir", 0o700 if name in private else 0o755, ""]
        else:
            need(regular(p) and p.stat().st_nlink == 1, name)
            mode = stat.S_IMODE(p.stat().st_mode)
            need(mode in (0o600, 0o644, 0o755), "파일 권한 " + name)
            with p.open("rb") as src:
                result[name] = ["file", mode, hashlib.file_digest(src, "sha256").hexdigest()]
    check_desktop_access(result, "rootfs/")
    return result


def check_entrypoints(root):
    tree = root / "rootfs"
    for path in tree.rglob("*"):
        if path.suffix == ".py":
            compile(path.read_bytes(), str(path), "exec")
        if path.suffix not in (".service", ".desktop", ".socket"):
            continue
        for line in path.read_text().splitlines():
            if not line.startswith("Exec"):
                continue
            for dest in re.findall(r"(?:^|[=\s-])(/(?:opt|usr/local)/[\w+@./-]+)", line):
                script = tree / inside(dest[1:])
                need(script.is_file() and regular(script), f"{path.name} 경로 누락 {dest}")


def bundle(root, metadata, output):
    check_entrypoints(root)
    entries = catalog(root)
    summary = json.dumps(dict(metadata, entries=entries), indent=2, sort_keys=True).encode() + b"\n"
    add_bytes(root, "manifest.json", summary)
    entries["manifest.json"] = ["file", 0o644, sha(summary)]
    with tarfile.open(output, mode="x", format=tarfile.PAX_FORMAT) as tar:
        for name, (kind, mode, value) in entries.items():
            item = tarfile.TarInfo(name)
            item.mode = mode
            if kind == "file":
                item.size = (root / name).stat().st_size
                with (root / name).open("rb") as src:
                    tar.addfile(item, src)
            else:
                item.type = tarfile.DIRTYPE if kind == "dir" else tarfile.SYMTYPE
                item.linkname = value
                tar.addfile(item)
    with tarfile.open(output, "r:") as tar:
        need(tar.getnames() == list(entries), "번들 구성")
        for member in tar:
            k, mode, value = entries[member.name]
            need((member.uid, member.gid, member.mode) == (0, 0, mode), member.name)
            if k == "file":
                with tar.extractfile(member) as f:
                    need(member.isreg() and hashlib.file_digest(f, "sha256").hexdigest() == value,
                         member.name)
            else:
                need((member.isdir() if k == "dir" else member.issym() and member.linkname == value),
                     member.name)
    with output.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


VENDOR = "https://gitlab.com/Linaro/96boards/e850-96/kernel.git"
VENDOR_HEAD = "3b6b9ca5103485746684be1921bc01c0c04c8420"
LINUX_TREE = "b4309e5add56e0505fb2cd9d59eb4bf82095dacb"
BASE_TREE = "3d08d1c11223d7ef0029bdbf12084349721ec163"
KREL = "5.10.157-debian-r3-g3b6b9ca51034-dirty"
KERNEL = PROFILE / "kernel"
CLANG_URL = ("https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/"
             "+archive/5538393cf30cb39da6d53730a9b85f36958230da/clang-r450784e.tar.gz")
CLANG_CONTENT = "4daa29de816a6da0dc25b4404a82599103e7aa7b8b33ab96adddc79f8fff09cc"
KCONFIG = "ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777"


def pinned(path, digest):
    need(regular(path), str(path))
    with path.open("rb") as stream:
        need(hashlib.file_digest(stream, "sha256").hexdigest() == digest, str(path))
    return path


def host_env():
    return {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C", "TZ": "UTC",
            "HOME": str(Path.home()), "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null"}


def git_at(root, *args):
    return subprocess.check_output(["/usr/bin/git", "-C", root, *args], timeout=1200,
                                   env=host_env(), text=True).strip()


def kernel_make(folder, jobs):
    src, out = folder / "vendor-src", folder / "build"
    clang = folder / "clang-r450784e/bin"
    env = host_env()
    env.update(PATH=str(clang) + ":" + env["PATH"], KBUILD_BUILD_USER="builder",
               KBUILD_BUILD_HOST="e850", KBUILD_BUILD_VERSION="1",
               KBUILD_BUILD_TIMESTAMP="Tue Dec 8 05:35:11 UTC 2026")
    need("8508608, based on r450784e" in subprocess.check_output(
        ["clang", "--version"], text=True, env=env, timeout=30), "Clang 버전")
    make = ["make", "-C", src, "O=" + str(out), "ARCH=arm64", "LLVM=1", "LLVM_IAS=1",
            "CROSS_COMPILE=aarch64-linux-gnu-", "CROSS_COMPILE_COMPAT=arm-linux-gnueabi-",
            "CROSS_COMPILE_ARM32=arm-linux-gnueabi-", "TARGET_SOC=s5e3830",
            "KCFLAGS=-D__ANDROID_COMMON_KERNEL__", "-j" + str(jobs)]
    return env, make


def build_base(folder, jobs):
    src, out = folder / "vendor-src", folder / "build"
    need(folder.resolve() == folder and re.fullmatch(r"[/a-zA-Z0-9_.+-]+", str(folder)),
         "커널 빌드 경로에 공백 또는 특수문자가 있습니다")
    need(git_at(src, "rev-parse", "HEAD") == VENDOR_HEAD
         and git_at(src, "write-tree") == BASE_TREE, "기본 패치 확인")
    git_at(src, "diff", "--exit-code", "--")
    need(not git_at(src, "ls-files", "--others"), "커널 소스에 추가 파일")
    env, make = kernel_make(folder, jobs)
    out.mkdir(mode=0o700)
    config = out / ".config"
    shutil.copyfile(pinned(KERNEL / "kernel.config", KCONFIG), config)
    log = folder / "build.log"
    print("KERNEL_BUILD_LOG", log, flush=True)
    with log.open("xb") as stream:
        def kmake(*options):
            subprocess.run(make + list(options), env=env, stdout=stream, stderr=subprocess.STDOUT,
                           timeout=4 * 3600, check=True)

        kmake("olddefconfig")
        pinned(config, KCONFIG)
        kmake("Image", "modules")
        need((out / "include/config/kernel.release").read_text().strip() == KREL, "kernel.release")
        pinned(config, KCONFIG)
        pinned(out / "modules.order", "8eec9c696ecc384f4ca9e4347af4dd3ef439b055c57a7c2cc4656fe081e52098")
        expected = gzip.decompress(pinned(KERNEL / "Module.symvers.gz",
            "b63841a310e5f575b502867e8ed57b61cee58746d4f0e635ffd78e071167a73c").read_bytes())
        need(sorted((out / "Module.symvers").read_bytes().splitlines()) == sorted(expected.splitlines()),
             "기본 커널 심벌 불일치")
        for name, origin in (("e850-vbus", BASE / "modules"), ("e850-cpuhp", KERNEL)):
            dest = out / ("ext-" + name)
            dest.mkdir()
            for f in ("Kbuild", name + ".c"):
                shutil.copyfile(origin / name / f, dest / f)
            kmake("M=" + str(dest), "modules")
    image = out / "arch/arm64/boot/Image"
    need(image.read_bytes()[56:60] == b"ARM\x64", "ARM64 Image")
    print("KERNEL_BASE", KREL, image.stat().st_size, sha(image.read_bytes()), flush=True)


def verify_clang(archive):
    # Gitiles can re-compress the same tree. Authenticate every member first.
    need(regular(archive) and 0 < archive.stat().st_size < 650_000_000, "컴파일러 아카이브")
    entries = {}
    size = 0
    with tarfile.open(archive, "r|gz", bufsize=256 * 1024) as bundle:
        for item in bundle:
            name = PurePosixPath(item.name)
            size += item.size
            need(len(entries) < 6686 and size <= 1840330148 and str(name) == item.name
                 and not name.is_absolute() and ".." not in name.parts and item.name not in entries,
                 "컴파일러 경로와 용량")
            if item.isreg():
                h = hashlib.sha256()
                with bundle.extractfile(item) as stream:
                    while block := stream.read(512 * 1024):
                        h.update(block)
                data = h.hexdigest()
            else:
                need(item.isdir() or item.issym(), "컴파일러 항목 종류")
                data = item.linkname
            entries[item.name] = [item.type.decode("ascii"), item.mode, item.size, data]
    content = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode()
    need(sha(content) == CLANG_CONTENT, "컴파일러 내용 다름")


def fetch_clang(folder):
    archive = folder / "clang-r450784e.tar.gz"
    with tempfile.NamedTemporaryFile(dir=folder) as tmp:
        with build_opener(NoRedirect).open(CLANG_URL, timeout=120) as response:
            need(response.status == 200 and response.url == CLANG_URL, "AOSP 경로")
            while block := response.read(256 * 1024):
                need(tmp.tell() + len(block) < 650_000_000, "컴파일러 크기")
                tmp.write(block)
        tmp.flush()
        verify_clang(Path(tmp.name))
        os.link(tmp.name, archive)
    tools = folder / "clang-r450784e"
    tools.mkdir(mode=0o700)
    with tarfile.open(archive, "r:gz") as bundle:
        bundle.extractall(tools, filter="data")
    print("CLANG_CONTENT_OK", CLANG_CONTENT, flush=True)


def linux_sources(folder):
    folder.mkdir(mode=0o700)
    print("LINUX_WORK", folder, flush=True)
    source = folder / "vendor-src"
    source.mkdir(mode=0o700)
    git_at(source, "init", "-q")
    git_at(source, "fetch", "--no-tags", "--depth=1", VENDOR, VENDOR_HEAD)
    need(git_at(source, "rev-parse", "FETCH_HEAD^{tree}") == LINUX_TREE, "원본 커널 트리")
    git_at(source, "checkout", "--detach", "-q", VENDOR_HEAD)
    patch = pinned(KERNEL / "e850-base.patch",
                   "c5f61d548ddea669561464ec6b873ac90ef07d36c8c655fbbce1d6036e7a969f")
    git_at(source, "apply", "--unidiff-zero", "--index", patch)
    need(git_at(source, "write-tree") == BASE_TREE, "커널 패치 결과")
    print("BASE_TREE_OK", BASE_TREE, flush=True)
    fetch_clang(folder)


PLATFORM_TREE = "1a3d5e983757d00303d82518f5b0b3ca4d568fe9"
PLATFORM_PATCH = "af78498aec39e30a8e164fdd0fda2102c3462c911e6adb18e379921f7a1cc529"


def platform_modules(folder, jobs):
    src, out = folder / "vendor-src", folder / "build"
    need(folder.resolve() == folder and re.fullmatch(r"[/a-zA-Z0-9_.+-]+", str(folder)),
         "올바른 커널 작업 경로가 필요합니다")
    need(git_at(src, "rev-parse", "HEAD") == VENDOR_HEAD, "기본 커널 원본")
    tree = git_at(src, "write-tree")
    need(tree in (BASE_TREE, PLATFORM_TREE), "커널 변경분이 다릅니다")
    git_at(src, "diff", "--exit-code", "--")
    need(not git_at(src, "ls-files", "--others"), "커널 소스에 추가 파일")
    pinned(out / ".config", KCONFIG)
    first = out / "arch/arm64/boot/Image"
    before = sha(first.read_bytes())
    need((out / "include/config/kernel.release").read_text().strip() == KREL, "kernel.release")
    patch = pinned(KERNEL / "e850-platform.patch", PLATFORM_PATCH)
    if tree == BASE_TREE:
        git_at(src, "apply", "--unidiff-zero", "--index", "--check", patch)
        git_at(src, "apply", "--unidiff-zero", "--index", patch)
    need(git_at(src, "write-tree") == PLATFORM_TREE, "교체 모듈 소스 확인")
    snapshot = out / "ext-e850-tmu"
    snapshot.mkdir(exist_ok=True, mode=0o700)
    need(snapshot.resolve() == snapshot, "TMU 경로")
    for key, digest in {"e850_tmu_init_read.c": "1c393b9a82686ed9997fc3f5d1191b745c3fab4f49fc70afcfe2a869ca68b70e",
                        "Makefile": "19406d497cc3a9fb4cc45cfd935c75ad8d0054144aa4d8bb1412eb113b6f5b46"}.items():
        if not os.path.lexists(snapshot / key):
            add_bytes(snapshot, key, pinned(TOOLS / "platform" / key, digest).read_bytes())
        pinned(snapshot / key, digest)
    env, make = kernel_make(folder, jobs)
    with tempfile.NamedTemporaryFile(dir=folder, prefix="platform-", suffix=".log", delete=False) as stream:
        print("PLATFORM_BUILD_LOG", stream.name, flush=True)
        for args in (["modules"], ["M=" + str(snapshot), "modules"]):
            subprocess.run(make + args, env=env, stdout=stream, stderr=subprocess.STDOUT,
                           timeout=4 * 3600, check=True)
    pinned(out / ".config", KCONFIG)
    pinned(out / "modules.order", "8eec9c696ecc384f4ca9e4347af4dd3ef439b055c57a7c2cc4656fe081e52098")
    need(sha(first.read_bytes()) == before, "기본 Image 변경")
    expected = gzip.decompress(pinned(KERNEL / "Module.symvers.gz",
        "b63841a310e5f575b502867e8ed57b61cee58746d4f0e635ffd78e071167a73c").read_bytes())
    need(sorted((out / "Module.symvers").read_bytes().splitlines()) == sorted(expected.splitlines()),
         "교체 모듈 적용 후 심벌 불일치")
    print("PLATFORM_ABI_OK", PLATFORM_TREE, before, flush=True)


def kernel_command(work, jobs, offline):
    need(not offline, "kernel은 고정한 벤더 원본과 컴파일러를 직접 취득합니다")
    need(hasattr(tarfile, "data_filter"), "tarfile.data_filter가 필요합니다")
    need(shutil.disk_usage(work).free >= 16 * 1024**3, "사용 가능한 디스크 공간을 확인하세요")
    folder = work / "linux"
    need(not os.path.lexists(folder), "기존 커널 작업을 보존합니다. 새 --work 폴더를 지정하세요")
    linux_sources(folder)
    build_base(folder, jobs)
    print("KERNEL_BASE_ONLY", folder / "build", "TARGET_INSTALL_NOT_RUN")



DEBOOTSTRAP = {
    "url": "https://deb.debian.org/debian/pool/main/d/debootstrap/debootstrap_1.0.128+nmu2+deb12u2_all.deb",
    "bytes": 45106, "sha256": "63f354316e9bbe747b143b7b0d83e5f237c90314a17734fba9ff202c2ef02760",
}
ARM64_IMAGE = "ubuntu@sha256:b000e69a50ff940390233025e7a337fb8469b509e2334fa4d018ac30f3e18cdb"
DEBIAN_BUILD = "c09da544a850abfd2b0203e58a5fca148134a85c2b767b5cca932c27fbe9b1bc"


def debian_inputs(work, paths, debs, system, mirror, offline):
    bootstrap = obtain(work / "cache", "debootstrap", DEBOOTSTRAP, offline)
    tool = mirror.parent / "bootstrap"
    subprocess.run(["/usr/bin/dpkg-deb", "-x", bootstrap, tool], check=True, timeout=30)
    pins = inputs()[0]
    pool, index = mirror / "pool", mirror / "dists/bookworm"
    packages = index / "main/binary-arm64/Packages"
    pool.mkdir(parents=True)
    packages.parent.mkdir(parents=True)
    for package in system:
        key = debs[package]
        check(paths[key], key, pins[key])
        os.link(paths[key], pool / Path(key).name)

    def apt(*args):
        return subprocess.check_output(["/usr/bin/apt-ftparchive", *args],
                                       cwd=mirror, timeout=120, env=host_env())

    raw = apt("packages", "pool")
    seen = set()
    for item in raw.decode().strip().split("\n\n"):
        row = dict(line.split(": ", 1) for line in item.splitlines()
                   if not line.startswith(" ") and ": " in line)
        name = row["Package"]
        need(name in system and name not in seen, "패키지 색인")
        key = debs[name]
        need(row["SHA256"] == pins[key]["sha256"]
             and row["Filename"] == "pool/" + Path(key).name
             and (row["Version"], row["Architecture"]) == system[name], name)
        seen.add(name)
    need(seen == system.keys(), "패키지 색인 누락")
    packages.write_bytes(raw)
    (index / "Release").write_bytes(apt(
        "-o", "APT::FTPArchive::Release::Codename=bookworm",
        "-o", "APT::FTPArchive::Release::Suite=bookworm",
        "-o", "APT::FTPArchive::Release::Architectures=arm64",
        "-o", "APT::FTPArchive::Release::Components=main", "release", "dists/bookworm"))
    (mirror / "include").write_text(",".join(sorted(system)) + "\n")
    (mirror / "expect").write_text("".join("%s\t%s\t%s\n" % (name, *system[name])
                                           for name in sorted(system)))
    busybox = early_inputs(paths, debs)["bin/busybox"]
    add_bytes(mirror, "busybox", busybox, 0o700)
    add_bytes(mirror, "start", pinned(PROFILE / "debian-build.sh", DEBIAN_BUILD).read_bytes())
    return tool


PING_CAP = bytes.fromhex("0100000200200000000000000000000000000000")


def archived_metadata(member):
    attrs = set(member.pax_headers) - {"path", "linkpath", "atime", "ctime", "mtime", "size"}
    key = "SCHILY.xattr.security.capability"
    if str(PurePosixPath(member.name)) == "usr/bin/ping":
        need(member.isreg() and attrs == {key} and
             member.pax_headers[key].encode("utf-8", "surrogateescape") == PING_CAP,
             "ping 권한 불일치")
    else:
        need(not attrs, "검토하지 않은 ACL 또는 xattr " + member.name)


def verify_debian(tar, system):
    need(regular(tar) and tar.stat().st_size > 250_000_000, "Debian 아카이브 크기")
    needed = {"etc/fstab", "etc/shadow", "usr/bin/ping", "etc/machine-id", "var/lib/dpkg/status",
              "usr/lib/systemd/systemd", "usr/sbin/sshd", "usr/bin/Xtigervnc",
              "usr/bin/xfce4-panel", "usr/bin/xfdesktop", "usr/bin/openbox", "usr/bin/python3.11", "usr/sbin/wpa_supplicant"}
    seen = set()
    with tar.open("rb") as src:
        src.seek(-1024, 2)
        need(tar.stat().st_size % 512 == 0 and src.read() == bytes(1024), "Debian tar 짧은 수신")
    with tarfile.open(tar, mode="r:") as bundle:
        for member in bundle:
            path = PurePosixPath(member.name)
            name = str(path)
            need(not path.is_absolute() and ".." not in path.parts and name not in seen
                 and (member.isreg() or member.isdir() or member.issym() or member.islnk()), "Debian 항목 경로 또는 종류")
            seen.add(name)
            archived_metadata(member)
            if member.islnk():
                target = PurePosixPath(member.linkname)
                need(not target.is_absolute() and ".." not in target.parts
                     and str(target) in seen, "Debian 하드링크 경로")
            if name == "var/lib/dpkg/status":
                need(member.isreg() and member.size < 8*1024**2, "dpkg 상태 파일")
                with bundle.extractfile(member) as state:
                    count = package_status(state.read().decode(), system)
                    print("DPKG_TREE_OK", count, flush=True)
            need(not name.startswith(("etc/ssh/ssh_host_", "root/.ssh/", "home/"))
                 and name not in {"var/lib/systemd/random-seed", "var/lib/tailscale/tailscaled.state"},
                 "공유할 수 없는 개인 설정")
            if name == "etc/machine-id":
                need(member.isreg() and member.size == 0, name)
            if name == "usr/sbin/init":
                need(member.issym() and member.linkname == "/lib/systemd/systemd", "systemd")
            if name in needed:
                need(member.isreg(), name)
                needed.remove(name)
    need("usr/sbin/init" in seen and not needed, "Debian 누락 " + repr(sorted(needed)))
    print("DEBIAN_TREE_OK", len(seen), flush=True)


def docker_cmd(engine):
    if engine == "wsl":
        exe = shutil.which("wsl.exe")
        distro = os.environ.get("WSL_DISTRO_NAME", "")
        need(exe and re.fullmatch(r"Ubuntu(?:-[0-9]+[.][0-9]+)?", distro)
             and re.fullmatch(r"/mnt/c/windows/system32/wsl[.]exe", exe.lower()),
             "WSL Docker 경로와 배포판을 확인하세요")
        return [exe, "--distribution", distro, "--user", "root", "--exec", "/usr/bin/docker"]
    return ["/usr/bin/docker"]


def package_status(raw, system):
    # Cross-check the unpacked tree, not a count of debootstrap messages.
    actual = {}
    for paragraph in raw.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in paragraph.splitlines()
                      if line and line[0] not in " \t" and ": " in line)
        name = fields.get("Package", "")
        need(name and name not in actual and fields.get("Status") == "install ok installed",
             "Debian 패키지 상태 " + name)
        actual[name] = (fields.get("Version"), fields.get("Architecture"))
    need(actual == {k: tuple(v) for k, v in system.items()}, "설치된 Debian 버전·아키텍처 차이")
    return len(actual)


def save_debian(work, archive, log, system, *, streamed=False):
    need(regular(log) and regular(archive) and archive.stat().st_uid == os.getuid()
         and not (archive.stat().st_mode & 0o077), "Debian 산출물 소유권")
    lines = log.read_text(errors="replace").splitlines()
    end = "ROOTFS_STREAM_OK" if streamed else "ROOTFS_TAR_OK"
    need(lines[-3:] == ["ROOTFS_DPKG_OK", "ROOTFS_FACTORY_EMPTY", end], "Debian 완료 표지")
    with archive.open("rb") as src:
        os.fsync(src.fileno())
        digest = hashlib.file_digest(src, "sha256").hexdigest()
    verify_debian(archive, system)
    output = work / "debian-arm64.tar"
    os.link(archive, output)
    add_bytes(work, "debian-arm64.sha256", (digest + "  debian-arm64.tar\n").encode(), 0o600)
    print("DEBIAN_BASE", output, output.stat().st_size, digest, "TARGET_INSTALL_NOT_RUN")


def cached_debian(work, system):
    archive = work / "debian-arm64.tar"
    record = work / "debian-arm64.sha256"
    for p in (archive, record):
        need(regular(p) and p.stat().st_uid == os.getuid() and not (p.stat().st_mode & 0o077),
             "개인용 Debian 캐시 경로 및 권한")
    text = record.read_text()
    need(re.fullmatch("[0-9a-f]{64}  debian-arm64[.]tar\n", text), "Debian 해시 형식")
    pinned(archive, text[:64])
    verify_debian(archive, system)
    return text[:64]


def debian_command(work, paths, debs, system, offline, engine):
    need(re.fullmatch(r"[/a-zA-Z0-9_.+-]+", str(work)), "Debian 작업 폴더 경로")
    need(not any(os.path.lexists(work / name) for name in
                 ("debian-arm64.tar", "debian-arm64.sha256")), "기존 Debian 산출물을 보존합니다")
    # Keep a completed container result even if the terminal disconnects.
    # Do not start a second builder or reuse a partial byte stream.
    prior = list(work.glob(".bookworm-*/events.log"))
    if prior:
        need(len(prior) == 1 and regular(prior[0]), "기존 빌드가 여럿입니다")
        log = prior[0]
        pinned(log.parent / "input/start", DEBIAN_BUILD)
        save_debian(work, log.parent / "debian.tar", log, system)
        return
    need(shutil.disk_usage(work).free > 5 * 1024**3, "Debian 빌드 공간 부족")
    docker = docker_cmd(engine)
    subprocess.run(docker + ["image", "inspect", "--format", "{{.Id}}", ARM64_IMAGE],
                   check=True, timeout=45)
    scratch = Path(tempfile.mkdtemp(dir=work, prefix=".bookworm-"))
    src = scratch / "input"
    tools = debian_inputs(work, paths, debs, system, src, offline)
    archive, log = scratch / "debian.tar", scratch / "events.log"
    for slot in (archive, log):
        with slot.open("xb") as stream:
            os.fchmod(stream.fileno(), 0o600)
    cmd = docker + ["run", "--rm", "--pull=never", "--platform", "linux/arm64",
                    "--network=none", "--security-opt=no-new-privileges", "--log-driver=none",
                    "--mount", f"type=bind,source={tools},target=/tools,readonly",
                    "--mount", f"type=bind,source={src},target=/input,readonly",
                    "--mount", f"type=bind,source={archive},target=/e850-output.tar",
                    "--mount", f"type=bind,source={log},target=/e850-events",
                    ARM64_IMAGE, "/bin/sh", "/input/start"]
    print("DEBIAN_BUILD_LOG", log, flush=True)
    subprocess.run(cmd, check=True, timeout=4 * 3600)
    save_debian(work, archive, log, system)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["fetch", "prepare", "kernel", "debian", "modules", "image"])
    cli.add_argument("--jobs", type=int, default=2, choices=range(1, 17), help="커널 병렬 빌드 수")
    cli.add_argument("--work", type=Path, default=Path.home() / "e850-build")
    cli.add_argument("--offline", action="store_true", help="검증된 로컬 캐시만 사용")
    cli.add_argument("--engine", choices=("docker", "wsl"), default="docker",
                     help="격리 ARM64 빌드용 Docker 접근 방식")
    cli.add_argument("--kernel-dir", type=Path, help="이미 완성된 별도 통합 빌드 폴더")
    cli.add_argument("--mali", type=Path, help="직접 취득한 Arm BXODROIDN2PL-r38p0-01eac0.tar")
    args = cli.parse_args()
    need(args.action == "image" or args.mali is None, "--mali는 image에서만 사용합니다")
    need(args.action == "image" or args.kernel_dir is None, "--kernel-dir는 image에서만 사용합니다")
    need(os.geteuid() != 0, "WSL 일반 계정으로 실행하세요")
    need(sys.version_info >= (3, 11), "Python 3.11 이상 필요")
    os.umask(0o077)
    sys.dont_write_bytecode = True
    work = args.work.expanduser().absolute()
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    need(work.resolve(strict=True) == work and work.stat().st_uid == os.getuid()
         and not work.stat().st_mode & 0o077, "개인 작업 폴더가 필요합니다")
    if args.action == "modules":
        platform_modules(work / "linux", args.jobs)
        return
    if args.action == "kernel":
        kernel_command(work, args.jobs, args.offline)
        return
    files, debs, system = inputs()
    paths = download(work / "cache", files, args.offline)
    if args.action == "image":
        need(not os.path.lexists(work / "e850-ov5647"), "기존 완성본을 보존합니다")
        for name in ("fakeroot", "mke2fs", "debugfs", "e2fsck", "img2simg", "simg2img",
                     "openssl", "qemu-aarch64-static", "modinfo", "modprobe", "depmod",
                     "dtc", "fdtoverlay", "patch", "aarch64-linux-gnu-objcopy"):
            need(shutil.which(name, path=host_env()["PATH"]), "호스트 도구 누락 " + name)
        recipe = runpy.run_path(str(TOOLS / "e850_image.py"))
        if args.mali:
            recipe["mali_input"](args.mali)
        else:
            print("GPU_USERSPACE_NOT_INCLUDED: --mali 인자가 없어서 OpenCL이 제외됩니다", flush=True)
        folder = args.kernel_dir.expanduser().absolute() if args.kernel_dir else work / "linux"
        if not os.path.lexists(folder):
            need(args.kernel_dir is None, "지정한 통합 커널 경로가 없습니다")
            kernel_command(work, args.jobs, args.offline)
            platform_modules(folder, args.jobs)
        else:
            need(folder.resolve(strict=True) == folder and folder.stat().st_uid == os.getuid()
                 and not folder.stat().st_mode & 0o077, "개인용 빌드 폴더 필요")
            src = folder / "vendor-src"
            need(src.is_dir() and not src.is_symlink(), "커널 소스 폴더 확인")
            tree = git_at(src, "write-tree")
            if tree == BASE_TREE and args.kernel_dir is None:
                platform_modules(folder, args.jobs)
            else:
                need(tree == PLATFORM_TREE, "통합 빌드가 필요합니다")
        if not os.path.lexists(work / "debian-arm64.tar"):
            debian_command(work, paths, debs, system, args.offline, args.engine)
        debian_sha = cached_debian(work, system)
        recipe["compose"](work, folder, paths, debs, system, debian_sha, args.mali)
        return
    if args.action == "debian":
        debian_command(work, paths, debs, system, args.offline, args.engine)
        return
    if args.action == "fetch":
        return
    with tempfile.TemporaryDirectory(dir=work, prefix=".assemble-") as temp:
        scratch = Path(temp)
        camera = compile_camera(paths, scratch)
        print("CAMERA_MATCH", len(camera), flush=True)
        root = scratch / "payload"
        root.mkdir()
        meta = populate(root, paths, debs, system, camera)
        archive = scratch / "payload.tar"
        digest = bundle(root, meta, archive)
        dest = work / ("e850-ov5647-" + digest[:16] + ".tar")
        if os.path.lexists(dest):
            check(dest, dest.name, {"bytes": archive.stat().st_size, "sha256": digest})
        else:
            os.link(archive, dest)
        print("HOST_PAYLOAD", dest, dest.stat().st_size, digest)
        print("TARGET_INSTALL_NOT_RUN")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, tarfile.TarError) as error:
        print("STOP", error, file=sys.stderr)
        sys.exit(1)
