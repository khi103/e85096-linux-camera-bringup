"""First registration on a newly installed E850-96. Never run at boot."""

import base64
import getpass
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

REMOTE = Path("/opt/e850-remote")
TS = REMOTE / "tailscale"
SSH = Path("/etc/ssh")
WIFI = Path("/etc/wpa_supplicant/wpa_supplicant-wlan0.conf")
FREQ = "2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def run(*cmd, env=None):
    return subprocess.check_output(cmd, text=True, env=env, timeout=40).strip()


def private(path, data, mode=0o600):
    # Link only the complete file. Never overwrite an existing registration.
    folder = path.parent
    need(folder.resolve(strict=True) == folder and folder.stat().st_uid == 0
         and not folder.stat().st_mode & 0o022 and not os.path.lexists(path), path.name)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.flush()
            os.fchmod(tmp.fileno(), mode)
            os.fsync(tmp.fileno())
            os.link(name, path)
        finally:
            name.unlink()
    need(path.read_bytes() == data and stat.S_IMODE(path.stat().st_mode) == mode, path.name)


def check():
    need(os.geteuid() == 0 and sys.stdin.isatty() and sys.stdout.isatty(), "로컬 관리자 콘솔 필요")
    need(os.uname().release == "5.10.157-debian-r3-g3b6b9ca51034-dirty"
         and run("findmnt", "-no", "SOURCE", "/") == "/dev/mmcblk0p24"
         and Path("/sys/fs/ext4/mmcblk0p24/errors_count").read_text().strip() == "0"
         and Path("/sys/block/mmcblk0boot1/force_ro").read_text().strip() == "1",
         "커널 또는 저장소 상태")
    need(run("systemctl", "is-active", "e850-platform.service") == "active", "플랫폼 미준비")
    temps = {}
    for zone in Path("/sys/class/thermal").glob("thermal_zone*"):
        name = (zone / "type").read_text().strip().removesuffix("_THERMAL")
        temp = int((zone / "temp").read_text())
        need(name not in temps and (zone / "mode").read_text().strip() == "enabled"
             and 5000 <= temp < 76000 and temp != 10000, "TMU 상태")
        temps[name] = temp
    need(temps.keys() == {"LITTLE0", "LITTLE1", "G3D"} and
         Path("/sys/kernel/debug/exynos-thermal/emul_call").read_text().strip() == "0", "TMU 보호")


def wifi_data(ssid, suffix, identity, password):
    need(1 <= len(ssid.encode()) <= 32 and not any(c in ssid for c in "\n\r\0"), "SSID")
    need(len(suffix) < 254 and re.fullmatch(
        r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", suffix), "인증 서버 도메인")
    for field in (identity, password):
        need(1 <= len(field.encode()) <= 253 and not any(c in field for c in "\r\n\0"),
             "계정 또는 암호 형식")
    return (f"ctrl_interface=/run/wpa_supplicant\nupdate_config=0\nnetwork={{\n"
            f"ssid={ssid.encode().hex()}\nkey_mgmt=WPA-EAP\nproto=RSN\npairwise=CCMP\n"
            'group=CCMP\neap=TTLS\nphase2="auth=PAP"\n'
            'ca_cert="/etc/ssl/certs/ca-certificates.crt"\n'
            f'domain_suffix_match="{suffix}"\nanonymous_identity="anonymous"\n'
            f"identity={identity.encode().hex()}\npassword={password.encode().hex()}\n"
            f"scan_freq={FREQ}\nfreq_list={FREQ}\n}}\n").encode()


def wifi():
    need(not os.path.lexists(WIFI) and Path("/etc/ssl/certs/ca-certificates.crt").is_file(),
         "기존 프로필이 있거나 CA 묶음 누락")
    print("WPA2-Enterprise TTLS/PAP 전용. 계정과 암호는 root 전용 파일에 복원 가능한 형태로 저장됩니다.")
    data = wifi_data(input("SSID: "), input("관리자가 확인한 인증 서버 도메인: ").strip().lower(),
                     getpass.getpass("Wi-Fi identity: "), getpass.getpass("Wi-Fi password: "))
    check()
    private(WIFI, data)
    print("PROFILE_SAVED")


def pair_data(local, peer, key):
    net = ipaddress.ip_network("100.64.0.0/10")
    need(local != peer and all(ipaddress.IPv4Address(ip) in net for ip in (local, peer)),
         "Tailscale 주소")
    parts = key.split()
    need(len(parts) in (2, 3) and parts[0] == "ssh-ed25519" and len(parts[1]) == 68,
         "Windows ED25519 공개 키")
    raw = base64.b64decode(parts[1], validate=True)
    need(len(raw) == 51 and raw.startswith(b"\0\0\0\x0bssh-ed25519\0\0\0\x20"), "공개 키 형식")
    keyline = f'from="{peer}",restrict,port-forwarding,pty ssh-ed25519 {parts[1]}\n'
    config = (f"Port 2222\nListenAddress {local}\nHostKey /etc/ssh/ssh_host_ed25519_key\n"
              "PidFile /run/sshd/sshd.pid\nAuthorizedKeysFile /etc/ssh/e850-authorized-keys\n"
              f"AllowUsers e850@{peer}\nPermitRootLogin no\nPasswordAuthentication no\n"
              "KbdInteractiveAuthentication no\nAuthenticationMethods publickey\n"
              "PermitEmptyPasswords no\nUsePAM yes\nStrictModes yes\nAllowTcpForwarding local\n"
              "PermitOpen 127.0.0.1:15990\nGatewayPorts no\nAllowAgentForwarding no\n"
              "X11Forwarding no\nPermitTunnel no\nLogLevel ERROR\nSubsystem sftp internal-sftp\n"
              "AllowStreamLocalForwarding no\n")
    return keyline.encode(), config.encode(), f"{local} {peer}\n".encode()


def filter_ready():
    lib = REMOTE / "usr/lib/aarch64-linux-gnu"
    env = dict(os.environ, LD_LIBRARY_PATH=str(lib), XTABLES_LIBDIR=str(lib / "xtables"))
    for name, count in (("iptables", 3), ("ip6tables", 1)):
        lines = run(REMOTE / "usr/sbin" / name, "-S", "INPUT", env=env).splitlines()
        rules = [s for s in lines if s.startswith("-A INPUT ")]
        need(len(rules) >= count and all(" -i tailscale0 " in s and s.endswith(" -j DROP")
                                        for s in rules[:count]), "사설망 수신 제한")


def pair():
    status = json.loads(run(TS, "status", "--json"))
    need(status["BackendState"] == "Running" and status["Self"]["Online"]
         and json.loads(run(TS, "debug", "prefs")).get("ShieldsUp") is True,
         "보드의 Tailscale 로그인과 ShieldsUp 필요")
    local, = [ip for ip in status["TailscaleIPs"] if ":" not in ip]
    peer = input("Windows Tailscale IPv4: ").strip()
    key = input("Windows e850_ed25519.pub: ").strip()
    need(len([p for p in status["Peer"].values() if p["Online"] and
              p["UserID"] == status["Self"]["UserID"] and peer in p["TailscaleIPs"]]) == 1,
         "동일 계정의 온라인 Windows PC를 확인하세요")
    keys, cfg, pairfile = pair_data(local, peer, key)
    host = SSH / "ssh_host_ed25519_key"
    for path in (SSH / "e850-authorized-keys", SSH / "e850-sshd.conf", REMOTE / "access-pair",
                 host, host.with_suffix(".pub")):
        need(not os.path.lexists(path), "기존 등록 파일 보존 " + path.name)
    check()
    run("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", host)
    private(SSH / "e850-authorized-keys", keys, 0o644)
    private(SSH / "e850-sshd.conf", cfg)
    private(REMOTE / "access-pair", pairfile)
    run("systemctl", "start", "e850-access.service")
    rows = run("ss", "-Hltnp", "sport = :2222").splitlines()
    need(len(rows) == 1 and rows[0].split()[3] == local + ":2222" and '"sshd"' in rows[0],
         "SSH 바인딩")
    filter_ready()
    check()
    try:
        run(TS, "set", "--shields-up=false")
        filter_ready()
        run("systemctl", "enable", "e850-access.service")
        need(run("systemctl", "is-enabled", "e850-access.service") == "enabled", "접속 서비스")
    except BaseException:
        run(TS, "set", "--shields-up=true")
        raise
    print("BOARD_VPN", local)
    print("BOARD_HOST_KEY", run("ssh-keygen", "-y", "-f", host).split()[1])
    print(run("ssh-keygen", "-lf", host.with_suffix(".pub")))


def hdmi():
    # The operator must compare the saved env and tested boot variables first.
    ref = Path("/etc/e850/boot1-env.sha256")
    marker = Path("/opt/e850-hdmi-init/authorized")
    need(not os.path.lexists(marker) and not os.path.lexists(ref), "기존 환경 기록 보존")
    expected = input("검토한 boot1 앞 131072 B의 SHA-256: ").strip()
    check()
    with Path("/dev/mmcblk0boot1").open("rb", buffering=0) as f:
        data = f.read(131072)
    need(len(data) == 131072 and hashlib.sha256(data).hexdigest() == expected, "boot1 불일치")
    ref.parent.mkdir(mode=0o700, exist_ok=True)
    private(ref, (expected + "\n").encode())
    private(marker, b"E850-HDMI-AUTONOMOUS-APPROVED\n")
    print("HDMI_NEXT_BOOT")


if __name__ == "__main__":
    os.umask(0o077)
    os.environ["PATH"] = "/usr/sbin:/usr/bin:/sbin:/bin"
    try:
        need(len(sys.argv) == 2 and sys.argv[1] in ("wifi", "pair", "hdmi"), "wifi | pair | hdmi")
        check()
        {"wifi": wifi, "pair": pair, "hdmi": hdmi}[sys.argv[1]]()
    except (KeyError, OSError, ValueError, subprocess.SubprocessError, EOFError) as exc:
        print("STOP", exc, file=sys.stderr)
        sys.exit(1)
