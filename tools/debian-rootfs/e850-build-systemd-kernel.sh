#!/usr/bin/env bash
# Host-only Debian compatibility kernel. Original recovery artifacts are retained.
set -Eeuo pipefail
BASE="$HOME/soc-project/linux510-out-base"
SRC="$HOME/soc-project/linux510-vendor"
LLVM_BIN="$HOME/soc-project/toolchains/clang-r450784e/bin"
OLDREL=5.10.157-g3b6b9ca51034-dirty
OLD_CONFIG=bdd6b8b5ce10afe37568578bfb167f5ae2443563bbf9741dfec5ff09a6036920
SRC_HEAD=3b6b9ca5103485746684be1921bc01c0c04c8420
SNAP="$BASE/boot-integration-inputs-jrq56oss/local-source/vendor-tree.diff"
JOBS=${JOBS:-2}
[[ "$JOBS" =~ ^[1-9][0-9]*$ ]] || { echo 'Invalid JOBS'; exit 1; }
[[ $(git -C "$SRC" rev-parse HEAD) == "$SRC_HEAD" ]]
[[ -f "$SNAP" ]]
git -C "$SRC" diff --no-ext-diff --no-textconv --binary HEAD | cmp - "$SNAP"
printf '%s  %s\n' "$OLD_CONFIG" "$BASE/.config" | sha256sum -c -
[[ $(cat "$BASE/include/config/kernel.release") == "$OLDREL" ]]
[[ $(df -Pk "$BASE" | awk 'NR==2{print $4}') -ge 16777216 ]] || { echo 'Need at least 16 GiB free for an isolated kernel build; existing output retained.'; exit 1; }
export PATH="$LLVM_BIN:$PATH"
[[ -x "$LLVM_BIN/clang" && -x "$LLVM_BIN/ld.lld" ]]
for t in make modinfo depmod aarch64-linux-gnu-gcc arm-linux-gnueabi-gcc python3; do command -v "$t" >/dev/null; done
NEW=$(mktemp -d "$BASE/systemd-kernel-XXXXXX")
echo "SYSTEMD_KERNEL_DIR=$NEW"
exec > >(tee "$NEW/build.log") 2>&1
trap 'echo "BUILD STOPPED at line $LINENO; keep $NEW/build.log" >&2' ERR
cp "$BASE/.config" "$NEW/.config"
cp "$BASE/.config" "$NEW/config.before"
cp "$SNAP" "$NEW/source.diff"
FLAGS=(ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__)
kmake() { make -C "$SRC" O="$NEW" "${FLAGS[@]}" "$@"; }
# Only the explicit missing systemd requirement is changed, plus a unique release.
# Vendor firmware helper, optional namespace/controllers and all hardware options remain as before.
"$SRC/scripts/config" --file "$NEW/.config" -e FHANDLE --set-str LOCALVERSION '-debian'
kmake olddefconfig
"$SRC/scripts/diffconfig" "$NEW/config.before" "$NEW/.config" | tee "$NEW/config.diff"
grep -qx 'CONFIG_FHANDLE=y' "$NEW/.config"
grep -qx 'CONFIG_LOCALVERSION="-debian"' "$NEW/.config"
python3 - "$NEW/config.before" "$NEW/.config" <<'PY'
import sys
from pathlib import Path

def config(p):
    out = {}
    for l in Path(p).read_text().splitlines():
        if l.startswith('CONFIG_') and '=' in l:
            k,v=l.split('=',1);out[k]=v
        elif l.startswith('# CONFIG_') and l.endswith(' is not set'):
            out[l[2:-11]]='n'
    return out
old,new=map(config,sys.argv[1:])
changes={k:(old.get(k),new.get(k)) for k in old.keys()|new.keys() if old.get(k)!=new.get(k)}
extra=set(changes)-{'CONFIG_FHANDLE','CONFIG_LOCALVERSION'}
if extra:
    raise SystemExit('Unexpected config changes; review before build: '+str({k:changes[k] for k in sorted(extra)}))
print('Minimal configuration delta: PASS')
PY
kmake -j"$JOBS" Image modules
REL=$(cat "$NEW/include/config/kernel.release")
[[ "$REL" != "$OLDREL" && "$REL" == *-debian* ]]
echo "New kernel release: $REL"
# Rebuild the two existing external modules against the new Module.symvers.
for m in e850-vbus e850-cpuhp; do
    OLD="$BASE/ext-$m"
    EXT="$NEW/ext-$m"
    mkdir "$EXT"
    find "$OLD" -maxdepth 1 -type f \( -name Kbuild -o -name Makefile -o -name '*.c' -o -name '*.h' \) ! -name '*.mod.c' -exec cp -t "$EXT" -- {} +
    [[ -f "$EXT/Kbuild" || -f "$EXT/Makefile" ]]
    kmake M="$EXT" -j"$JOBS" modules
    [[ -f "$EXT/$m.ko" ]]
done
# Copy built module objects without modifying/signature-stripping original bytes.
STAGE="$NEW/module-root"
MODDIR="$STAGE/lib/modules/$REL"
mkdir -p "$MODDIR/kernel" "$MODDIR/extra"
while IFS= read -r m; do
    [[ "$m" == *.ko && "$m" != /* && "$m" != *..* && -f "$NEW/$m" ]]
    install -D -m 644 "$NEW/$m" "$MODDIR/kernel/$m"
done < "$NEW/modules.order"
for m in e850-vbus e850-cpuhp; do install -m 644 "$NEW/ext-$m/$m.ko" "$MODDIR/extra/$m.ko"; done
sed 's|^|kernel/|' "$NEW/modules.order" > "$MODDIR/modules.order"
for f in modules.builtin modules.builtin.modinfo; do [[ ! -f "$NEW/$f" ]] || cp "$NEW/$f" "$MODDIR/$f"; done
depmod -b "$STAGE" "$REL"
[[ $(find "$MODDIR" -type f -name '*.ko' | wc -l) -eq 144 ]]
while IFS= read -r -d '' ko; do
    v=$(modinfo -F vermagic "$ko")
    [[ ${v%% *} == "$REL" ]]
done < <(find "$MODDIR" -type f -name '*.ko' -print0)
for m in fimc-is is-cis-ov5647 dpu dw_mmc-exynos e850-vbus; do
    modprobe -C /dev/null -d "$STAGE" -S "$REL" --show-depends "$m" > "$NEW/deps-$m.txt"
    [[ -s "$NEW/deps-$m.txt" ]]
done
printf '%s\n' "$REL" > "$NEW/kernel.release"
(cd "$NEW" && sha256sum .config arch/arm64/boot/Image Module.symvers modules.order > SHA256SUMS)
(cd "$MODDIR" && find . -type f -name '*.ko' -print0 | sort -z | xargs -0 sha256sum > "$NEW/module-files.sha256")
printf '%s  %s\n' "$OLD_CONFIG" "$BASE/.config" | sha256sum -c -
echo 'SYSTEMD KERNEL BUILD: PASS (HOST ONLY; MODULES STAGED; NOT BOOT TESTED)'
echo "SYSTEMD_KERNEL_READY=$NEW"
