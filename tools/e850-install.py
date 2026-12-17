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
    "initramfs-files.tsv": "588b60716419c7d655ac6ee3a7814fb58e60c46ee2142cee5348151006d66d47",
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
        if name.endswith((".bin", ".so")):
            add_bytes(isp, ("firmware/" if name.endswith(".bin") else "") + name, data, 0o600)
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


def catalog(root):
    result = {}
    private = {"rootfs/opt/e850-isp/firmware", "rootfs/opt/e850-remote",
               "rootfs/opt/e850-platform", "rootfs/opt/e850-hdmi-init"}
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


def build_base(folder, jobs):
    src, out = folder / "vendor-src", folder / "build"
    clang = folder / "clang-r450784e/bin"
    need(folder.resolve() == folder and re.fullmatch(r"[/a-zA-Z0-9_.+-]+", str(folder)),
         "커널 빌드 경로에 공백 또는 특수문자가 있습니다")
    need(git_at(src, "rev-parse", "HEAD") == VENDOR_HEAD
         and git_at(src, "write-tree") == BASE_TREE, "기본 패치 확인")
    git_at(src, "diff", "--exit-code", "--")
    need(not git_at(src, "ls-files", "--others"), "커널 소스에 추가 파일")
    env = host_env()
    env.update(PATH=str(clang) + ":" + env["PATH"], KBUILD_BUILD_USER="builder",
               KBUILD_BUILD_HOST="e850", KBUILD_BUILD_VERSION="1",
               KBUILD_BUILD_TIMESTAMP="Tue Dec 8 05:35:11 UTC 2026")
    need("8508608, based on r450784e" in subprocess.check_output(
        ["clang", "--version"], text=True, env=env, timeout=30), "Clang 버전")
    out.mkdir(mode=0o700)
    config = out / ".config"
    shutil.copyfile(pinned(KERNEL / "kernel.config", KCONFIG), config)
    make = ["make", "-C", src, "O=" + str(out), "ARCH=arm64", "LLVM=1", "LLVM_IAS=1",
            "CROSS_COMPILE=aarch64-linux-gnu-", "CROSS_COMPILE_COMPAT=arm-linux-gnueabi-",
            "CROSS_COMPILE_ARM32=arm-linux-gnueabi-", "TARGET_SOC=s5e3830",
            "KCFLAGS=-D__ANDROID_COMMON_KERNEL__", "-j" + str(jobs)]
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


def kernel_command(work, jobs, offline):
    need(not offline, "kernel은 고정한 벤더 원본과 컴파일러를 직접 취득합니다")
    need(hasattr(tarfile, "data_filter"), "tarfile.data_filter가 필요합니다")
    need(shutil.disk_usage(work).free >= 16 * 1024**3, "사용 가능한 디스크 공간을 확인하세요")
    folder = work / "linux"
    need(not os.path.lexists(folder), "기존 커널 작업을 보존합니다. 새 --work 폴더를 지정하세요")
    linux_sources(folder)
    build_base(folder, jobs)
    print("KERNEL_BASE_ONLY", folder / "build", "TARGET_INSTALL_NOT_RUN")



def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["fetch", "prepare", "kernel"])
    cli.add_argument("--jobs", type=int, default=2, choices=range(1, 17), help="커널 병렬 빌드 수")
    cli.add_argument("--work", type=Path, default=Path.home() / "e850-build")
    cli.add_argument("--offline", action="store_true", help="검증된 로컬 캐시만 사용")
    args = cli.parse_args()
    need(os.geteuid() != 0, "WSL 일반 계정으로 실행하세요")
    need(sys.version_info >= (3, 11), "Python 3.11 이상 필요")
    os.umask(0o077)
    sys.dont_write_bytecode = True
    work = args.work.expanduser().absolute()
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    need(work.resolve(strict=True) == work and work.stat().st_uid == os.getuid()
         and not work.stat().st_mode & 0o077, "개인 작업 폴더가 필요합니다")
    if args.action == "kernel":
        kernel_command(work, args.jobs, args.offline)
        return
    files, debs, system = inputs()
    paths = download(work / "cache", files, args.offline)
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
