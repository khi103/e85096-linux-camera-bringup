# E850-96 하드웨어 ISP 입력 출처

## 취득 가능한 원본

[96Boards 빌드 문서](https://production.96boards.org/documentation/consumer/e850-96b/build/)가 가리키는 Linaro 매니페스트에서 Android 10과 [Android 13](https://gitlab.com/Linaro/96boards/e850-96/platform/manifest/-/blob/187e1c0a5dfb51cc929808eb40eb76ea690e83ef/default.xml)을 구분했다. 후자는 device/samsung/erd850을 device/samsung/erd3830에 배치한다. [device.mk 527–531행](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850/-/blob/b15a82a94da414496f2ff2d283e368f9d4c008bd/device.mk#L527-531)은 Android vendor/firmware로 복사하는 원본 규칙이다. 이 규칙이 Debian 설치 승인을 의미하지 않는다. [저장소 LICENSE](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850/-/blob/b15a82a94da414496f2ff2d283e368f9d4c008bd/LICENSE)와 NOTICE는 AOSP, Apache-2.0을 표기한다. 개별 바이너리 재배포 조건은 별도로 확인한다. 여기에는 바이너리를 게시하지 않는다.

WSL Ubuntu에서 빈 작업 디렉터리에 공식 원본을 취득하고 파일을 실행하지 않고 확인한다. 아래는 새 호스트용 예시다. 실제 대조 명령은 아래 실행 이력에 있다.

```bash
git clone --bare --filter=blob:none --depth=1 --single-branch -b android13-e850-96 https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850.git erd850.git
git -C erd850.git rev-parse HEAD
git -C erd850.git ls-tree b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera
git -C erd850.git show b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/is_lib.bin | sha256sum
git -C erd850.git show b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/is_rta.bin | sha256sum
```

HEAD가 변경됐다면 전체 이력에서 위 커밋의 존재를 확인하고 그 버전과 해시를 일치시킨다. 해시 불일치 시 사용하지 않는다.

| Android 13 파일 | 바이트 | SHA256 |
|---|---:|---|
| is_lib.bin | 5581712 | 86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968 |
| is_rta.bin | 2496320 | 7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137 |
| setfile_4h5yc.bin | 656956 | 9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26 |
| setfile_5e9.bin 및 setfile_gm1sp.bin 각각 | 656956 | cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a |

- Android 13 두 라이브러리는 끝에서 572바이트 전부터 각각 버전 44바이트가 식별된다. 85a9df0, 2022-10-21. 나머지 528바이트는 ASCII 0이다. 이는 로더의 버전 위치를 확인한 결과다. 서명 인증이나 실제 구동을 입증하지 않는다. 4H5YC는 FRONT, 5E9·GM1SP는 동일한 REAR 표기와 해시다. 이 사실만으로 OV5647 호환성을 인정할 수 없다.
- Android 10 매니페스트 e7d29f3eeaa59efd1d4e22c3eab280cff6a3c12f, erd850 cd24fc8ea5d6fb771ea6db020e60d73d9b288078의 두 파일은 [기존 Android 백업](../EXPERIMENT_LOG.md)의 20fe314e…와 af6d6c0d…에 각각 일치한다. 2021-07-26 버전 필드는 끝에서 44바이트 위치다.
- Android 13 erd850-prebuilts 8a0deab968d773f34ffdd605178e1ad47c2e0ba8의 exynos-itmon.ko vermagic은 5.10.157-android13-4-00020-gd4e11bf4a3d8이다. 해당 커널 d4e11bf4a3d8c036a24a87f78dc32ed1dfdf9c5a와 r3 기반 3b6b9ca5103485746684be1921bc01c0c04c8420의 drivers/media/platform/exynos/camera 트리는 모두 b59ba0d4305e0ce5939311e1ff2d173d6b6b8b4c다. 빌드 설정·학생 변경·실행 중 ABI까지 동일하다는 뜻은 아니다.
- 5.10 is-resourcemgr.c의 is_load_bin, interface/is-interface-library.c의 DDK·RTA 요청과 is-device-ischain.c의 is_itf_setfile → is_ischain_loadsetf → request_binary를 구별한다. DT가 요구하는 setfile_ov5647.bin을 위 배포 트리에서 찾지 못했다. 공급자에 해당 센서·렌즈와 PABLO v8.20.0, 85a9df0에 맞는 튜닝 입력 또는 생성 도구와 검증 규격을 확인해야 한다. 다른 센서 파일의 이름을 바꾸거나 검사 경로를 제거하지 않는다.

## 개발 참고 자료

교수님 원격 main은 조회 당시 GitHub API 404와 Git Repository not found였다. 공개 여부 또는 삭제를 단정할 수 없다. 로컬 ff875bb 및 [접근 가능한 참고 포크 e514a95](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/docs/E85096-LINUX510-BOOT.md#L831)에서 9.6절은 CSIS → WDMA → 메모리, ov5647-cap.py는 Bayer 소프트웨어 변환이다. gen_setfile.py는 Linux v6.6의 센서 레지스터를 is-cis-ov5647-setA.h로 변환한다. module_ov5647.dtsi 39행은 ISP 파일 이름만 지정한다. 이 참고 저장소는 필수 취득 경로에서 제외한다.

## 실행 이력

WSL Ubuntu의 임시 폴더 경로는 실행 당시 값이다. 위에서 설명한 메타데이터만 보존한다. 읽기 전용이며 보드로 복사하거나 실행하지 않았다.

### 참고 버전과 매니페스트

```bash
set -eu
for rev in e7d29f3eeaa59efd1d4e22c3eab280cff6a3c12f 187e1c0a5dfb51cc929808eb40eb76ea690e83ef;do
curl -fsSL --max-time 15 https://gitlab.com/Linaro/96boards/e850-96/platform/manifest/-/raw/$rev/default.xml |grep -iE '(name="linaro"|e850-96/|path="(device/samsung|vendor/samsung|hardware/samsung)|slsi|erd850-prebuilts)'|head -22
done
git ls-remote origin refs/heads/main
d=$(mktemp -d /tmp/e850-reference-XXXXXXXX)
echo "$d"
git clone --quiet --bare --filter=blob:none --single-branch --depth=1 https://github.com/khi103/e85096-dvs-bringup.git "$d/fork"
cd "$d/fork"
git log -1 --format='%H %cs %s'
git ls-tree -r --name-only HEAD|grep -Ei '(setfile|is_lib.bin|is_rta.bin|5647.*(fb|cap|isp)|bypass.sh)'|head -25
git grep -inE 'setfile_ov5647|is_lib.bin|is_rta.bin|ISP 없이|ISP 우회|demosaic' HEAD -- docs/E85096-LINUX510-BOOT.md docs/E85096-OV5647-CHIPID-RAW-LOG.md tools/linux510/ov5647-cap.py modules/ov5647-pablo/files/arch/arm64/boot/dts/exynos/board/erd/camera/module_ov5647.dtsi |cut -c1-235|head -18
```

### 공식 브랜치

```bash
set -eu
cd /tmp/e850-reference-3vsi871c
git -C fork show HEAD:modules/ov5647-pablo/gen_setfile.py|head -17
curl -fsSL --max-time 15 https://gitlab.com/Linaro/96boards/e850-96/platform/manifest/-/raw/187e1c0a5dfb51cc929808eb40eb76ea690e83ef/default.xml |grep -A3 'name="linaro"'|head -4
for p in device/samsung/erd850-prebuilts device/samsung/erd850 platform/vendor/samsung_slsi platform/vendor/samsung platform/hardware/samsung_slsi;do
 echo "$p"
 git ls-remote https://gitlab.com/Linaro/96boards/e850-96/$p.git 'refs/heads/android*-e850-96'
done
```

### 트리 조회

```bash
set -eu
cd /tmp/e850-reference-3vsi871c
for p in device/samsung/erd850-prebuilts platform/vendor/samsung_slsi platform/vendor/samsung device/samsung/erd850 platform/hardware/samsung_slsi; do
 d=$(echo "$p"|tr / _)
 git -c protocol.version=2 clone --quiet --filter=blob:none --bare --depth=1 --no-single-branch --no-tags https://gitlab.com/Linaro/96boards/e850-96/$p.git "$d"
 for rev in android13-e850-96 android10-e850-96; do
  if git -C "$d" rev-parse --verify --quiet "$rev" >/dev/null;then
   git -C "$d" ls-tree -r --name-only "$rev" > "$d-$rev.list"
   wc -l "$d-$rev.list"
   grep -Ei '(/|^)(is_lib|is_rta|setfile[^/]*|fimc_is[^/]*|[^/]*5647[^/]*)\.(bin|so|tar.gz|h|cpp|xml|c|mk|ko)$|/[^/]*(camera|firmware)[^/]*\.(tar.gz|zip|tgz)$' "$d-$rev.list" |head -28
  fi
 done
done
```

### 파일 형식 비교

```bash
set -eu
cd /tmp/e850-reference-3vsi871c
grep -Ei '5647|setfile.*bin|is_(lib|rta)\.' *.list |grep -v 'device_samsung_erd850-android'|head -34
cd device_samsung_erd850
for rev in b15a82a94da414496f2ff2d283e368f9d4c008bd cd24fc8ea5d6fb771ea6db020e60d73d9b288078;do
 git log -1 --format='%H %cs %s' "$rev"
 git ls-tree -r --name-only "$rev" |grep -Ei '(license|notice|copying|firmware/camera/|camera.*mk)'|head -35
 git grep -inE 'firmware/camera/|setfile_|is_(lib|rta)\.bin' "$rev" -- '*.mk' '*.bp' |head -16
done
python3 -I - <<'PY'
import subprocess,hashlib,re
for rev in ('b15a82a94da414496f2ff2d283e368f9d4c008bd','cd24fc8ea5d6fb771ea6db020e60d73d9b288078'):
 for f in ('is_lib.bin','is_rta.bin'):
  b=subprocess.check_output(['git','show',rev+':firmware/camera/'+f])
  print(rev[:8],f,len(b),hashlib.sha256(b).hexdigest())
  if b.startswith(b'version https://git-lfs'):print('LFS pointer');continue
  for offset in (572,44):
   d=b[-offset:][:44]
   print(offset,repr(d.rstrip(b'\0')) if all(x==0 or 32<=x<=126 for x in d) else 'binary')
  print('padding',b[-528:].count(0),'5647 refs',len(re.findall(b'ov5647',b,re.I)))
PY
```

### 빌드 구성

```bash
set -eu
cd /tmp/e850-reference-3vsi871c
git -C device_samsung_erd850 show android13-e850-96:LICENSE |head -17
git -C device_samsung_erd850 show android13-e850-96:NOTICE |head -9
git -C device_samsung_erd850 show android13-e850-96:BoardConfig.mk |grep -inE 'kernel|exynos|3830'|head -14
grep -Ei '\.ko$|boot\.img|^kernel|build.config' device_samsung_erd850-prebuilts-android13-e850-96.list|head -16
git -C device_samsung_erd850-prebuilts ls-tree -r android13-e850-96|grep -iE 'fimc|itmon|camera|\.ko$' |head -14
git -C device_samsung_erd850 show android13-e850-96:device.mk|sed -n '518,535p'
git ls-remote https://gitlab.com/Linaro/96boards/e850-96/kernel.git 'refs/heads/*5.10*'
```

### 공식 커널 버전과 세트파일

```bash
set -eu
cd /tmp/e850-reference-3vsi871c/device_samsung_erd850-prebuilts
rev=8a0deab968d773f34ffdd605178e1ad47c2e0ba8
git ls-tree -r --name-only "$rev" |grep -vE '^modules(_symbols)?/'|head -25
git show "$rev":modules/exynos-itmon.ko |strings |grep -E 'vermagic=|keepdata|Keep data|^srcversion=|^description='
cd ../device_samsung_erd850
python3 -I - <<'PY'
from subprocess import check_output
from hashlib import sha256
for f in ('is_lib.bin','is_rta.bin','setfile_4h5yc.bin','setfile_gm1sp.bin','setfile_5e9.bin'):
 b=check_output(['git','show','b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'+f])
 print(f,len(b),sha256(b).hexdigest(),b[-528:]==b'0'*528,'vtag',b[-64:-12].rstrip(b'\0').decode('ascii','replace') if f.startswith('setfile') else b[-572:-528].decode('ascii'))
PY
```

### 카메라 원본 비교

```bash
set -eu
cd /tmp/e850-reference-3vsi871c
git clone --quiet --bare --depth=1 --filter=blob:none --single-branch -b android-exynos-5.10-linaro-usb https://gitlab.com/Linaro/96boards/e850-96/kernel.git kernel-usb
test "$(git -C kernel-usb rev-parse HEAD)" = d4e11bf4a3d8c036a24a87f78dc32ed1dfdf9c5a
for d in kernel-usb "$HOME/soc-project/linux510-vendor";do
git -C "$d" rev-parse HEAD HEAD:drivers/media/platform/exynos/camera
git -C "$d" ls-tree -r HEAD drivers/media/platform/exynos/camera |cut -f1-2 |grep -E '(is-interface-library.c|is-binary.h|is-v8_20_0/is-config.h|is-resourcemgr.c|is-device-ischain.c)$'|head -10
done
git -C kernel-usb ls-tree -r --name-only HEAD|grep -iE 'ov5647|setfile.*5647'|head -10
```
