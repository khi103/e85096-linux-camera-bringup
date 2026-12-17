#!/bin/sh
set -eu
# Only two new 0600 host files are writable, never the host directory.
for slot in /e850-output.tar /e850-events; do
    test -f "$slot" && test ! -L "$slot" && test ! -s "$slot" || exit 34
    test "$(stat -c %a "$slot")" = 600 || exit 34
done
exec >/e850-events 2>&1
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 022
cp -a /tools/usr/share/debootstrap /bootstrap
export DEBOOTSTRAP_DIR=/bootstrap
recipe=/bootstrap/scripts/debian-common
test "$(grep -Fc 'required="$required usr-is-merged"' "$recipe")" = 1
sed -i '/^\s*bookworm)\s*$/,/;;/ {s/required="\$required usr-is-merged"/required="$required usrmerge"/; /EXCLUDE_DEPENDENCY=.*usrmerge/d;}' "$recipe"
echo "e08838f66296467fc92526e6174c3b2cf90f84f0e1f650fa39ab6f3911a32f3d  $recipe" | sha256sum -c - >&2
export LC_ALL=C DEBIAN_FRONTEND=noninteractive
test "$(dpkg --print-architecture)" = arm64
test ! -e /target
test ! -L /target
test -d /input/pool
test -f /.dockerenv
ln -s /input/busybox /usr/bin/wget
/input/busybox --list | grep -qx wget
test -z "$(ls /sys/class/net |grep -vx lo)"
if ! /tools/usr/sbin/debootstrap --arch=arm64 --variant=minbase --include="$(cat /input/include)" --no-check-gpg bookworm /target file:///input >&2; then
  if test -e /target/debootstrap/debootstrap.log; then tail -n 24 /target/debootstrap/debootstrap.log >&2; fi
  exit 1
fi
chroot /target dpkg-query -W -f='${Package}\t${Version}\t${Architecture}\n' | sort > /actual
diff -u /input/expect /actual >&2
chroot /target dpkg --audit >/audit
test ! -s /audit
echo ROOTFS_DPKG_OK >&2

# Only newly created files inside the disposable, offline ARM64 container.
cd /target
test -x lib/systemd/systemd
test -L sbin/init
case "$(readlink sbin/init)" in
 /lib/systemd/systemd) ;;
 ../lib/systemd/systemd|../usr/lib/systemd/systemd) ln -sfn /lib/systemd/systemd sbin/init ;;
 *) exit 32 ;;
esac
test ! -e root/.ssh
test -z "$(ls -A home)"
test -d etc/ssh
test ! -L etc/ssh
test ! -L etc/machine-id
rm -f etc/ssh/ssh_host_* etc/machine-id var/lib/dbus/machine-id var/lib/systemd/random-seed
: > etc/machine-id
mkdir -p var/lib/dbus
ln -s /etc/machine-id var/lib/dbus/machine-id
printf '%s\n' 'e850' > etc/hostname
printf '%s\n' '127.0.0.1 localhost' '127.0.1.1 e850' '::1 localhost ip6-localhost ip6-loopback' > etc/hosts
rm -f etc/resolv.conf
: > etc/resolv.conf
printf '%s\n' 'deb https://deb.debian.org/debian bookworm main' 'deb https://deb.debian.org/debian bookworm-updates main' 'deb https://security.debian.org/debian-security bookworm-security main' > etc/apt/sources.list
find var/lib/apt/lists var/cache/apt/archives -type f -delete
find var/log -type f -exec truncate -s 0 '{}' +
test ! -e debootstrap
test ! -L etc/fstab
test -f etc/fstab || : > etc/fstab
test ! -e usr/sbin/policy-rc.d && test ! -L usr/sbin/policy-rc.d || exit 33
test -z "$(find etc/ssh -name 'ssh_host_*' -print)"
test ! -s etc/machine-id
test -z "$(awk -F: '$2 !~ /^[!*]/ {print "unlocked"}' etc/shadow)"
echo ROOTFS_FACTORY_EMPTY >&2
# /dev is a devtmpfs mounted by the initramfs. Avoid device nodes.
tar --numeric-owner --sort=name --acls --xattrs --xattrs-include='*' --one-file-system \
    --exclude='./dev/*' --exclude='./proc/*' --exclude='./run/*' --exclude='./sys/*' --exclude='./tmp/*' \
    -cpf /e850-output.tar .
test -s /e850-output.tar
echo ROOTFS_TAR_OK >&2
