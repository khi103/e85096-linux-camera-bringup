#!/usr/bin/env bash
# Build a Debian 12 ARM64 root filesystem IMAGE on the WSL host only.
# No board access, flash, partition changes, or modifications to existing builds.
# Based on the package/service choices in the professor's tools/linux510/build-rootfs.sh.
set -Eeuo pipefail

if [[ ${1:-} == --inside-container ]]; then
    R=$(mktemp -d /tmp/e850-debian.XXXXXX)
    KVER=$(cat /output/kernel.release)
    export DEBIAN_FRONTEND=noninteractive
    apt-get -q update
    apt-get -qy install debootstrap e2fsprogs kmod ca-certificates
    debootstrap --arch=arm64 --variant=minbase \
      --include=systemd-sysv,udev,kmod,iproute2,iputils-ping,procps,less,nano,sudo,openssh-server,i2c-tools,v4l-utils,python3,python3-numpy,ca-certificates,dbus,wpasupplicant,iw,wireless-regdb \
      bookworm "$R" https://deb.debian.org/debian

    printf 'e850-96\n' > "$R/etc/hostname"
    printf '127.0.0.1 localhost\n127.0.1.1 e850-96\n' > "$R/etc/hosts"
    printf 'LABEL=rootfs / ext4 defaults,noatime 0 1\n' > "$R/etc/fstab"
    mkdir -p "$R/lib/modules/$KVER" "$R/etc/modprobe.d" "$R/etc/e850"
    cp -a "/modules/$KVER/." "$R/lib/modules/$KVER/"
    [[ $(find "$R/lib/modules/$KVER" -type f -name '*.ko' | wc -l) -eq 144 ]]
    depmod -b "$R" "$KVER"

    # Initial validation image: do not let udev autoload untested vendor drivers.
    # Explicit modprobe and the verified early-initramfs plans remain available.
    # Save the reference policy too; it is NOT an additional active configuration.
    cp /reference/autoload.deny "$R/etc/e850/reference-autoload.deny"
    : > /output/module-names.txt
    while IFS= read -r -d '' ko; do
        modinfo -F name "$ko" >> /output/module-names.txt
    done < <(find "$R/lib/modules/$KVER" -type f -name '*.ko' -print0)
    [[ $(wc -l < /output/module-names.txt) -eq 144 ]]
    { printf '# E850 initial validation: alias autoload blocked; explicit modprobe allowed.\n';
      sort -u /output/module-names.txt | sed 's/^/blacklist /';
    } > "$R/etc/modprobe.d/e850-validation.conf"

    # Keep the known local ACM path. No debug-UART getty, no LK reboot helpers.
    mkdir -p "$R/etc/systemd/system/serial-getty@ttyGS0.service.d"
    cat > "$R/etc/systemd/system/serial-getty@ttyGS0.service.d/autologin.conf" <<'EOT'
[Service]
ExecStart=
ExecStartPre=/bin/sh -c 'until grep -qx configured /sys/class/udc/*/state; do sleep 1; done'
ExecStart=-/sbin/agetty --autologin root --keep-baud 115200 %I $TERM
EOT
    chroot "$R" systemctl enable serial-getty@ttyGS0.service
    chroot "$R" systemctl mask serial-getty@ttySAC0.service
    chroot "$R" useradd -m -s /bin/bash -G sudo,video e850
    # No default password and no network login until configured through local ACM.
    chroot "$R" systemctl disable ssh.service

    # Reuse the professor's hardware tools verbatim from the local reference clone.
    # HDMI and Wi-Fi services are installed, not enabled until validated on this board.
    for f in fb-test.py fb-hold.py ov5647-cap.py raw10-view.py e850-wifi.sh; do
        install -m 755 "/reference/$f" "$R/usr/local/bin/$f"
    done
    install -m 755 /reference/lt8912b-hdmi.sh "$R/usr/local/sbin/lt8912b-hdmi.sh"
    for s in e850-hdmi.service e850-wifi.service; do
        install -m 644 "/reference/$s" "$R/etc/systemd/system/$s"
    done
    mkdir -p "$R/vendor/etc/wifi" "$R/lib/firmware" "$R/lib/etc"
    ln -sfn /vendor/etc/wifi "$R/lib/etc/wifi"

    # Verify a few key user-space packages and module dependency graphs offline.
    [[ $(chroot "$R" dpkg --print-architecture) == arm64 ]]
    chroot "$R" test -x /sbin/init
    chroot "$R" test -x /usr/bin/python3
    for m in fimc-is is-cis-ov5647 dpu; do
        modprobe -C /dev/null -d "$R" -S "$KVER" --show-depends "$m" > "/output/deps-$m.txt"
        [[ -s "/output/deps-$m.txt" ]]
    done
    chroot "$R" dpkg-query -W > /output/packages.txt
    printf 'rootfs image only; NOT installed; HDMI/Wi-Fi disabled; local ACM root autologin; Wi-Fi firmware pending.\n' > /output/BUILD_SCOPE.txt

    # Keep a raw ext4 image (sparse host file); do not create or modify physical partitions.
    truncate -s 3G /output/rootfs.ext4
    mke2fs -q -F -t ext4 -L rootfs -d "$R" /output/rootfs.ext4
    e2fsck -fn /output/rootfs.ext4
    (cd /output && sha256sum rootfs.ext4 > SHA256SUMS)
    ls -lh /output/rootfs.ext4
    echo 'DEBIAN ARM64 ROOTFS BUILD: PASS (HOST IMAGE ONLY)'
    exit 0
fi

BUILD="$HOME/soc-project/linux510-out-base"
REF="$HOME/soc-project/e85096-dvs-bringup/tools/linux510"
STAGING="$BUILD/stage1-initramfs/root/lib/modules"
SCRIPT=$(readlink -f "$0")
KVER=$(cat "$BUILD/include/config/kernel.release")
[[ "$KVER" == '5.10.157-g3b6b9ca51034-dirty' ]] || { echo "Unexpected kernel release: $KVER" >&2; exit 1; }
[[ -d "$STAGING/$KVER" ]]
[[ $(find "$STAGING/$KVER" -type f -name '*.ko' | wc -l) -eq 144 ]] || { echo 'Expected original 144-module staging tree.' >&2; exit 1; }
for f in build-rootfs.sh autoload.deny fb-test.py fb-hold.py ov5647-cap.py raw10-view.py e850-wifi.sh lt8912b-hdmi.sh e850-hdmi.service e850-wifi.service; do
    [[ -f "$REF/$f" ]] || { echo "Missing reference file: $REF/$f" >&2; exit 1; }
done
command -v docker >/dev/null
FREE_KIB=$(df -Pk "$BUILD" | awk 'NR==2{print $4}')
[[ "$FREE_KIB" -ge 6291456 ]] || { echo 'Less than 6 GiB free on the output filesystem.' >&2; exit 1; }
OUT=$(mktemp -d "$BUILD/debian12-rootfs-XXXXXX")
printf '%s\n' "$KVER" > "$OUT/kernel.release"
(cd "$REF" && sha256sum build-rootfs.sh autoload.deny fb-test.py fb-hold.py ov5647-cap.py raw10-view.py e850-wifi.sh lt8912b-hdmi.sh e850-hdmi.service e850-wifi.service) > "$OUT/reference-tools.sha256"
git -C "$REF" rev-parse HEAD > "$OUT/reference-commit.txt"
printf 'OUTPUT DIRECTORY: %s\n' "$OUT"
# The reference uses privileged ARM64 Docker for debootstrap. No target devices or
# build output directories are mounted for writing; only the new output directory.
sudo docker run --rm --platform linux/arm64 --privileged \
    --mount "type=bind,source=$SCRIPT,target=/build.sh,readonly" \
    --mount "type=bind,source=$STAGING,target=/modules,readonly" \
    --mount "type=bind,source=$REF,target=/reference,readonly" \
    --mount "type=bind,source=$OUT,target=/output" \
    ubuntu:22.04 bash /build.sh --inside-container 2>&1 | tee "$OUT/build.log"
[[ -s "$OUT/rootfs.ext4" && -s "$OUT/SHA256SUMS" ]]
(cd "$OUT" && sha256sum -c SHA256SUMS)
printf 'ROOTFS_READY=%s\n' "$OUT"
