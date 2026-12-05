#!/usr/bin/env bash
# Host-only Android sparse conversion of the verified integrated image.
# No fastboot device commands, mount, eMMC access, or installation.
set -Eeuo pipefail
BASE="$HOME/soc-project/linux510-out-base"
SRC="$BASE/debian-integrated-fzq_8b47/rootfs-integrated.ext4"
EXPECTED=2825d9e4000e58d59e9a24736e2284587b90261aabf752ade20f19f84c4d53fb
SIZE=3221225472
for t in img2simg simg2img python3 fastboot; do
    command -v "$t" >/dev/null || { echo "Missing host tool: $t" >&2; exit 1; }
done
[[ -f "$SRC" && ! -L "$SRC" && $(stat -c %s "$SRC") == "$SIZE" ]]
[[ $(df -Pk "$BASE" | awk 'NR==2{print $4}') -ge 8388608 ]] || { echo 'Need at least 8 GiB free in WSL.' >&2; exit 1; }
OUT=$(mktemp -d "$BASE/flash-prep-XXXXXX")
trap 'echo "Preparation stopped; keep $OUT for diagnosis." >&2' ERR
echo "FLASH_PREP_DIR=$OUT"
SPARSE="$OUT/rootfs-integrated.simg"
# Normal mode deliberately avoids -s (host hole skipping).
img2simg "$SRC" "$SPARSE" 4096
python3 - "$SPARSE" "$SIZE" <<'PY' | tee "$OUT/sparse-layout.txt"
import struct
import sys
from pathlib import Path
p = Path(sys.argv[1])
size = int(sys.argv[2])
with p.open('rb') as f:
    magic, major, minor, fh, ch, bs, blocks, chunks, checksum = struct.unpack('<I4H4I', f.read(28))
    assert magic == 0xed26ff3a and major == 1 and fh == 28 and ch == 12
    assert bs == 4096 and blocks * bs == size
    covered = 0
    counts = {0xcac1: 0, 0xcac2: 0, 0xcac3: 0, 0xcac4: 0}
    for _ in range(chunks):
        typ, _, n, total = struct.unpack('<2H2I', f.read(12))
        assert typ in counts and total >= ch
        payload = total - ch
        if typ == 0xcac1:
            assert n > 0 and payload == n * bs
        elif typ == 0xcac2:
            assert n > 0 and payload == 4
        elif typ == 0xcac3:
            raise SystemExit('DONT_CARE chunk present: do not install this image')
        else:
            assert n == 0 and payload == 4
        counts[typ] += 1
        covered += n
        assert covered <= blocks and f.tell() + payload <= p.stat().st_size
        f.seek(payload, 1)
    assert covered == blocks and f.tell() == p.stat().st_size
print(f'Sparse header: version {major}.{minor}, block size {bs}, expanded bytes {size}')
print(f'RAW={counts[0xcac1]} FILL={counts[0xcac2]} DONT_CARE={counts[0xcac3]} CRC32={counts[0xcac4]}')
print('SPARSE LAYOUT: PASS (full logical block coverage)')
PY
simg2img "$SPARSE" "$OUT/roundtrip.ext4"
[[ $(stat -c %s "$OUT/roundtrip.ext4") == "$SIZE" ]]
(cd "$OUT" && printf '%s  roundtrip.ext4\n' "$EXPECTED" | sha256sum -c -)
# Delete only the temporary verified host reconstruction, never the original.
rm -- "$OUT/roundtrip.ext4"
(cd "$OUT" && sha256sum rootfs-integrated.simg | tee SHA256SUMS)
stat -c 'Sparse bytes: %s' "$SPARSE"
dpkg-query -W -f='${Package} ${Version}\n' android-sdk-libsparse-utils | tee "$OUT/host-tools.txt"
fastboot --version 2>&1 | tee -a "$OUT/host-tools.txt"
if [[ -f "$HOME/soc-project/u-boot/.config" ]]; then
    grep -E '^(CONFIG_(FASTBOOT_FLASH_MMC(_DEV)?|FASTBOOT_BUF_ADDR|FASTBOOT_BUF_SIZE|CMD_FASTBOOT|FASTBOOT|CMD_EXT4|FS_EXT4|ENV_IS_IN_MMC|SYS_MMC_ENV_DEV|SYS_MMC_ENV_PART|ENV_MMC_DEVICE_INDEX|ENV_MMC_EMMC_HW_PARTITION|ENV_OFFSET|ENV_SIZE)=)' "$HOME/soc-project/u-boot/.config" | tee "$OUT/uboot-config-excerpt.txt" || true
fi
printf '%s\n' 'Host sparse preparation only; actual partition and transfer limit require on-board verification.' 'Original ext4 and recovery artifacts unchanged; no installation.' > "$OUT/BOOT_SCOPE.txt"
echo "FLASH_PREP_READY=$OUT"
echo 'SPARSE IMAGE PREPARATION: PASS (HOST ONLY; NOT FLASHED)'
