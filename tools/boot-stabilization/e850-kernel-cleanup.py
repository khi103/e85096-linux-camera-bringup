#!/usr/bin/env python3
"""STEP 29-6: collect outstanding runtime evidence, build isolated autofs kernel.
No target persistent writes, no reboot; old kernel and all installed modules kept.
Run as normal WSL user. Requires existing e850-auto-v2.py in Public only for verified COM12 routines.
"""
import importlib.util, hashlib, os, pathlib, re, subprocess, sys, time, shlex
P=pathlib.Path
PUBLIC=P('/mnt/c/Users/Public')
BASE=P.home()/'soc-project/linux510-out-base'
SRC=P.home()/'soc-project/linux510-vendor'
OLD=BASE/'systemd-kernel-RgINyh'
REL='5.10.157-debian-g3b6b9ca51034-dirty'
HASHES={'.config':'1e18aeb00fb1c34aee2780a833c4e2ac3a37381b695d49b72e593125896e3a59','arch/arm64/boot/Image':'6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc','Module.symvers':'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6'}
BOOTSTRAP_SHA='1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20'
LOG=None

def note(s):
    print(s,flush=True)
    if LOG: LOG.write(s+'\n'); LOG.flush()
def need(ok,s):
    if not ok: raise RuntimeError(s)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def cmd(args, timeout=30):
    r=subprocess.run([str(x) for x in args],capture_output=True,text=True,errors='replace',timeout=timeout)
    return r.returncode,r.stdout+r.stderr

def runtime():
    old=PUBLIC/'e850-auto-v2.py'
    need(sha(old)==BOOTSTRAP_SHA,'COM12 helper identity mismatch')
    # Load only the known helper, do not call its main (which writes env).
    spec=importlib.util.spec_from_file_location('e850_verified_transport',old);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    queries=[
        ('RNG_REGISTRATION','cat /sys/class/misc/hw_random/rng_current /sys/class/misc/hw_random/rng_available; ls -l /dev/hwrng; lsmod | grep -Ei "rng|trng|random" || true; find /sys/firmware/devicetree/base -iname "*rng*" -o -iname "*random*"; find /lib/modules/$(uname -r) -type f | grep -Ei "rng|trng|random" || true'),
        ('JOURNAL_STATE','date -u; cat /proc/uptime; ls -l /dev/rtc* 2>/dev/null || true; cat /sys/class/rtc/rtc0/date /sys/class/rtc/rtc0/time 2>/dev/null || true; journalctl --list-boots --no-pager; journalctl --disk-usage; systemctl show systemd-journald.service -p ActiveState -p Result -p TimeoutStopUSec -p KillMode -p Restart'),
        ('JOURNAL_VERIFY','timeout 20 journalctl --verify --no-pager 2>&1; echo JOURNAL_VERIFY_RC=$?; journalctl -b -u systemd-journald --no-pager -n 20; true'),
        ('EARLY_FIRMWARE','ls -l /lib/firmware/regulatory.db* /usr/lib/firmware/regulatory.db* 2>/dev/null || true; dpkg-query -W wireless-regdb 2>/dev/null || true; cat /proc/filesystems; true'),
    ]
    blocks=['try{','OpenPort 15',"$s=Query 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r'",'Write-Output $s',"if($s -notmatch '(?m)^systemd\\s*$' -or $s -notmatch '(?m)^/dev/mmcblk0p24\\s+ext4\\s+rw(?:,|\\s|$)' -or $s -notmatch '(?m)^5\\.10\\.157-debian-g3b6b9ca51034-dirty\\s*$'){throw 'Wrong Debian root/kernel'}"]
    for label, q in queries:
        blocks += [f"Write-Output '=== {label} ==='", "$s=Query '"+q.replace("'","''")+"'",'Write-Output $s']
    blocks += ["Write-Output 'RUNTIME_EVIDENCE_COMPLETE'", "}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}", 'finally{if($p -and $p.IsOpen){$p.Close()}}']
    rc,out=m.powershell(m.PS_COMMON+'\n'+'\n'.join(blocks),180)
    note(out);need(rc==0 and 'RUNTIME_EVIDENCE_COMPLETE' in out,'Runtime evidence incomplete; no build started')

BUILD=r'''#!/usr/bin/env bash
set -Eeuo pipefail
BASE="$HOME/soc-project/linux510-out-base"
SRC="$HOME/soc-project/linux510-vendor"
OLD="$BASE/systemd-kernel-RgINyh"
NEW="$1"
LLVM_BIN="$HOME/soc-project/toolchains/clang-r450784e/bin"
SNAP="$BASE/boot-integration-inputs-jrq56oss/local-source/vendor-tree.diff"
JOBS=${JOBS:-2}
[[ "$JOBS" =~ ^[1-9][0-9]*$ ]]
[[ $(git -C "$SRC" rev-parse HEAD) == 3b6b9ca5103485746684be1921bc01c0c04c8420 ]]
git -C "$SRC" diff --no-ext-diff --no-textconv --binary HEAD | cmp - "$SNAP"
[[ $(df -Pk "$BASE" | awk 'NR==2{print $4}') -ge 16777216 ]]
export PATH="$LLVM_BIN:$PATH"
[[ -x "$LLVM_BIN/clang" && -x "$LLVM_BIN/ld.lld" ]]
for t in make modinfo depmod aarch64-linux-gnu-gcc arm-linux-gnueabi-gcc python3; do command -v "$t" >/dev/null; done
cp "$OLD/.config" "$NEW/.config"
cp "$OLD/.config" "$NEW/config.before"
cp "$SNAP" "$NEW/source.diff"
FLAGS=(ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__)
kmake() { make -C "$SRC" O="$NEW" "${FLAGS[@]}" "$@"; }
# Build a separate, uniquely named kernel; keep old running kernel/modules intact.
"$SRC/scripts/config" --file "$NEW/.config" -e AUTOFS_FS --set-str LOCALVERSION '-debian-r2'
kmake olddefconfig
"$SRC/scripts/diffconfig" "$NEW/config.before" "$NEW/.config" | tee "$NEW/config.diff"
grep -qx 'CONFIG_AUTOFS_FS=y' "$NEW/.config"
grep -qx 'CONFIG_LOCALVERSION="-debian-r2"' "$NEW/.config"
python3 - "$NEW/config.before" "$NEW/.config" <<'CHECK'
import sys
from pathlib import Path
def config(p):
    out={}
    for l in Path(p).read_text().splitlines():
        if l.startswith('CONFIG_') and '=' in l:
            k,v=l.split('=',1);out[k]=v
        elif l.startswith('# CONFIG_') and l.endswith(' is not set'):out[l[2:-11]]='n'
    return out
old,new=map(config,sys.argv[1:]);changes={k:(old.get(k),new.get(k)) for k in old.keys()|new.keys() if old.get(k)!=new.get(k)}
assert set(changes)=={'CONFIG_AUTOFS_FS','CONFIG_LOCALVERSION'},changes
print('Minimal configuration delta: PASS',changes)
CHECK
kmake -j"$JOBS" Image modules
REL=$(cat "$NEW/include/config/kernel.release")
[[ "$REL" == 5.10.157-debian-r2-g3b6b9ca51034-dirty ]]
for m in e850-vbus e850-cpuhp; do
    EXT="$NEW/ext-$m";mkdir "$EXT"
    find "$BASE/ext-$m" -maxdepth 1 -type f \( -name Kbuild -o -name Makefile -o -name '*.c' -o -name '*.h' \) ! -name '*.mod.c' -exec cp -t "$EXT" -- {} +
    [[ -f "$EXT/Kbuild" || -f "$EXT/Makefile" ]]
    kmake M="$EXT" -j"$JOBS" modules
    [[ -f "$EXT/$m.ko" ]]
done
STAGE="$NEW/module-root";MODDIR="$STAGE/lib/modules/$REL"
mkdir -p "$MODDIR/kernel" "$MODDIR/extra"
while IFS= read -r m; do
    [[ "$m" == *.ko && "$m" != /* && "$m" != *..* && -f "$NEW/$m" ]]
    install -D -m 644 "$NEW/$m" "$MODDIR/kernel/$m"
done < "$NEW/modules.order"
for m in e850-vbus e850-cpuhp; do install -m 644 "$NEW/ext-$m/$m.ko" "$MODDIR/extra/$m.ko";done
sed 's|^|kernel/|' "$NEW/modules.order" > "$MODDIR/modules.order"
for f in modules.builtin modules.builtin.modinfo; do [[ ! -f "$NEW/$f" ]] || cp "$NEW/$f" "$MODDIR/$f";done
depmod -b "$STAGE" "$REL"
[[ $(find "$MODDIR" -type f -name '*.ko' | wc -l) -eq 144 ]]
while IFS= read -r -d '' ko; do v=$(modinfo -F vermagic "$ko");[[ ${v%% *} == "$REL" ]];done < <(find "$MODDIR" -type f -name '*.ko' -print0)
for m in fimc-is is-cis-ov5647 dpu dw_mmc-exynos e850-vbus; do
    modprobe -C /dev/null -d "$STAGE" -S "$REL" --show-depends "$m" > "$NEW/deps-$m.txt"
    [[ -s "$NEW/deps-$m.txt" ]]
done
printf '%s\n' "$REL" > "$NEW/kernel.release"
(cd "$NEW" && sha256sum .config arch/arm64/boot/Image Module.symvers modules.order > SHA256SUMS)
(cd "$MODDIR" && find . -type f -name '*.ko' -print0 | sort -z | xargs -0 sha256sum > "$NEW/module-files.sha256")
echo 'AUTOFS_CANDIDATE_HOST_PASS'
'''

def main():
    global LOG
    need(os.geteuid()!=0,'Run as ordinary WSL user, NOT sudo')
    path=PUBLIC/('e850-cleanup-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('x',encoding='utf-8') as LOG:
        try:
            note('LOG: '+str(path))
            for p,h in HASHES.items():need(sha(OLD/p)==h,'Known working kernel artifact changed: '+p)
            note('Existing working kernel identity PASS')
            runtime()
            note('=== ACTUAL VENDOR CONFIG AND RNG SOURCE ===')
            for line in (OLD/'.config').read_text().splitlines():
                if re.search(r'CONFIG_(?:AUTOFS_FS|BINFMT_MISC|HW_RANDOM\w*|\w*TRNG\w*|RTC_CLASS|RTC_DRV_\w+|MODULE_SIG\w*|MODULE_FORCE_LOAD|MODVERSIONS|CFI\w*|LTO\w*|FW_LOADER\w*|CFG80211\w*|TMPFS\w*|POSIX_MQUEUE\w*|CGROUP_PIDS)\b',line):note(line)
            for p in sorted((SRC/'drivers/char/hw_random').glob('*exynos*')):
                note(str(p.relative_to(SRC)))
                if p.suffix=='.c':note('\n'.join(x for x in p.read_text(errors='replace').splitlines() if re.search(r'compatible|smc|SMC|hwrng_register|\.name\s*=',x))[:16000])
            rc,out=cmd(['git','-C',SRC,'grep','-n','-i','-E','trng|samsung,exynos[^" ]*-rng|samsung,exynos[^" ]*-random','--','arch/arm64/boot/dts/exynos','arch/arm64/boot/dts/samsung','drivers/char/hw_random/Kconfig','drivers/char/hw_random/Makefile'],60)
            note(out[:24000]);note('RNG_SOURCE_SEARCH_RC='+str(rc))
            rc,out=cmd(['find',OLD/'module-root','-type','f','-iname','*rng*.ko']);note(out)
            import tempfile
            new=P(tempfile.mkdtemp(prefix='cleanup-kernel-',dir=BASE));note('CANDIDATE_DIR='+str(new))
            b=new/'build-cleanup.sh';b.write_text(BUILD)
            note('Building isolated kernel with AUTOFS_FS=y; full log: '+str(new/'build.log'))
            with (new/'build.log').open('w') as f:
                p=subprocess.run(['bash',str(b),str(new)],stdout=f,stderr=subprocess.STDOUT)
            lines=(new/'build.log').read_text(errors='replace').splitlines();note('\n'.join(lines[-35:]))
            need(p.returncode==0 and 'AUTOFS_CANDIDATE_HOST_PASS' in lines,'Candidate build failed; see full build.log')
            for p,h in HASHES.items():need(sha(OLD/p)==h,'Original artifact unexpectedly changed: '+p)
            note((new/'config.diff').read_text());note((new/'SHA256SUMS').read_text());note((new/'kernel.release').read_text());note('AUTOFS_BUILD_PASS_HOST_ONLY; no board changes or reboot')
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e));return 1
        finally:note('UPLOAD ONLY: '+str(path))
    return 0
if __name__=='__main__':sys.exit(main())
