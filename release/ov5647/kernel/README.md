# E850-96 기본 커널 빌드

## 원본과 기여

| 구분 | 출처와 대조 기준 | 적용 이유 |
| --- | --- | --- |
| 기본 Linux | [Linaro E850-96 kernel](https://gitlab.com/Linaro/96boards/e850-96/kernel/-/tree/3b6b9ca5103485746684be1921bc01c0c04c8420), 5.10.157. Git 트리 `b4309e5add56e0505fb2cd9d59eb4bf82095dacb` | Samsung Exynos 850용 커널과 Pablo 카메라 드라이버, Mali, SCSC, 전원·열 관리의 공통 ABI다. |
| 보드용 참고 변경 | Philip Kim(philipdekim-OnD01)의 E850-96 개발 참고 구현 `ff875bb8fa31bfece6f6b1e937374761fea31170`. 원래 위치는 `modules/ov5647-pablo/files/`, `modules/e850-hdmi/files/`, `modules/e850-cpuhp/`, `modules/e850-vbus/` | 벤더에 없던 OV5647 CIS C·H·setA, 카메라 DTSI 2개, HDMI DTSI와 LT8912B 패널 C 파일은 원문 7개와 일치했다. 각 파일의 GPL-2.0 고지를 유지했다. 별도 저장소에서 가져오지 않는다. |
| 무선 규제 인증서 | Chen-Yu Tsai의 [Linux 공개 인증서](https://github.com/torvalds/linux/blob/3c2a8ebe3fe66a5f77d4c164a0bea8e2ff37b455/net/wireless/certs/wens.hex) | 실제 regulatory.db의 서명 검증을 유지한다. 공개 DER의 바이트 배열이며 서명용 개인 키는 없다. |
| 프로젝트 통합 | [패치](e850-base.patch)와 [커널 설정](kernel.config), [모듈 순서](modules.order) | HDMI 패널 선택, CSI 수신, OV5647 센서와 보드 DT, Kconfig 및 Makefile 변경을 반영하고 벤더의 기본 보드 가정을 수정했다. Debian의 autofs 등을 켜고 USB dummy HCD를 제외했다. 개별 모듈의 이후 교체는 별도다. |
| 외부 모듈 | [VBUS](../../../modules/e850-vbus/README_KO.md), [CPUHP](e850-cpuhp/e850-cpuhp.c) | USB 장치 모드 초기화에는 VBUS가 사용된다. CPUHP는 원래 기본 빌드의 호환성을 확인하는 보존 대상이다. 현재 8코어 기동에서 수동으로 적재하지 않는다. |
| 컴파일러 | [AOSP Clang](https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+/5538393cf30cb39da6d53730a9b85f36958230da/clang-r450784e/), Android 8508608, 14.0.7 | ThinLTO, CFI와 심벌 버전 계산을 포함하는 실제 커널 빌드 도구를 고정했다. |

원 저작자와 원본 파일의 저작권 및 라이선스 고지를 유지한다. Linux의 [COPYING](https://gitlab.com/Linaro/96boards/e850-96/kernel/-/blob/3b6b9ca5103485746684be1921bc01c0c04c8420/COPYING), 각 파일의 SPDX 및 [GPL-2.0 전문](COPYING)을 참고한다. 커널과 별도 사용자 공간 바이너리·펌웨어의 권리 조건은 개별 원본에서 확인한다.

## WSL Ubuntu 24.04에서 사용하는 명령

기존 PC의 빌드 경로와 키를 읽지 않는다. Linux 홈의 새 작업 폴더에서 일반 계정으로 실행한다. 4개 논리 CPU와 약 8 GiB RAM 환경에서 처음부터 재현을 확인하기 위해 3개 작업을 병렬로 실행했다. 작업 수를 줄일 때는 `--jobs 2`를 사용한다.

```bash
sudo apt-get install git ca-certificates python3 build-essential bc bison flex libssl-dev libelf-dev libncurses-dev dwarves device-tree-compiler cpio kmod gcc-aarch64-linux-gnu gcc-arm-linux-gnueabi
python3 -I tools/e850-install.py kernel --jobs 3
```

- 배포 도구는 `~/e850-build/linux`에 고정한 커널 커밋을 받고 `git apply --unidiff-zero --index`로 패치를 한 번 적용한다. 기준 커밋의 트리와 적용 후 트리 `3d08d1c11223d7ef0029bdbf12084349721ec163`를 모두 확인한다. 두 번째 적용과 기존 작업 폴더 덮어쓰기는 거부한다. 기존 결과를 유지하려면 `--work ~/e850-build-new`처럼 다른 경로를 지정한다.
- Gitiles의 동적 압축 결과는 같은 커밋에서도 달랐다. 기존 SHA-256은 `3f4331623f890d0ba6b35d442be099ebc01c26d1c95b453263045e8d4e9a83f3`, 새 결과는 `9c26c3a09b2f35babb7c0e4052745918a97d04524d509533e68563df902f9d50`이다. 압축 해제 전에 6,686개 경로·종류·권한·길이·파일 SHA-256 또는 링크 목적지를 취합하고 [검증 코드](../../../tools/e850-install.py)의 고정값 `4daa29de816a6da0dc25b4404a82599103e7aa7b8b33ab96adddc79f8fff09cc`와 일치해야 한다.
- `kernel.config`를 복사하고 `olddefconfig` 결과, `Image`, 모듈 순서와 [심벌 전체 목록](Module.symvers.gz)을 대조한다. 정상 release는 `5.10.157-debian-r3-g3b6b9ca51034-dirty`다. 로컬에서 생성하는 모듈 서명용 개인 키는 공개하거나 다른 장비에서 재사용하지 않는다. 호스트 이름과 서명 키 등이 바뀌면 바이너리 SHA-256이 달라질 수 있다.
- `KERNEL_BUILD_LOG`에 출력된 파일에서 실제 실패 명령을 확인한다. `BASE_TREE_OK`와 `CLANG_CONTENT_OK`는 입력 확인이다. `KERNEL_BASE`와 `KERNEL_BASE_ONLY`는 기본 모듈까지 대조한 뒤의 목표 출력이다. 이 단계의 커널을 보드에 덮어쓰지 않는다.

## 실측 구성과의 차이

기본 142개와 외부 2개 모듈 전체가 부팅 중에 적재되는 것은 아니다. [실측 목록](../modules.tsv)의 77개 중 기존 기본 빌드의 25개는 그대로, 43개는 `llvm-strip --strip-debug`를 적용한 결과와 바이트가 같았다. `exynos_itmon`, `ems`, `exynos_thermal`, `exynos_acme`, `fimc_is`, `is_cis_ov5647`, `scsc_mx`, `scsc_wlan`은 후속 교체본이고 `e850_tmu_init_read`는 추가 모듈이다. 이 9개와 최종 DTB, initramfs를 연동해야 기존 보드와 같은 서비스 경로를 사용할 수 있다. 모듈 이름만 같다고 기본 파일로 대체하지 않는다.
