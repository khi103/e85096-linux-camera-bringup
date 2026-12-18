# E850-96 스크립트 작성 및 회귀 방지 표준 (필수)

기준: 2026-12-10 KST. 사용자 요청으로 기존 실험에서 발생한 자동화 오류를 다음 작성 작업의 필수 입력으로 지정한다. 이 문서는 AGENTS.md와 함께 적용하는 작업 규칙이며, 신규 실험 또는 수정 스크립트를 작성하기 **전**에 읽고 검증해야 한다. 실험 기록만 추가하고 다음 코드에서 누락하는 방식은 금지한다. 이전 성공 결과와 복구 경로를 유지하며, 현재 상태 및 다음 실행은 HANDOFF_KO.md를 우선한다.

## 1. 작성 전 필수 절차

1. 실제 main HEAD, AGENTS.md, HANDOFF_KO.md, 이 문서, 관련 EXPERIMENT_LOG 항목을 읽는다. 현재 보드 상태, 마지막 실제 PASS, 현재 후보와 기존 복구 이미지의 정확한 식별정보를 확인한다. 이전 대화 기억이나 오래된 스크립트의 이름만으로 판단하지 않는다.
2. 해당 기능에 이미 성공한 명령, parser, build/transfer/boot helper 및 수정 패치를 찾고 정확한 소스와 SHA256을 확인한다. 원본을 바탕으로 변경 범위를 제한한다. 이전 수정이 최신 실행 경로에 **실제로 연결되는지** 확인한다.
3. 새 진입점부터 host(), helper 로더, wrapper, closure, 동적 import/exec, target payload, PowerShell, sudo/UART child의 재진입까지 호출 관계를 추적한다. 어느 전역, 함수, 상수, 경로, 모듈 객체가 실제로 사용되는지 확인한다. 단순히 새 함수를 정의하거나 import했다고 수정 적용으로 간주하지 않는다. 환경에 따른 모든 분기와 실행 순서를 검토한다.
4. 실제 관측된 실패를 아래 회귀 목록에 대조한다. 수정 영역 및 영향을 받는 후속 분기의 정상/오류 입력을 테스트한다. 접근할 수 없는 실제 소스, 장비, 환경은 명시한다. 누락된 원본을 임의로 재구성하거나 실행하지 않은 시험을 PASS로 기록하지 않는다.
5. 검증 완료 후에만 사용자에게 다음 실행을 전달한다. 예측 가능한 동일 원인 STOP을 사용자 반복 실행으로 확인하는 방식을 금지한다. 실제 위험을 검증할 수 없는 단계는 HOLD하고 필요한 최소 조건을 설명한다.

### 로그 판정과 진행 범위

1. priority와 `WARNING`, `ERROR`는 분석 단서로 사용한다. 실제 로그를 생성한 모듈·펌웨어와 소스, 현재 실행 단계·보드 상태, 검증 중인 기능 및 공통 안전 의존성에 미치는 영향까지 대조한다.
2. 확인된 하드웨어·기능 결함은 기능 실패로 기록한다. 안전 위험은 해당 동작을 중지한다. 증거가 부족하면 영향받는 후속 동작만 보류하고 판단에 필요한 원문과 실측을 확보한다. 검증 프로그램 오탐은 기존 판정 로직에서 수정한다. 근거가 확인된 정상 벤더 진단은 원문을 보존하고 해당 단계에서 계속 진행한다.
3. 확인된 정상 진단의 판정 규칙은 기존 공통 parser와 실행 진입점에 둔다. 필요한 범위에서 producer, 메시지 전체, 검증된 버전·산출물, 발생 단계로 조건을 제한한다. 실제 STOP 및 성공 이력, 근접한 실제 결함 패턴, 다른 환경과 누락·불연속을 재생한다. 로그 숨김, 경고 출력 비활성화, 벤더·severity 범위 일괄 허용을 사용하지 않는다.
4. 온도·저장장치·커널·복구 등 공통 안전 의존성을 계속 검사한다. 영향 없는 독립 작업은 계속하고, 기존 실제 PASS는 보존하며 마지막 완료 지점부터 재개한다. 실험마다 새 검증기 대신 현재 진입점의 읽기·수정·결과 수집을 재사용한다.
5. 설치된 서비스는 초기화, 기능 준비 확인, 실제 안전 보호를 담당한다. 실험 제어기·ACM·이전 결과 ZIP·보고서 자료의 비교는 호스트 검증 도구에 둔다. 둘 다 필요한 로그 분류나 의존 검사만 공유한다. 근거 부족을 기록할 때는 생산 서비스의 기능 상태와 실험 합격 판정을 따로 확인한다. 현재 기능 구현을 지연시키는 전면 변경 없이 실제 실패 경로부터 적용한다.
6. 독립적으로 안전한 조회·전송과 기존 자동화의 검증된 정상 분기는 한 번의 실행으로 묶는다. 실행 결과가 새 판단이나 승인 경계를 제시할 때만 다음 제어를 모델이나 운영자에게 넘긴다. 상태별 독립 증거는 모아 출력하고, 이미 검증한 분기의 재호출이나 추가 검증기 생성을 피한다.

## 2. 실행 환경 및 호출 경계

| 환경 | 필수 작성 규칙 |
| --- | --- |
| WSL Ubuntu | 일반 사용자 host 작업을 기본으로 한다. /mnt/c/Users/Public, 실제 WSL home, 도구 버전 및 source/build 경로를 구분한다. sudo는 필요한 UART 권한 등 해당 작업에 한정한다. 원본 build/output 보존. |
| Windows PowerShell / ACM | Windows 경로와 WSL 경로를 정확히 변환하고 인용한다. 실제 COM/FTDI 식별 및 독점 사용, 타임아웃, echo/marker/RC, stdout/stderr와 실패 출력 보존, payload/EncodedCommand 길이 제한 및 전송 hash를 확인한다. |
| U-Boot UART | 실제 prompt/version, MMC area/partition, 저장 환경, RAM/LMB, load size/CRC, volatile bootargs/DT를 확인한다. NUL 패딩 제거는 표시/파싱에 한정하고 raw UART 보존. 잘린 echo/응답을 성공 처리하지 않는다. 장문 FDT 출력 대신 검증된 짧은 exact comparison을 사용한다. |
| BusyBox RAM initramfs | PID1=busybox, RAM-only mounts, MMC 미적재/격리 등의 해당 시험 전제 확인 후 실제 포함된 applet(/bin/busybox od 등)만 사용한다. Debian 명령이 있다고 가정하지 않는다. |
| Debian systemd | PID1=systemd, 정확한 release/root/cmdline/readiness 확인. GNU od 등 Debian에서 실제 검증된 native 도구 사용. /bin/busybox 경로를 전제하지 않는다. /run tmpfs와 eMMC 경로를 구분한다. |
| UART child / 재시작 | 부모의 monkey patch, 전역 변수, 경로 변경이 child에 자동 상속된다고 가정하지 않는다. 동일한 helper 구성과 수정된 검증 함수가 재진입 시점부터 모든 실행 경로에서 사용되는지 시험한다. |

### CPU 매핑 및 상태 확인 (필수 재발 방지)

- 현재 r3 CPU8의 검증된 PSCI target ID 배열은 hex 0,1,2,3,100,101,102,103이다. physical MPIDR 배열 0,100,200,300,10000,10100,10200,10300과 혼동하지 않는다. 두 DTB(OV5647/DVS), working FDT, live DT, 실제 CPU startup evidence를 목적에 맞게 구분한다. 기존 PASS 값을 임의 변경하지 않는다.
- Debian trial 검증은 실제 STEP52 Debian 성공 경로의 `verify_state`, `MAP_QUERY`, `verify_map`을 사용한다. `e850-step52-debian-resume.py.gz.b64`의 정확한 원본 SHA256: 80c1a21047f69327026f7eeab8bab510742ea76b7c84a2ecf956005573b39a5d. PID1, release, CPU0-7, p24 ext4 rw, exact bootargs, EMS readiness Y/Y/Y/N, NO_CPUHP 및 8개 PSCI ID 확인을 유지한다.
- RAM trial/saved Debian에는 해당 환경의 기존 검증된 상태 함수 사용. 구형 `e850-step52-cpu-map-resume.py`가 `trial-*`에서 RAM 전용 map을 호출하는 wrapper를 가졌음을 기억한다. Debian 함수 호출은 잘못된 wrapper가 실행되기 **전**에 연결해야 한다. 최신 수정은 `e850-validate-platform-resume.patch` (22a8f37cf4fcdb9084390e75b6a5d0219dfdda31)의 `bind_environment_state`이다. 2026-12-10 10:19–10:28 실제 수정본에서 부모/UART child native Debian state/map PASS, RAM 및 Debian CPU8 boot PASS로 확인됐다. 이후 카메라 로그 연속성 R10에서 별도 STOP.
- 새 스크립트에서 실제 정상 상태, 잘못된 PID/release/CPU/root/cmdline/readiness 및 missing/duplicate/wrong CPU reg 케이스, 부모/child 모두의 명령 선택과 함수 호출을 테스트한다. 올바른 상태에서 Debian은 native od, RAM은 기존 RAM 전용 명령을 실행해야 하며, 잘못된 환경에서는 적재/설치/재부팅 이전에 STOP해야 한다.

## 3. 알려진 오류의 회귀 목록 (다음 통합 시 필수 참고)

| ID / 기존 기록 | 실제 문제 | 앞으로의 검사 및 합격 조건 |
| --- | --- | --- |
| R01 STEP52 20:24 | 설치 receiver는 manifest에 나열된 파일만 저장하는데 verifier는 manifest.json 자체를 필수로 가정 | tar/receiver/verifier의 파일명, 개수, 형식, hash 계약을 하나로 맞춘다. manifest.json 부재/존재 정상 fixture와 잘못된 hash/파일/심볼릭 링크를 검사. 실제 파일 검증을 생략하거나 재설치하지 않는다. |
| R02 STEP52 20:44 | case-insensitive BUG: 검사가 정상 printk debug:에 매칭 | 실제 kernel record만 판정하고 정확한 토큰 경계를 적용. 정상 debug: 및 이미 확인된 정확한 DPM el1_serror 등록 줄은 허용하되 실제 BUG/panic/SError/lockup/fault는 거부. 명령 echo/host 문구를 kernel 오류로 판정하지 않는다. |
| R03 STEP52 21:09 | 검증된 PSCI remap이 통합 DT에서 누락되어 2-core startup | 위 CPU 매핑 규칙과 기존 실제 CPU8 증거를 모든 부팅 profile/child에서 검사. CPU8 정책을 host build만으로 PASS 처리하지 않는다. |
| R04 STEP52 21:57/22:22 | 긴 FDT 응답 NUL/잘림으로 STOP, 같은 U-Boot 세션의 기존 정상 load reservation을 빈 LMB 조건으로 거부 | raw/normalized 응답 분리 및 exact prompt/CRC/short property 비교. fresh load와 interrupted-session resume를 구분; 이전 실제 CRC/예약 구간/크기와 정확히 일치할 때만 재사용. 새로운 충돌/세션 변경은 거부. 강제 reset/reload 금지. |
| R05 STEP52 22:32, STEP57 10:08 | Debian에서 RAM 전용 /bin/busybox od 호출, 이미 고친 문제가 재발 | 환경별 명령 선택과 실제 wrapper/closure/worker call graph 검증. 위 CPU 매핑 회귀 조건 전부 적용. |
| R06 STEP54 23:17 | platform device에 resource sysfs 파일이 반드시 있다고 가정 | 실제 live OF/driver/resource 인터페이스를 근거로 검증. 해당 진단은 raw OF reg와 driver 확인, 커널 내부 translated platform_get_resource 및 lock/identity guard 조합을 사용. raw DT 값만으로 physical resource 확정 금지. 존재하지 않는 sysfs 속성, 잘못된 reg/driver를 거부. |
| R07 STEP55 23:52 | external Kbuild 복사에서 gpu_cooling target 및 thermal_netlink.h 누락 | 실제 .config, Kconfig/Makefile, source/include closure, generated headers, Module.symvers 및 original exports/imports 확인. 범위 제한 시 기존 GPU config/8 exports 유지, 수정한 thermal 5 exports/ABI 보존. 전체 빌드를 반복하거나 기능을 비활성화해 오류를 숨기지 않는다. |
| R08 STEP57 00:32 | 구형 STEP52 로그 라벨 혼입, ZIP에 최종 요약 한 줄만 저장 | helper origin을 명시하고 본 시험의 실제 명령/응답/RC/실패 위치와 최종 상태를 함께 기록. 콘솔 출력과 ZIP 저장 범위를 구분. 최종 PASS 문구만을 독립 기능 증거로 간주하지 않는다. |
| R09 STEP52/54 및 STEP57 날짜 제한 | 사용자가 폐지한 일정 제한 또는 과거 date gate가 재사용 코드에 남을 위험 | 신규 진입점, helper, child에 calendar restriction이 없는지 확인. 안전 승인은 유지하며 POWER/센서 교체 등 실제 물리 조작만 현장 확인 요청. |
| R10 STEP57 10:28 | fimc-is 적재 RC0 직후 kernel log overlap lost STOP; 로그 순환/누락 가능성, 정확한 원인 미확인 | 로그 연속성을 실제 순번 또는 검증된 cursor 및 timestamp/boot ID로 검사. 긴 driver probe에서 bounded continuous log collector를 준비하고, 실제 ring wrap/overrun/clear/누락/중복/재부팅과 정상 append fixture를 구별한다. 현재 실패는 full dmesg와 boot journal 및 journald loss 기록, 모듈 바인딩과 정확한 검사 소스를 보존하여 판단한다. 누락 구간이 복구되지 않으면 위험한 후속 probe HOLD; 임의 baseline reset, dmesg clear, fault 검사 우회, 기존 적재 재실행 금지. 전송은 serial line/encoded command 길이 및 각 chunk/전체 hash, timeout/RC 검증. 단순 evidence collection을 기능 PASS로 처리하지 않는다. |

| R11 STEP57 10:28 / evidence 10:42 | FIMC-IS 등록 직후 udev v4l_id QUERYCAP에서 실제 kernel warning 10회, ring overlap 검사로 가려짐 | 등록된 video_device.device_caps와 모든 해당 callback의 capabilities/device_caps 계약, 실제 vendor 경고 위치/ABI와 사용자 공간 자동 probe 경합을 함께 검사한다. 경고 검사나 udev를 무작정 비활성화하지 않는다. 기존 실패 로그를 보존하고 callback 정상/오류 fixture, 모든 영향을 받는 노드와 실제 clean-boot 검증, 장시간 probe 중 log sequence/overrun 검사를 적용. Sensor1 바인딩/노드 생성과 CIS chip/frame 성공은 별개. |

R11 actual source confirmation (2026-12-10 12:56): exact V4L2 core line1108 is `WARN_ON(cap->device_caps != vfd->device_caps);`. All 28 erroneous callbacks match the pinned existing reference querycap-device-caps.patch (blob 8a6eab1ecfa237694764d18ae9afcb2ee18ab0a1). Fix the callback, not the warning; preserve registered device mask and required capability superset. Local executed fixture archived as test-camera-querycap.py.gz.b64: 31 callback bodies checked, 112 object list matched, 7 negative cases rejected. Do not confuse STEP49 binary 510cf7... with installed original 4c173c...; validate original ABI/metadata before targeted camera rebuild. Actual ARM64 scoped build/ABI PASS on 2026-12-10 13:29 KST: 112 objects, 52 exports, 309 imports, compact 7626664 B; runtime still pending. Use previous reference/DVS successful patch instead of independently inventing a replacement; DVS candidate already contains the fix, runtime unverified.

R10/R11 continuation (2026-12-10): e850-test-camera.py uses read-only non-clearing /dev/kmsg sequence records with continuous bounded draining, rejects EPIPE/missing or duplicate sequence/actual prior warnings/new taint, verifies recorded count and full raw log after transfer. Actual local test-camera-runtime.py fixture uses real previous warning and TMU messages plus synthetic successful chip/sequence records; 20 negative cases rejected. Kernel/WSL/serial runtime NOT RUN. Fresh boot and one approved clean reboot needed because old provider is loaded. Use unchanged thermal boot kit, candidate in unique /run, no live unload, no persistent replacement, no automatic retry. Confirm udev settled and actual QUERYCAP results before finite frame capture, no global warning bypass.

| R12 camera trial 14:18 | 실제 DMA allocation 768000 B vs checker entire-file 614400 B, reference format 계약 누락; vendor [@][BUG] 3회와 종료 오류를 BUG: regex가 놓침 | packed QUERYBUF plane/2x allocation/u16 LE payload를 구별하고 원본 raw hash, 유효 10bit 픽셀/marker/tail/실제 영상 검증을 분리한다. 전체 파일 크기만 완화하여 성공 처리하지 않는다. [BUG] bracket tag, is_group_close invalid group, sensor stream off failure, leaderless VC flush, group stop failure 및 실제 driver error를 별도 lifecycle gate로 검사. 실제 seq0..6184 fixture 사용; 정상 debug/legitimate sensor-only path와 실결함 구분, warning/BUG 우회 금지. 기존 raw는 재촬영 없이 회수하고 clean start/stop과 반복 가능성은 별도 증거로 판정한다. |

R12 source evidence: pinned capture utility doubles allocation and stores full buffer; reference docs9.7/raw10-view.py first 614400 B u16 low10 at 640x480, not packed RAW10. Actual camera trial R10 contiguous 6185 records; R11 QUERYCAP no standard warning in recorded interval, actual 0x5647, three DQBUF and distinct full-buffer hashes; real lifecycle errors remain. Source-supported is_sensor_stop NULL ischain -EINVAL and csis_flush_vc_buf_done leader assumption from actual STEP48. Do not reuse old capture checker/monitor unchanged for new probe. Executed local test-camera-frame-recovery.py fixture and recovery source archived; actual retrieval NOT RUN.

| R13 camera lifecycle build 15:31 | 생성된 C 주석 시작 두 줄이 `*(...)` 형태로 손상되어 최초 C compile error 및 연쇄 선언 오류 발생. 기존 함수 본문 추출 mock이 주석을 제외해 오류 미검출 | 실제 생성된 전체 수정 파일을 해시로 대조하고, orphan comment delimiter 및 변경 영역의 실제 C lexical/preprocess 검사를 수행한다. 모의 C compile fixture는 주석/선언/매크로/연결 경계를 포함한 원문 블록을 사용한다. 실제 실패본이 컴파일에서 거부되고 수정본이 통과하는 양쪽 테스트를 실행한다. 전체 커널 build 미실행 상태를 구분한다. 이미 준비된 config/modules_prepare 및 실패 workspace를 검증해 incremental resume하고 원래 로그/patch/정상 모듈은 보존한다. |

R13 actual replay: 2026-12-10 15:31 session log SHA256 5eaf84b0ee9ce070ed6a76fa191ef4367fdc87080dd024888b1fbca080f30814, exact six generated hashes reproduced from archived sources and original script. Two malformed comment openers in sensor source repaired only; other five files byte-identical. GCC old full helper block (comments included) rejected, fixed block and ten mock ownership cases pass, six complete generated sources lexical check and GCC preprocessed-mode comment/definition checks (line splicing, no include expansion) pass; four negative input guards pass; actual main single incremental build call checked. No ARM64 kernel compilation in assistant environment. See EXPERIMENT_LOG for exact script and fixture.

R01~R16의 세부 증거 및 수정 이력은 EXPERIMENT_LOG.md의 해당 STEP 항목을 참조한다. 이 목록은 모든 오류의 전수 목록이 아니다. 새 오류가 확인되면 원인, 수정 위치, 재발 검사, 실제 검증 수준을 추가하고 기존 항목을 삭제하지 않는다. hardware/firmware 실제 결함과 assistant의 작성/통합/검사 오류를 분리한다.

### R04 recurrence: 2026-12-11 long bootargs command

Actual camera lifecycle trial UART stopped during a long setenv bootargs echo after all three boot file loads/CRCs succeeded. Seven raw NULs in the UART log, truncated command, no prompt, no FDT change or booti established. Do not assume transport root cause or accept a partial echo. Operator subsequently confirmed U-Boot version and exact nine LMB reservations. For this interrupted pre-FDT state recheck all three original RAM CRCs, exact complete nonoverlapping reservations and unchanged non-bootargs env/MMC. Unlike an already-resized FDT resume, raw DTB CRC must still match. Split the known intended bootargs into short volatile scratch values (individual piece <=57 chars), read each back exactly; reconstruct and compare the complete string via short U-Boot variable-expansion tests, then existing FDT setup, short exact FDT-args comparison and verified PSCI map. New comparison/setenv commands <=150 ASCII bytes; raw UART logging and exact full echo/prompt retained. Never repeat long literal setenv or long bootargs property dump, reload already reserved bytes, reset, saveenv, or bypass verification. Preserve previous prepared payload and exact postboot program. Parent and sudo UART worker must use new resume path rather than inherited reboot worker. Actual truncated echo, operator layout and 15 negative mock/parser/package cases locally tested; actual serial timing/U-Boot semantics/WSL/PowerShell and target resume still NOT RUN. Shutdown warning SMP failed to stop secondary CPUs 0-1 also recorded separately; not resolved by transport change.

### R14 camera probe publication / automatic userspace open (2026-12-11)

Actual same-session R04 resume passed RAM CRC, short bootargs/FDT, CPU8 native Debian, TMU and candidate transfer. The lifecycle trial now stopped during FIMC-IS provider insmod, kernel seq1632 vendor [BUG] is_group_close:1900(group->instance >= IS_STREAM_COUNT). Monitor correctly stopped; provider insmod completion RC and post-stop state unknown. Do not conflate this with transport or R13 compile failures. Actual archived sensor probe registers leader/VC video nodes before group/subdevice/DMA initialization and sets IS_SENSOR_PROBE only at end; group probe resets instance/id and state; actual automatic node open/close interleaves with node registration, and early ischain open/close also precedes core is_probe:end. Exact interleaving is not instrumented. Review both core and sensor readiness and the actual file-open call graph before releasing nodes; not just MCS close or stream-off. Proposed internal release/acquire core-ready flag and existing IS_SENSOR_PROBE publish/check with barriers, common is_resource_open gate before resource mutation, direct sensor-open guard, propagate failed group probe. No struct ABI change, no suppressing udev, no removal of BUG checks or broad fault allowlist. Early open may return -EAGAIN; post-ready explicit QUERYCAP and real capture/cleanup required. Actual source replay of prior six source hashes, new three file transforms, entire C lexical/GCC preprocessed-mode checks, compiled actual resource-open function mock reproducing old premature access and 9 new assertions, 5 negative hash/input cases PASS. Actual ARM64 and concurrent kernel operation NOT RUN. Preserve previous full module/source/patch before incremental same-workspace build, keep previous compact/ready unchanged; check ABI after build. No runtime retry or live unload. New runtime must independently prove core/sensor readiness, no [BUG] and clean repeated capture. Prior R12 stop/ownership repair remains untested.

### R15 actual multi-plane format contract (2026-12-11)

R14 trial actually passed provider/CIS insmod, core readiness seq1484, sensor1 readiness seq1522 and QUERYCAP; no vendor BUG or standard CPU warning in contiguous seq0..1623. Chip ID0x5647. Finite application then stopped BEFORE STREAMON/QBUF because assistant assumed VC0 nplanes=1. Actual both leader and VC0 REQBUFS/QUERYBUF return 4 buffers, 2 planes [384000,51200]. Exact STEP48 is-video.c SBGGR10 entry uses 1 + NUM_OF_META_PLANE. Distinguish frame/metadata plane count, advertised lengths, mapped allocation lengths and actual pixel data. Fix the capture program, not the kernel format or warning gates. Validate exactly both two-plane geometries, four buffers, distinct valid DMABUF fds, both 2x mappings (768000 and 102400 B), metadata bounds, keep plane0 only as RAW, original paired drain/stream-off/format/kmsg guards. Prior mock assumed a single-plane VC and failed to represent actual driver; future fixtures must reproduce the recorded negotiation and source-defined meta plane before testing capture loops. Actual prior failure and original real RAW replay; old guard fails, two corrected mock cycles pass, 36 negative cases incl geometry, metadata, fd, flags, close, hash/state, new PM/clock/queue errors and local actual chunk/unpack roundtrip. Same-boot resume only if actual previous log prefix, stage identity, all modules Live, no open/blocked camera tasks, driver binding and runtime-suspended sensor verified. No repeat querycap open, reboot, reload or kernel rebuild. Retain old actual PM suspend log -22/submodule NULL and already clk on (later close/suspend logged 0 and counters 0); reject recurrence in new records, not claim clock/power fully fixed. Actual WSL retained tar source and live sysfs/UART/ACM/driver/scene tests NOT RUN here. No assertion of functional capture yet.

### R16 actual DMA collision / incomplete group drain / monitoring coverage (2026-12-11)

R15 corrected two-plane geometry and all STREAMON operations actually PASS. First real recognizable RAW image recovered. Actual CSI log seq1684 csi_s_buffer already DMA enabled (F3), -22 tag failures and generic cancellation follow; later actual CIS stream off and sensor front stop0, but RAW force stop outstanding DMA ownership seq2027, 149 process-wait messages and group stop failure seq2178. Child still blocked PID974 at saved endpoint; current task state unknown, not safe to assume idle or repeat capture. Old monitor did not recognize early DMA/tag and outstanding-ownership errors, nor 'pros waiting' repetition. Keep actual DMA/queue errors and exact failed record sequence as regression inputs: identify invalid exp_gain_count, DMA already enabled, tag/callback errors, cancelled/error buffer and ownership mismatch, failed wait/abort, group process drain. A nonzero ioctl or VB2 error must log exact node/index/flags/bytesused before stopping, not discard diagnostic detail. Do not confuse successful CIS off or S_CTRL return with whole streamoff/queue close. New monitor must retain evidence and detect actual errors earlier, support bounded safe cleanup, never treat killed/stuck task as cleaned. Need review active low-level CSIS implementation and leader tag/ownership sequence, actual source stop/cancel lock/order, and real post-STOP task stack/state before next repair or reboot. No blanket BUG removal, no blind flag clearing, no force reset/live unload or auto-retry. Scene single-frame actual PASS does not prove repeated acquisition or shutdown. Read-only same-boot post-stop snapshot plus narrowly selected host source closure is necessary because last record stops during failed group drain and STEP48 lacks actual low-level CSIS implementation; no repeated completed experiments. Local actual failure archive/parser and 12 negative synthetic state/source checks passed; actual WSL/target snapshot NOT RUN; repair not yet implemented.

R16 follow-up actual 17:08: previous kmsg seq0..2178 and same-boot ring seq267..2407 overlap 1912 records byte-exact; combined seq0..2407 contiguous at snapshot (not continuous live monitoring thereafter). Child/FD scan empty, sensor suspended usage0, taint12800 after real __vb2_queue_cancel WARN seq2334 and active-buffer warning seq2376; do not treat task exit or back_stop():0 as clean drain. Actual selected CSI v1_2 closure 14 files verifies control DMA enable and separate active DMA bit. Failed csi_s_buffer previously transitioned a non-armed buffer to FS_PROCESS, generic cancellation could return unrelated VC process buffers and leave original leader owner. R16 candidate keeps raw-only single shot credit, sole line tag after leader FS_PROCESS, ordered leader->VC locks, per-shot ever-armed bit in existing bak_flag vs pending out_flag, both HW enable checks and queue-ownership check, busy returns -EAGAIN without publication/cancellation; raw success transitions once. FEND only for ever-armed leader; early error marking retains VC ownership until existing DMA completion/stop path, stop gate synchronized with line producer, group failure RC retained and VC subdev context kept through queue stop. No hardware register semantics or abort/IRQ teardown timing changes. Actual archive/source replay and isolated C mock only, kernel compile/concurrency/runtime NOT RUN. Next runtime must queue one VC/leader pair at a time, log exact DQ status and preserve complete kmsg including cleanup, evaluate pinned reference console-only throttling with restore (no kernel log suppression); actual low-level abort timeout semantics, PM/clock/DVFS/exposure remain unresolved and must be evaluated before any board trial. New monitor and target controller NOT delivered by host-only build. No same-boot recapture on tainted system; no unapproved reboot/live unload.

## 4. 작성 및 전달 전 필수 검증 게이트

아래는 적용 대상인 모든 새 코드/통합 변경에 대한 필수 체크리스트다. 적용되지 않는 항목은 N/A의 근거를, 실제 실행 환경 부재로 수행하지 못한 항목은 NOT RUN/BLOCKED의 근거를 남긴다. 무조건적인 일괄 PASS를 금지한다.

- [ ] 최신 HEAD 및 실제 checkpoint 일치, 마지막 실제 결과와 다음 미완료 gate 확인.
- [ ] 원본/기존 성공 artifact/수정본의 SHA256, 크기 및 source anchor 확인. 정확한 변경분과 영향을 받는 호출 경로 비교. 기존 수정 누락, 오래된 전역/경로/날짜/이름/marker 혼입 검사.
- [ ] 적용되는 R01~R16 및 신규 회귀 항목 검사. 실제 이전 로그로 parser 재현, 정상 입력이 통과하고 결함 입력은 기대 단계에서 STOP. 누락/손상/잘못된 state, 중복/잘림, nonzero RC, timeout, 실제 kernel fault, parent/worker 재진입을 검증.
- [ ] host Python compile, embedded Python compile, 해당 shell(BusyBox ash 또는 bash) syntax, PowerShell quoting/syntax/transport contract, U-Boot 명령/응답 계약을 실행 환경에 맞춰 검증. 도구가 없으면 그대로 NOT RUN 기록. 문법 검사만으로 로직을 검증했다고 하지 않는다.
- [ ] build 변경 시 실제 include/Kbuild/config/ABI closure, 동일 release/config/CRC, 정확한 산출물, 원본 보존 검증. 패키징 시 source tar, manifest, CPIO 전체 entry/metadata 및 roundtrip, intended changes, 실제 loader/receiver 계약 검증.
- [ ] 상태 변경(설치/부팅/드라이버 probe/센서 교체) 바로 앞에 현재 상태/연결/냉각/복구 및 필요한 승인 확인. 변경 대상과 이전 artifact를 구분하고 예상 외 상태에서 no overwrite/no retry/no forced reset. 이미 PASS인 준비/빌드/전송은 해당 의존성이 바뀌지 않는 한 반복하지 않는다.
- [ ] 로그에 phase, 환경, 명령, 실제 응답, RC, 확인된 값/해시, 안전 STOP 및 다음 재개 상태 포함. 출력을 숨기지 않고 marker는 검증 결과가 모두 성립한 뒤에만 출력. raw 로그의 공개 제한은 유지한다.
- [ ] 실제 PASS, HOST BUILD/ABI PASS, LOCAL/MOCK TEST PASS, STAGED, BLOCKED, NOT RUN을 분리. 테스트를 실행한 도구와 실제 입력, 실패 케이스, 결과 및 미검증 환경 기록. 이전 성공 fixture를 사용했다고 현재 하드웨어가 정상이라고 결론 내리지 않는다.
- [ ] 실행 전에 정확한 원본/패치/신규 코드 및 필요한 테스트 소스/fixture 또는 법적으로 공유 가능한 재현 방법을 저장소에 보관. 원격 재조회로 일치 확인. 원본 접근 불가/공유 제한은 기록하고 필요 시 최소 입력만 요청. 최신 EXPERIMENT_LOG와 HANDOFF에 검증 근거 및 재개 명령을 함께 갱신한 뒤 실제 HEAD 검증.

### 실험 재개, 실패 분류 및 기록 양식

실제 STOP 후 실패한 단계의 직전 상태와 마지막 완료된 부작용을 확인한다. 실패 지점 이전의 성공 작업을 다시 수행하지 않는다. 예를 들어 설치 PASS 후 verifier STOP은 설치 실패가 아니다. 원인 분석 결과와 안전 조건에 따라 새 수정본 또는 기존 재개 경로를 선정하며, 다른 기능의 정상화 범위를 조용히 축소하지 않는다. 위험한 자동 재시도 및 실패 조건 무력화는 금지한다.

각 신규 스크립트/수정의 EXPERIMENT_LOG 항목은 최소한 다음 정보를 담는다: base HEAD, 원본/신규 hash와 저장 경로, 변경 이유, 영향을 받는 실행 환경 및 call chain, 적용되는 회귀 ID, 실제 수행한 test와 관측 결과, NOT RUN/BLOCKED 및 사유, 유지된 안전 조건, 다음 정확한 명령, 결과 파일명, 중단/재개 기준. 검증 근거 없는 PASS 문구를 쓰지 않는다. 필요한 실제 사용자 입력은 한 번에 모아 요청하고 반복 로그 수집을 최소화한다.

최종 배포용 구축/검증 스크립트는 기능 중심의 이름을 사용하고 역사적 STEP resume 코드와 구분한다. 최종 GitHub와 보고서만으로 신규 실습자가 시스템을 재현할 수 있는 기준 및 배포 권리 제한을 그대로 적용한다.

### R17 — distinguish sudo authentication from UART presence
The inherited guard's `sudo -n test -c` must not be called before authentication in an ordinary-user parent. Check character-device type without sudo, authenticate using `sudo -v`, verify noninteractive authorization and privileged character check separately with RC/stderr, then retain exact FTDI sysfs and fuser guard. Reauthenticate after interactive approval immediately before the sudo child. Root child retains original checks. A missing `lsusb` binary does not mean missing UART; do not attach/reboot unnecessarily. Test normal, missing node, authentication failure, expired credentials, privileged test failure and inherited guard failure; log actual environment limitations. Never weaken FTDI identity or exclusive-use guards.

### R18 — unselected sensor QUERYCAP-only runtime PM balance
Actual integrated trial seq1572–1574: missing selected submodule causes runtime_suspend to skip ICLK off, existing function returns0 despite internal -22; next capture seq1587 already clk on. Do not mask this with warning allowlist, remove QUERYCAP or blindly clear clock bit. Scoped normal sensor1 without selected submodule, input/config/GPIO/stream/standalone state must balance existing ICLK through is_sensor_iclk_off after successful pre-suspend and CSI power-off. Propagate query-only errors, retain configured and secure/QoS cleanup, no extra register writes. Verify exact prior source function, actual logged fault, positive/negative PM/clock and state fixture, ABI and actual fresh runtime. Next monitor must include QUERYCAP PM phase, not just capture. Local mock is not kernel runtime or secure/QoS proof. No same-boot recapture after fault.

### R19 — missing I2C character driver and independent peripheral failure isolation
Actual DPU/DSI and framebuffer registration passed, but i2cget failed because /dev/i2c-1 was absent. CONFIG_I2C_CHARDEV=m and exact i2c-dev.ko already existed in the verified module graph. Do not confuse kernel adapter presence with userspace character access, or repeat DPU/reboot/build. Verify exact module hash/dependencies, adapter OF identity, char major/minor/class association and no kernel-owned bridge address; no forced access. Missing tool/module/node and non-ACK/ID mismatch are peripheral BLOCKED if monitor/state remain safe, not whole camera failure. Actual timeout, kernel fault or uncertain module state still STOP. Keep known passed activation and use same-boot exact archive/live sequence overlap and dependency/idle guard before provider load. Test actual previous failure/archive and benign and unsafe cases; actual board acceptance separate.

### R20 — RAW OV5647 sensor-owned exposure versus common framework AE
Actual seq1880 invalid exp_gain_count(0) stops capture even though sensor stream subsequently starts. Exact archived CIS has no common exposure/gain/frame-duration callbacks and configures its own sensor AEC/AGC in mode change; do not manufacture a count or treat warning as benign globally. Dispatch by existing exact RAW sensor-only topology, OV5647 identity, same CIS object, invalid count, valid mode/stream callbacks and absent exposure/gain/frame-duration callbacks. Preserve generic path for every other case, explicit positive marker, no clock/register changes. Validate exact archive/log and source identities, positive and all near-miss branches, actual ABI and new runtime separately. Camera DVFS table unselected and CSI overlap warnings remain separate unresolved evidence; no assumption of working repeated capture after aborted-cycle cleanup.

### R21 — canonical module root and distinguish file identity failures
Use the real canonical release module directory on Debian (standard /lib/modules or /usr/lib/modules) before comparing resolved file paths; merged-/usr root alias is allowed, internal symlink/path redirects are not. Check existence/type, resolved path, actual size, SHA256, vermagic and dependencies independently and retain exact expected bytes; log the specific mismatch and actual identity. Old combined GPU guard falsely rejects a valid merged-/usr fixture. Actual target alias remains unconfirmed until new run. No hash relaxation, unreviewed binary replacement or unnecessary reboot. Test both accepted canonical root and missing/changed/redirected files and wrong root.

### R21 Ethernet source-path regression (2026-12-12)
Actual maintenance source closure marked drivers/usb/net/smsc95xx.c missing; conventional Linux path is drivers/net/usb/smsc95xx.c. Do not interpret a wrong requested path as missing driver from vendor tree. New host-only build validates actual tracked path and header, exact Kconfig dependency/select and Kbuild rule, then isolated external build with pinned baseline config/release/symvers and import CRC; no original-tree or target changes. Actual ZIP/config replay plus synthetic source-contract positive/missing header/wrong rule negatives, config/CRC/archive negatives (10 total), Python compile PASS. Actual WSL source and module build NOT RUN. See latest EXPERIMENT_LOG. No blanket claim of source closure or runtime success.

### R22 — Kconfig selected PHY dependency omitted from Ethernet candidate (2026-12-12)
Actual 02:49 STOP after baseline identity PASS, before any build: Selected dependency not built in: SMSC_PHY. Previous source-contract checked select against built-in config only and synthetic fixture omitted actual observed select. Actual archived config confirms SMSC_PHY=n and USB_NET_SMSC95XX=n; built-in USB_USBNET/PHYLIB/MDIO_BUS/CRC16/CRC32/BITREVERSE. Review direct selects and dependency closure as candidate plan; do not merely remove guard. Build both PHY and MAC as modules in one isolated candidate, validate actual tracked Kconfig/Kbuild/source, exact two config changes, release, retained symbol CRC/owner and new exports/metadata, explicit PHY-first order; retain original artifacts. Replay actual log/config and old guard with observed select fixture, test missing/unknown dependencies and CRC/owner/metadata negatives. New local test 18 negatives including old guard, three import positives and entrypoint AST PASS; actual WSL Kconfig/source/build and board runtime NOT RUN. No signing-policy bypass or module install without separately validated load and host safety conditions. See EXPERIMENT_LOG.

### R23 — output path shadowed by module loop variable (2026-12-12)
Actual pair build PASS log ends RESULT smsc95xx instead of log path because tempfile variable name is reused as module loop name. This is output/reporting defect, not compiler/ABI failure. Preserve exact historical script and actual PASS. For new code keep session/result paths distinct from iteration names, verify output names/unique new paths and archive contents; record STOP and the result path, no overwrite. Actual success log replay explicitly accepts the exact historical marker only with exact hash and all build/CRC PASS records; new DVS preparation uses separate work/session variables. Tests on synthetic real Git trees, path/ZIP/identity rejection and no-overwrite; WSL main not yet run. Do not classify earlier PASS as failed or rebuild to correct print.

### DVS compatibility guard — source divergence and scoped common fixes (2026-12-12)
Actual 03:11 comparison PASS. 27 sources already equal, nine same base, three divergent; do not replace DVS-specific CSI/group/VC poll behavior with OV-only code. Use exact actual source hashes, real three-way merges and reviewed output hashes; preserve existing DVS RAW8/CIS and strict CRC/error-stop defaults. DVS RAW ownership and AE condition extension must remain exact ID/topology/callback-scoped; no fabricated AE count or enabling error bypass. Local actual source replay, 11 transforms, 10 full-source lexical checks after line splicing, actual C topology/AE positive/negative fixtures and config/export/import negatives PASS. This is not a kernel build or DVS runtime test. Fresh isolated candidate source; retain prior binary and all fallback; no sensor swap without physical isolation/recovery and reviewed DVS profile. See EXPERIMENT_LOG.

### DVS boot-profile separation (2026-12-12)
Actual 03:24 DVS host build PASS; no repeated build. Existing systemd unit is OV-specific and conditions maxcpus=8 and e850.core_test=1 also match a DVS CPU8 boot. Do not boot DVS using that unmodified profile. New host-only candidate adds systemd.mask=e850-platform.service to volatile bootargs only, not saved env; actual systemd LoadState=masked and ActiveState=inactive and exact DVS DT/RAW8/client identity checked before module activation; preserve existing target core/thermal/metadata/log guard and strict CSI parameters. Do not ship authorization or auto-enable DVS service; explicit approved physical/recovery and volatile boot controller still required. Actual old startup replay/19 rejection fixtures and generated AST/compile PASS; real retained tar WSL and board NOT RUN. See EXPERIMENT_LOG.

### R24 — poll mask versus return-code semantics, inactive ports and residual-warning discipline
Actual OV poll ret=65 is readiness, not failure; exact existing DVS predicate fix tests EPOLLERR and preserves actual return mask. Replay actual source identities, normal 65 and actual error-bit combinations. Do not globally filter log messages. Actual sensor0/2 id=-22 probe errors arise from unconfigured nodes with default available status; candidate DT change only those exact inactive nodes, preserve every other property, reserved map and CPU IDs; reject active/mismatched or possible externally referenced ports. No placeholder IDs or arbitrary disabling of required modules. Actual camera vendor table has 46 unsupported MIF rows; restore only with checked rates and correct RAW QoS ownership/selection/cleanup. GPU timeout OPP and SMP snapshot hook require exact source before change. Local 6 archives/2 synthetic DT variants/12 negative tests passed; real retained WSL binary DT and hardware NOT RUN. See latest EXPERIMENT_LOG. Do not repeat successful builds, or treat fewer warnings as functional acceptance.

### R25 — route ISP per-shot DVFS only to applicable topology (2026-12-12)
Actual RAW sensor-only group carries synthetic group->device but sensor->ischain is NULL; original per-shot is_dvfs_sel_dynamic enters ISP table selection and errors. Scope fix by group identity, non-standalone and exact existing RAW topology predicate, retain normal ISP path and user-QoS condition, is_dual_mode_update bookkeeping, original actual DVFS function and error handling; do not globally ignore missing table or fake selection flag. Current source fix does NOT add independent RAW bandwidth QoS, or prove CSI/thermal stability. Actual two variant sources/one exact OV poll delta replay, 64 extracted predicate combinations with stub existing RAW helper, 7 negative input guards, 3 lexical source checks and original export filter verified locally. Actual WSL/kernel/runtime NOT RUN. Build only changed providers; keep prior full and compact images, both DTBs and source workspaces. Do not silence SMP diagnostics or invent OPP or clocks. See EXPERIMENT_LOG.

### R26 — changed provider/DT identity must reach the actual startup consumer (2026-12-12)
Both residual providers actual ARM64/ABI PASS and inactive-port DTs generated; old autonomous and DVS startup plans still pin old bytes. Never overwrite saved default or use new DTB with old module plan. New side-by-side profiles verify exact prior/latest manifests and effective modinfo, preserve shared Image/initramfs, use separate new DT paths and distinct volatile selector; old OV unit masked for trial only, new OV unit candidate gated by selector/mask/authorization, DVS manual. Exact live DT camera/disabled-port/I2C identity, wrong-CIS absence, thermal and continuous kmsg guards precede module loads; no authorization shipped, no automatic enabling. Actual latest log/DT/previous startup/graph replay and 15 rejects plus synthetic package roundtrip/AST PASS; actual WSL binary package, installation/boot and capture NOT RUN. No raw bandwidth or warning-free runtime claim.

### R27 — recover firmware from a partial backup only when logical extents are actually contained (2026-12-12)
Reference full-super extraction assumes a complete backup, but student's existing backup is a 2641362944-byte prefix from interrupted EXP093. Do not repeat full backup or guess extent offsets, open block devices, mount original image, repair GPT or use reference RF binaries. Verify known primary GPT CRC and exact array SHA, actual super identity, LP redundant metadata checksums and single-device linear nonoverlapping vendor extents wholly within captured bytes; reject truncation and malformed metadata. Copy vendor only, verify copy hash, read-only e2fsprogs on copy, no symlink/unsafe payloads or overwrite, private firmware/HCF package only. Actual prior config/log and synthetic GPT/LP/copy/package tests with 16 rejected cases PASS; actual backup/e2fsprogs NOT RUN. CONFIG_SCSC_BT_BLUEZ disabled in actual config; distinguish host firmware recovery from runtime Wi-Fi/Bluetooth functionality and HCI compatibility. See EXPERIMENT_LOG.

### R28 — native Bluetooth HCI option scope and module ABI (2026-12-12)
Recovered WLBT firmware actual host PASS; not Wi-Fi or BT runtime. Actual baseline CONFIG_BT=y/SCSC_BT=m but BLUEZ disabled, built-in HCI exports exist. Before separate BT module compile verify actual tracked option references and HCI source; stop on other executable subtrees affected, no assumption that a Kconfig change only changes one module. Require exact one semantic config change, scoped build, preserved four existing BT API exports and valid CRC/owners, actual native HCI register/receive/unregister imports, original metadata and retained dependency closure; no signed-module policy bypass or radio activation. Exact prior log and real STEP48 ABI/config/graph replay, 20 rejected cases, synthetic real Git scope and tar fixtures PASS; actual WSL source/build/firmware tar NOT RUN. Keep RF/firmware ABI and user-space acceptance separate. See EXPERIMENT_LOG.

### R29 — tristate child option follows actual module parent (2026-12-12)
Actual 16:11 olddefconfig returned RC=0 and sole SCSC_BT_BLUEZ n->m; script expected y and stopped before compile. Do not misclassify as compiler failure, force y, rerun completed olddefconfig or discard exact retained work. Verify actual effective config and tristate upper bound. For modular native HCI, check actual scoped C presence conditions (CONFIG_* versus CONFIG_*_MODULE), Makefile inclusion, actual linked scsc_bluez.o and final HCI/ABI imports/exports; keep n/y behavior, explicit builtin/module tests, original baseline, real dependency and safety gates. New resume uses exact previous source hashes, staged Git diff, prior log and workspace; preserves config/log and any conditional source delta. Local actual log/config/ABI replay, synthetic host Kconfig fixture, 18 C/6 Make evaluations, 14 rejection cases and real synthetic Git guard PASS, actual WSL/source/build NOT RUN. See EXPERIMENT_LOG.

### R30 — missing legacy header is not evidence of unused power-management API (2026-12-12)
Actual 16:24 modules_prepare RC0, native BlueZ scoped module compile RC2 at scsc_bluez.c:24 missing linux/wakelock.h. Reuse prepared workspace; no olddefconfig/modules_prepare replay, empty header, fake wake-lock functions or unreviewed PM behavior change. Verify actual failure tail, previously edited source hashes, config and ABI identity. Remove exact header only if actual translation unit and local headers pass conservative lexical legacy-use checks; otherwise preserve source and capture bounded private source closure for lifecycle migration. Actual log/config/symbol replay, synthetic C compile, 17 rejected cases and one scoped build AST PASS; actual WSL source and build NOT RUN. Full lifecycle/firmware/runtime validation still required. See EXPERIMENT_LOG.

### R31 — actual version branches, composite init and kernel-vs-user buffer ownership (2026-12-12)
Actual 16:37 PM STOP supplied exact source closure. Guard had matched legacy branches inactive on 5.10; BlueZ include unused, other Samsung wake-lock implementation must remain. Actual composite duplicate init/exit, HCI_BREDR missing, usercopy called with kernel buffer and skb use-after-free require joint review, not a sequence of header-only rebuilds. Preserve existing user fops, separate explicitly internal kernel-buffer call chain, no set_fs/address-limit bypass; preserve wake-lock lifecycle, exact source/ABI and one scoped build. Actual five transforms, C copy and TX mock ownership tests and eight rejects PASS; full kernel compile and HCI lifecycle/MX recovery concurrency NOT RUN, candidate strictly NOT_FOR_INSTALL until reviewed. Do not mistake serialized registration worker for proof of transport teardown safety. See EXPERIMENT_LOG.


### R32 — BlueZ host build success is not recovery/lifetime safety (2026-12-12)
Actual transport compile/ABI PASS (16:51); preserve it. Inspect actual MX/HCI call graph before hardware load: vendor recovery may wait for release before notifying HCI removal and may tear down SHM while worker access is outstanding. Never infer safe synchronous cancel, workqueue drain, mutex ordering or SHM lifetime from symbol compatibility; no blind lock or notification reorder. Retain both normal and recovery teardown, blocked/read/write and remove/exit cases. New collector guards the exact five reviewed sources and retained package identity; local actual source hashes and synthetic Git ZIP/7 rejection cases/py_compile PASS, WSL/core review/runtime NOT RUN. Lexical anchors do not prove closure. No rebuilding, installing, loading or RF activation solely for this source capture.


### R33 — native HCI I/O admission versus MX locked callbacks (2026-12-12)
Actual 17:18 source closure PASS; not runtime failure. Freeze callbacks execute under MX and service-list mutexes, TX may enter mxman_force_panic. Do not synchronously drain or unregister under freeze callback; actual full reset releases MX mutex before remove/probe, vendor release may wait for probe. Native I/O gate must close before teardown and wait outside BT start lock; reject stale open after generation change and concurrent raw/native opens; preserve usercopy/PM, negative skb ownership, no unbounded native sync-helper wait. Actual source transformation and extracted C mock/6 rejects/5 lexical checks PASS, full kernel/WSL/runtime NOT RUN. Inherited MIF destruction without client notification, client-list synchronization, IRQ teardown, raw path, RF and all lock/workqueue interleavings remain open; no live unload or installation based on this candidate. Preserve old module and package, no repeated source collection or full build.


### R34 — framebuffer vendor read stub versus DMA-buffer mmap (2026-12-12)
Actual live 19:06 GPU property ioctl PASS, framebuffer pread length BLOCKED, network no unique default gateway. Actual decon_fb_read returns 0 unconditionally; decon_fb_ops uses decon_mmap, actual normal branch maps framebuffer DMA buffer offset zero. Do not treat stub as hardware failure or relax required read length. Read-only mmap after variable/fixed geometry, stride, allocation and char identity; no physical address access, pan or display writes. GPU property API success is not GPU computation; actual submit-disabled timeinfo requires reviewed core and exact WSL header/compiler-derived ioctl ABI, no magic constants or job submission. Actual prior kmsg replay/12 rejects and synthetic compiler/ioctl/mmap tests PASS; real ARM64 ABI and board tests NOT_RUN. Do not repeat passed property or gateway query unless dependency changes. Separate physical HDMI, GPU computation and network acceptance.


### R35 — raw kernel UAPI headers versus exported userspace header closure (2026-12-12)
Actual 19:26 framebuffer mmap PASS; GPU host compile failed because raw vendor include/uapi/linux/stddef.h pulled internal linux/compiler_types.h. Do not fabricate missing headers, import raw kernel include paths wholesale, repeat passed framebuffer check or interpret compile failure as GPU hardware failure. Preserve exact vendor source and Mali UAPI header identity; isolate tracked Mali headers, use cross compiler userspace Linux headers, clear ambient header overrides and verify dependency closure/ELF architecture and ABI constants/layout before target access. Actual log replay, synthetic precise compile failure and fixed native compile, 9 rejects, GPU-only composed target and mock ioctl PASS; actual cross-toolchain/full header closure/board NOT_RUN. Only approved submit-disabled counter API, not computation or hardware performance proof.


### R36 — extended bootargs exceed the prior single-comparison UART bound
Local actual profile replay against exact previously successful configure_args reproduced command length rejection before actual target I/O. New OV selectors increase scratch-piece count. Split into groups of at most four verified <=57-character pieces, exact readback each, compare each group to independently expanded pieces and compare recombined value to verified groups; keep <=150-byte command bound and short FDT comparison. Do not modify saved environment or CPU properties of already-corrected DTB. Local 63-command mock and 7 rejects plus actual old RAW/metadata/profile replay PASS; actual serial/U-Boot/target NOT_RUN. This adapter does not send booti and is not a full controller. No board execution authorized by local tests.

### R37 — host ZIP extraction tool availability (2026-12-12)
Actual operator terminal reports `Command 'unzip' not found` before extraction or transport-plan invocation. Do not install a package, use an overwriting extraction fallback or repeat passed steps. Reuse installed Python 3 standard library, check exact ZIP SHA256 and fixed member names, precheck both destination files, allow byte-identical regular files only, refuse symlink/conflicts and use exclusive creation. Execute host plan only after extraction succeeds. Actual supplied ZIP replay in a temporary local directory: fresh extraction and identical-file reuse PASS, existing different content, symlink and changed ZIP rejected; no WSL or board I/O here. See EXPERIMENT_LOG corrected command.

R37 delivery follow-up: user requires one downloadable Python entrypoint, not a ZIP and long extraction command. Bundle new helper exact bytes and verify SHA before compile/exec; use retained prior input identities unchanged. Replay actual prior fixture, compare old/new output bytes with synthetic payload, reject altered embedded source. No additional package installation or extraction; actual WSL/target separate.

### R38 — active framebuffer console and distinct readback snapshots (2026-12-14)
Actual bridge test: 115/115 writes and visible RGB followed by Debian tty1 login observed, worker RC0, immediate restore equality passed, but later independently sampled restored hash differs, host STOP. Exact pattern_io source performs separate live reads for comparison and reporting; a concurrent console update between reads reproduces actual symptom in local extracted-function fixture, while actual immediate mismatch is rejected. Actual writer/timing is not established. Future framebuffer verifier must hash the SAME immutable readback snapshot used for equality, record subsequent changes separately and avoid interpreting normal active-console updates as failed initial restoration. If immediate comparison fails, retain STOP; do not fake equal hash, freeze console or force mode/driver changes without reviewed ownership. Test stable, concurrent update, actual immediate mismatch and geometry/cleanup negatives; preserve old exact result. HPD C1=0x00/0x3c both bit7 clear despite visible output; do not invent a substitute bit or claim HPD PASS. Distinguish actual physical display evidence from HPD and complete host gate. No repeat successful bridge programming or RGB simply to repair bookkeeping. Actual board attribution and subsequent boot integration NOT RUN. See EXPERIMENT_LOG.

### R39 — independent role-transition observability and recovery (2026-12-14)
Actual detached USB network trial reached READY/ARM with exact 43697-byte worker; no visible tty1 cue, operator STOP, only host evidence returned. Sole interactive ACM removed and current target state unknown. Do not infer worker STOP, success, or restored Device mode from host STOP or static login screen. A tty1 write plus console visibility is not a verified independent control/recovery channel. Before retry, design and test independent status and recovery path for pre-role guard failure, cue loss/redraw, partial role transition, blocked driver probe and successful teardown; preserve actual kernel/worker evidence. Do not reconnect in unknown role, auto retry, force reset or suppress guards. Keep independent same-boot WLAN test separate from USB detachment failure. Actual target branch remains unknown, no fabricated root cause. See EXPERIMENT_LOG.

### R40 — pre-READY failure evidence must survive launch guard (2026-12-14)
Actual combined preview/WLAN archive: preview functional PASS, WLAN exact worker transfer + systemd-run RC0, 45s no NETWORK_READY, no arm, host STOP. launch() raises before collect(), leaving no WLAN unit status/worker log/journal in result ZIP. Do not infer root cause or rerun a worker on missing ready. Preserve same boot and inspect exact existing worker and unit status, ready/arm markers, bounded log/journal and relevant firmware/module state without target writes, RF action, signals or automatic arm. Future launch error handling must collect bounded evidence even before READY or on unknown/running status, then stop; no weakening of ready/arm, same-boot, log or recovery guards. Actual transfer fixture reconstructed/compiled, identity and no-arm verified; read-only evidence tool local mock failed/running and wrong boot/source/final boot PASS, actual WSL/board NOT_RUN. See EXPERIMENT_LOG.

### R41 — existing firmware paths are not proof of conflicting firmware (2026-12-14)
Actual WLAN worker pre-READY traceback line245 rejects already-existing /vendor/etc/wifi directory and correct /lib/etc/wifi symlink. Worker failed RC1, no ready/arm, no scsc modules/wlan0. Existing path alone does not prove identity or conflict. Verify exact staged archive/manifest, existing directory and all file types/bytes plus correct canonical link before ARM. Reuse exact matching files, permit exclusive creation only of missing verified files after explicit approval and same-plan revalidation; reject unexpected paths/links/conflicting hashes without deletion/overwrite; validate final closure. Preserve prior driver/monitor/safety gates and R40 failure evidence. Local actual prior worker reconstruction/patch compile, empty/partial/all-match/new paths and wrong hash/extra/symlink/wrong link/changed plan/wrong source fixtures passed; actual firmware and board execution NOT_RUN. See EXPERIMENT_LOG.

### R42 — capture scheduling must not serialize slow rendering with DMA replenishment (2026-12-14)
Actual color trial physically displayed four frames and cleanup passed, but single-pair LOOP copies/validates RAW, renders Python RGB, writes/readbacks full framebuffer and hashes before submitting next pair. Actual DMA-on F2/F31/F61/F91 with ~0.46–0.50s gaps, DMA off next frame, shot/frame-count warnings prevent requeue; no new CSI overlap. Do not call this continuous PASS, silence warnings or repeat identical implementation. Separate capture/ownership and display: reviewed multiple initially queued pairs where supported, pair ownership for each index and generation, refresh leader metadata before QBUF, copy completed RAW to independently owned bounded latest-frame buffer before returning DMA, keep slow conversion/readback off capture path, explicit stop/drain/cleanup on errors. Benchmark actual optimized transform (reference NumPy if available), test asynchronous/out-of-order returns, duplicate/stale/error flags, queue starvation/backpressure, metadata generation, timeout, monitor faults, teardown and immutable display ownership. Retain actual poll/DVFS/CSI guards and staged profile identity; no promotion on local mock alone. Do not use framebuffer-direct and Xorg concurrently. Causal attribution to render cost vs monitor/copy/driver remains a hypothesis; actual continuous runtime NOT RUN. See EXPERIMENT_LOG.

### R43 — first-frame CSI/DTP failure is not a render/requeue failure (2026-12-14)
Actual headless trial zero leader/VC returns, CSIS_ERR_LOST_FS_VC, DTP detected, userspace stream-off RC0 but retrieved kmsg ends before kernel cleanup, later MMC latency. Do not repeat capture or infer cleanup from RC alone. Preserve exact prior prefix and require live camera idle and new CSI/storage fault guard before independent software-only package work. Separate actual host package download PASS from target installation. Bulk ACM staging: exact prior manifest, offset/length/block and whole hash, raw tty restore even on bad block, no retry or role switch; verify package inventory before explicit offline install and reject changes to dpkg baseline, upgrades/removals, boot/network package changes. Local PTY/plan tests only, actual Windows and target NOT_RUN.

### R44 — ACM bulk-transfer timeout requires phase and old-stage evidence (2026-12-14)
Actual 27 receiver chunks/final source hash PASS then COM12 timeout RC1; no READY/ACK recorded. Original ReadUntil discards partial output when throwing and host lacks phase markers, so failing phase and target state unknown. Do not assume first block failed or prior receiver exited; preserve exact source/archive/partial. Confirm root prompt/same boot, exact prior worker identity, inspect active and stage inventory. Reuse fully staged verified archive; only inactive empty/no partial may enter one explicitly approved instrumented new /run receiver. Stop on nonempty partial, active/unknown or changed guards, no blind resend/restart. Capture phase markers and timeout tail plus receiver traceback, retain old thermal/CSI/storage/role/dpkg/manifest/install guards. Actual STOP source reconstruction + local compile/state/mock and PS anchor tests PASS; actual PS/target NOT_RUN.

### R45 — worker fatal pre-READY error must terminate host wait; previous camera fault is not USB timeout (2026-12-14)
Actual COM12 OPEN/PROMPT/BOOT_QUERY/RX_START PASS, target monitor rejects previous camera shutdown seq2654 queued buffer not empty, wrapper traceback and root prompt returned, host nevertheless waits for READY and times out. Receiver error must be detected as terminal failure rather than waiting for READY; capture exact error. Historical camera failure prevents same-boot repeated RX. Do not relax monitor or clear logs, assume clean DMA or attribute to USB transport. Preserve exact prior log and artifacts; separately approved orderly fresh boot with verified recovery and fresh native/idle/thermal/storage/log prefix guards, no new capture, before package-only work. Test pre-READY worker error, root prompt, disconnect, true timeout, success/READY, changed boot and new faults before next executable. No new controller or local tests claimed in this diagnostic checkpoint.

R45 continuation: exact historical endpoint reconstruction and reboot-only precheck (not a relaxed transfer gate), verified fresh startup/archive and log rebase before any install. Local rebase rejects same boot/wrong prefix and generated source compiles; explicit RX_WORKER_ERROR terminal anchor checked, actual PowerShell runtime not established. No clear/reset/retry. See EXPERIMENT_LOG.

R45 continuation 2: actual seq2661 is another historical camera teardown warning, not evidence of failed reboot or ACM transport. Only exact observed additional records and same teardown warning identity/time bound are accepted by reboot-only read-only precheck with media/DMA FD and existing process guards; fresh boot/transfer/install gates unchanged. Local actual ZIP/predicate/compile tests only; actual target NOT_RUN.

### R46 — local APT pathname acquisition
Actual 18:37 run e850-headless-install-20261214-183748-c00e55.zip 395770 B SHA256 af1f6236a7901f34d75cabc6c3e194224169fb9aefb83be5f1451de0cbd7497f, Library exact readback PASS. Reboot/new boot e02403b6-bde4-44c9-9d64-5fa7f5f58403, ACM transfer 133 packages/86466560 B verified PASS. APT simulation new-only PASS, install RC100 pathname not absolute poppler-data basename despite absolute input; --no-download reproducer local only. R46: local-only APT acquisition with empty sources/lists/cache, methods allowlist and URI/size closure, same boot/old unit terminal/dpkg baseline/package hashes, existing safety gates. No reboot/resend. New tools/functional-acceptance/e850-gui-install-resume.py 12106 B SHA256 dded6099dfa0b96771cab14288678902f7dc238b545c77404d598bcd57459f21; Library raw cmp and py_compile PASS. Actual target fix NOT_RUN. WSL python3 -I /mnt/c/Users/Public/e850-gui-install-resume.py --run; INSTALL-GUI; retain previous ZIP in Public and DC/ACM/FTDI/recovery, HDMI unplugged, Minicom closed. Output e850-gui-install-resume-*.zip compact summary/delta, raw retained locally. No retry/reset. Prior PASS preserved; GUI runtime/WLAN/OV continuous/DVFS/DVS pending. Operator reiterates latency concern: shortest relevant analysis and no unnecessary repeats.

### R47 — required GUI executable and core-font closure
Actual 21:08 result e850-gui-functional-20261214-210814-c0a422.zip 1217 B SHA256 0ce4a4fe026995100ee04aa50ab5c809f37124cf68cafca9ea3c6c634c416c57, CRC/Library raw cmp PASS. Same boot ACM PASS, exact 133 package versions/arch/status and dpkg audit PASS, 39/39/37 C, free685944832 B, status cffa68de9d775f0bae565dff265eb82da1fe82a05cfe06d92ef4073880481f68, unchanged kernel prefix/no delta. GUI pre-READY STOP 'GUI executable missing', no arm or actual GUI. R47: original package manifest plus verified prior baseline dpkg status omit tigervnc-tools and xfonts-base; Debian Bookworm tigervnc-tools supplies tigervncpasswd (recommended not required by server), default X11 core fonts also absent from the explicit package plan. Exact missing executable still not individually measured on target. Pin official HTTPS packages and SHA256 (Debian download pages https://packages.debian.org/bookworm/arm64/tigervnc-tools/download and https://packages.debian.org/bookworm/all/xfonts-base/download): 21156 B + 5895292 B; no 133-package reinstall. New tools/functional-acceptance/e850-gui-dependency-fix.py 18835 B SHA256 46e58c601b6ead20a07dc289547d4bf14689f9ccabaca379e47e74da13c96bb6, Library exact cmp PASS. Reuse actual RX and GUI source with independent reconstructed source hashes; direct compact patch commands, existing bulk ACM block/ACK/whole hash, exact two new packages offline local-only URI/size/plan with no upgrades/removals, dpkg audit/version checks and named executable paths, retained prior thermal/CSI/storage/recovery gates, temporary non-root authenticated loopback GUI trial only. Actual source reconstruction, local patch transfer execution (5 commands, max2339 chars), py_compile PASS; actual network download, Windows/WSL/board transfer, APT and GUI NOT_RUN. User approval FIX-GUI; ordinary WSL python3 -I /mnt/c/Users/Public/e850-gui-dependency-fix.py --run, retain DC/ACM/FTDI/recovery/cooling, HDMI unplugged, Minicom closed; no reboot or cable change. Output e850-gui-dependency-fix-*.zip, no retry/reset. 268.79s previous total, native20.66/patch staged260.8 cumulative; interval includes operator approval so not isolated transfer duration. All prior PASS preserved; GUI runtime/remote, OV CSI/DVFS/continuous, WLAN/BT/DVS pending.

### R48 — package filename may omit Debian epoch
Actual 21:23 run e850-gui-dependency-fix-20261214-212341-816bbe.zip 1686 B SHA256 1d13b616e4762cea941c773c4a705ced0719d3807bdb1214471a9175fac96ce7, CRC/Library original and new script byte cmp PASS. Same boot ACM PASS, official two .debs download/hash and ACM transfer PASS, staged source hashes verified. APT simulated exact two NEW packages/0 upgrades/removals but old assistant validator omitted xfonts-base control Version epoch 1: (actual 1:1.0.5+nmu1, not filename version). Pre-READY STOP, no ARM/apt-install evidence. 138.58s total; cumulative native51.73/download104.61/staged119.55/patch128.32. Exact plan424 B SHA256 77ddbd6a14be472dd7f09083af006903262a7804ead1235b79117f1acfaf5927, latest prefix154180 B SHA256 4e75c7a8fdb99b4b516f545ac15cd37a49e7ceead1f5f00344dcc282cf9c5a46, delta387 B informational throughput seq1974-1982 only. R48: compare full Debian control metadata incl epoch, do not infer version from filename; validate exact Inst/Conf/version/architecture and no removals/upgrades, use real plan regression fixture. New tools/functional-acceptance/e850-gui-epoch-resume.py 11548 B SHA256 feb721af77b2e8b4285884a722695613b55d3aacef65a4bbc3ab8005b146b501. Actual prior GUI base reconstructed; plan positive and five negatives, host/target patch equivalence with synthetic bundle hash (actual bundle marker obtained from target at execution), compile PASS. WSL and actual target NOT_RUN. Reuse current same-boot RX and exact failed source, verify old terminal/no arm, plan/worker/kernel hashes, retained package identity/dpkg status/thermal/CSI/storage/boot/env/URI guards. No resend or download, no reboot. Ordinary WSL python3 -I /mnt/c/Users/Public/e850-gui-epoch-resume.py --run, FIX-GUI approval, retain DC/ACM/FTDI/recovery/cooling and prior files, HDMI unplugged/Minicom closed. Output e850-gui-epoch-resume-*.zip. Both supplements and local GUI acceptance pending; existing 133 PASS, full remote/WLAN/OV CSI/ISP DVFS/poll/CPU physical DVFS/BT/DVS remain.

### R49 — distinguish active package operation from sampled D-state
Actual 21:32 run e850-gui-epoch-resume-20261214-213224-f3d627.zip 975 B SHA256 261db966637a350d89ad7052d1548cc3f3bc6a8841b0b3b025b09b3bb0a0129e, CRC/Library byte cmp PASS. ACM native PASS, patch staged PASS, pre-READY no_package_tasks STOP because sampled sugov:0 kernel thread was D-state. No ARM or apt-install; no new kmsg, exact 154180 B prefix unchanged. 38.19s total (native 16.29, patch 20.74). Not an APT process; persistence and wait reason unknown, not evidence of hardware DVFS failure or proof of harmlessness. R49: separate active package processes (immediate STOP) from sampled D-state (bounded 10s observation with original fault/thermal monitor on each poll; require zero D tasks before continuing, report PID/name/wchan and STOP if persistent). No D-state exemption, governor change, DVFS/thermal change or safety bypass. New tools/functional-acceptance/e850-gui-idle-resume.py 5947 B SHA256 6b21da29fced1672c9c293a08890ba2ee56653e2ca2b53310fc4118100291523, exact Library cmp and compile PASS. Actual previous GUI source reconstruction with synthetic bundle hash, host/target patch equivalence, 2458 B approximate compressed command, five fixtures clean/D->S/persistent D/active dpkg/guard fault PASS locally. Actual bundle and prior source hashes verified at runtime, prior failed unit/no-arm/no-install/log/prefix verified before patch. Actual WSL/board NOT_RUN. Keep DC/ACM/FTDI/cooling/physical recovery, Minicom closed, HDMI unplugged. Reuse existing two staged packages and same boot; no resend/reboot/reinstall. WSL python3 -I /mnt/c/Users/Public/e850-gui-idle-resume.py --run, FIX-GUI approval, result e850-gui-idle-resume-*.zip. Pending supplementary install and local GUI acceptance, remote/WLAN/OV continuous/ISP and CPU DVFS/BT/DVS. Prior 133-package PASS preserved.

### R50 — scoped external build may produce multiple module owners
A real WLAN directory build produced scsc_wlan and scsc_wifilogger then Export ABI differs. Inspect retained Module.symvers, group by owner, compare each rebuilt module independently against baseline; capture exact added/missing/changed symbols and import/metadata closure. Do not claim ABI equivalence from compiler success or assume checker defect without rows. No repeat build or installation while unverified. See latest EXPERIMENT_LOG.

### R51 — distinguish proc control creation and permission checks
Actual WLAN modules and wlan0 registration PASS, pre-firmware combined mx_panic check STOP; precise missing vs incorrect permission unknown. Check path/creation timing, owner, mode individually, never open/read/write panic control. Retain exact built source and module identity, stop on wrong/ambiguous permission, absence not PASS. Require actual post-init permissions before association. Preserve independent safe work and all global fault/thermal/role/idle gates. See latest EXPERIMENT_LOG.

### R52 — do not assume a host Wi-Fi adapter or operator-known AP channel
Actual pre-association STOP at manual channel input, operator reports remote Windows PC has no Wi-Fi adapter. A previous passive scan count is not a current per-AP frequency observation. Reuse same-boot original guards and private transfer; one authorized monitored board-side passive scan limited to verified enabled frequencies, exact SSID and compatible fresh beacon, no arbitrary choice or country override, reject ambiguous or missing result before connection. Never publish raw scan/SSID/credentials. Test actual previous interruption and exact base source, parser positive/negative fixtures and effective ARM-to-association call graph. See latest EXPERIMENT_LOG.

### R53 — Enterprise authentication contract and pre-READY evidence after secret staging
Do not assume all APs use WPA2-PSK. Operator reports Yonsei 802.1X TTLS; verify actual inner method and authenticated server trust before credentials. Distinguish pre-ARM worker failure from RF/auth failures; on STOP after secret staging require exact unit/worker/marker identity and terminal/cleanup evidence, no auto-retry. Never read or export secret payload, credential config, raw journal, or private key; only sanitized metadata/traceback location. Verify replacement entrypoint cannot execute the old association path and actual failed archive integrity. See latest EXPERIMENT_LOG.

### R54 — check complete serial lines against inherited helper limits
Actual NATIVE_PASS then Serial canonical-line length guard on monolithic EAP metadata query. A compressed-source size estimate or a separate 3500-byte check is not proof of actual helper acceptance. Split independent read-only queries, measure every fully encoded/quoted wire line including loader and args, use conservative <=1000 B bound for this controller, preserve existing q transport guard. Validate effective entrypoint, actual failure archive/source replay, actual emitted strings via shell token/decompression/compile and local positive/negative fixtures. Never weaken guard or resend oversized query. Distinguish local fixture from WSL/target. See latest EXPERIMENT_LOG.

Cold WLAN observer fixture (2026-12-15): piping an already assembled JSON array through `ConvertFrom-Json` inside `@(...)` produced a nested array in Windows PowerShell. Mock ACKs still passed while first and last record fields disappeared. Decode explicitly with `ConvertFrom-Json -InputObject`, verify each indexed reply, and require metadata fields and failure outcomes in addition to ACKs. This was reproduced and corrected before any target execution.

### R55 — IPv4 absence is not a missing link; authenticate only after readiness
Actual preflight PASS identifies IndexError line143 in SHA-verified prior worker: ip -j -4 addr show dev wlan0 can legitimately yield []; verify exact link identity separately and handle no address, reject wrong/multiple/malformed device rows; reuse at DHCP and pre-READY. Replay exact prior source and actual result. Campus multi-AP discovery selects one eligible fresh compatible BSS rather than assuming a single channel; never relax RF policy. Match actual Enterprise auth contract and require server CA/domain validation, no fallback to insecure TTLS. Request local hidden credentials only after actual ready/discovery, separate completed private receipt acknowledgment before read, bound wait, preserve no-echo transport and terminal/identity/cleanup evidence; never export secret or raw auth logs. Test actual emitted controller, parser and negative fixtures, final wire sizes, report actual environment limits. See latest EXPERIMENT_LOG.

### R56 — preserve sanitized exact guard and child-service ownership
Actual Enterprise AP discovery/private receipt PASS then RuntimeError with inner line18 and generic outer rethrow; dynamically exec'd helper frame cannot be identified from line alone. Record safe structured guard code and originating filename/callsite, command category/RC and observed unit lifecycle at launch boundary, including possible start before guarded cmd returns. Do not assume parent exit/credential file deletion proves child service stopped; check owned child state, current link and processes before any retry, preserve kernel/thermal safety. Use exact retained evidence, allowlisted reason/record/symbol metadata; do not expose raw auth logs or secrets. Verify complete serial lengths and effective read-only entrypoint; do not weaken guards or automatically repeat authentication. See latest EXPERIMENT_LOG.

### R57 — distinguish configuration spelling from runtime WPA2-EAP STATUS ABI
Debian 2.10 documents key_mgmt=WPA2/IEEE 802.1X/EAP for completed RSN Enterprise; old WPA2-EAP/WPA-EAP-only allowlist rejects canonical runtime string. Correct canonical parser with exact pinned BSS/freq/CCMP and EAP consistency, do not infer earlier auth success without actual status. Retain CA/domain trust and fresh approved scan. Record sanitized status/acceptance booleans/event markers and failure frames; independently verify old child terminal and existing supplicant ownership/no interfaces before trial, never kill an unknown process. Check launch intent and cleanup owned unit independently of launch return. Test actual prior replay, canonical success and invalid security/ownership/metadata fixtures, effective entrypoint/transport bounds. See EXPERIMENT_LOG.

### R58 — validate global daemon semantics and actual ownership before costly staging
Actual pre-ready STOP: Unexpected global supplicant arguments. Debian packaging documents DIR=/run/wpa_supplicant GROUP=netdev as a valid alternative to a bare path. Do not assert the actual argv variant before observation. Parse known global option semantics independent of argument ordering; verify root executable, systemd MainPID, D-Bus owner PID and empty Interfaces. Reject unknown/interface-specific/key-logging options, mismatched identities or ownership; never stop global daemon. Read-only preflight with sanitized classifications before large worker transfer; repeat at actual mutation boundary, verify preceding terminal/cleanup evidence. Test actual emitted query execution against mapped fixture, command size and negative cases; distinguish from target validation. See latest EXPERIMENT_LOG.

### R59 — resume from latest accepted kernel endpoint without losing diagnostics
Actual durable save CHECK STOP after successful native/staging; generic RuntimeError line18 alone insufficient (recurrence of R56). No credential input or profile creation. Preserve exact checkpoint and safe phase, allowlisted reason and originating frames; include initialization in the diagnostic boundary. Check current link and prior terminal/cleanup metadata before transfer. A newer fully accepted hash-bound kernel snapshot may replace an older startup baseline, but retain exact live overlap at its last sequence, sequence continuity, new fault and taint/thermal guards; reject missing accepted endpoint, never clear logs or assume past PASS establishes current state. Test actual failed archive and reconstructed source, full wire lengths, positive and negative overlap/gap/fault and sanitizer cases. Distinguish proposed fix from unproven historical cause. See EXPERIMENT_LOG.

### R60 — separate inactive profile storage from actual association and boot activation
Actual save-resume STOP at current WPA control status preflight after earlier genuine EAP/DHCP PASS; current association not established, no new worker or input/save. Do not require live connection or old runtime DHCP files to save an inert known-good configuration and verified module assets in a new isolated path. Retain exact prior evidence and native/thermal/strict kernel continuity/firmware/module/role/env/storage/no-overwrite gates; record observed current status, do not invent BSSID or claim reconnection. Retain CA/domain and tested RF constraints; require fresh eligible BSS review and separate boot activation acceptance. Test actual STOP replay, effective save path and secret isolation; distinguish storage success from actual boot/authentication. See EXPERIMENT_LOG.

### R61 — historical hardware acceptance vs inert profile storage
Actual offline storage STOP at Prior endpoint absent, despite previous successful EAP/DHCP and preflight. Do not require repeated attempts to recover a missing historical endpoint for a strictly inert new file-only storage operation. Preserve historical accepted evidence and explicitly report missing overlap; never classify it as full continuity or hardware safety acceptance. Separate storage monitor checks available overlap bytes, current retained sequence, faults, boot/taint and all relevant native/thermal/storage/identity/no-overwrite guards; reject new gaps or faults. No module load, RF/association, live network, service enable/start or reboot in this path. Strict hardware continuity/activation gate remains HOLD for separate recovery review. Test actual STOP replay, effective call graph and current monitor positive/negative fixtures. See EXPERIMENT_LOG.

### R62 — inspect and reuse existing startup architecture before provisioning
Actual inert save reached persistent paths then STOP Existing boot service. Existence alone does not establish service contents, activation or conflict with intended profile. Do not create endless alternative directories or blindly replace existing units. Operator objective is ordinary boot -> WLAN module/firmware -> wpa_supplicant using authorized saved profile -> DHCP. Collect only necessary existing unit/path/ownership/dependency metadata, avoid raw credentials, then integrate compatible existing startup paths under a reviewed safety gate. For read-only inventory, no unrelated full audit or historical endpoint replay; preserve strict actual hardware acceptance separately. See latest EXPERIMENT_LOG.

### R63 — provision standard paths directly without historical audit replay
Actual installed pair differs from tested replacement and standard profile/DHCP files absent. Use bounded new-only writes with actual current identities and private credential input; preserve existing service and original modules. Do not require historical full-system acceptance or old test archive chain for this storage-only step. Record separately that depmod and service activation remain untested; do not claim autonomous connection. See EXPERIMENT_LOG.

### R64 — preserve ACM phase and ownership; do not collapse transport failure into missing acknowledgement
Actual e850-wifi-provision-20261215-104031-1bfa65.zip contains STOP and no preflight field. The first invoke may fail at discovery/open/staging/marker/preflight; existing serial object may hold port but not proven. Preserve return code, phase, command index and allowlisted exception class/diagnostic without raw serial/credentials; distinguish no marker from open failure and target preflight STOP, require verified idle root shell and complete marker lines. Do not discard a known working recovery session, blindly resend, restage or request credentials before read-only reconciliation of exact failed /run path and persistent destinations. Test positive and negative port/open/marker/phase cases before a modified transport is issued; actual failure ZIP replay and read-only shell bash -n PASS, Windows/target NOT_RUN. See EXPERIMENT_LOG.

R64 update (2026-12-15 11:05 KST): actual COM12 identity and exclusive open succeeded in a new process, then bounded passive prompt timed out with no target query sent. Port ownership in the earlier failed run and current board shell remain separate observations. A non-open `$p` and Windows PnP presence do not establish an idle root shell or independent recovery. Require an explicit confirmed idle shell with empty input for an Enter probe when passive output is absent; observed unexpected output, port busy, and incomplete marker must STOP. The real Windows interpreter exercised nine mocked PnP/port cases including silent/login prompts, occupied port and a partial terminal marker; use the actual phase evidence and keep target-path checks pending. Windows class Ports FTDI count alone cannot establish physical cable state or USBIPD attachment. See EXPERIMENT_LOG.

### R65 — terminal redraw padding and pending input at a root prompt
Local GNU Bash PTY `vt102` redraw emitted NUL padding ahead of the prompt. Normalize NUL and terminal CSI in the matcher view only. A received `root@...#` prefix does not establish an empty line when pending input follows, including input ending with `#`. Require the anchored known prompt at the end of the settled response. A single redraw control may be used in this recovery path after prior Bash/transport review and an entirely silent window. Enter is still guarded independently. Replay the real prior transcript, test live local Bash idle/dirty draws and Windows runtime mocked serial with NUL, pending input, unexpected login, marker truncation, and boot change. No terminal commands before guarded prompt, no signal or reboot. See EXPERIMENT_LOG.

### R66 — exact file modes and sanitized save failures
Actual profile save attempts reached `PRIVATE_READY` then returned generic `SAVE_RESULT:InvalidDataException` with no target RC or permitted failure classification. Reconcile existing destinations and capture the effective shell umask before retrying after a failed stage changed that shell. The original exclusive writer with requested 0644 and inherited 0077 produced 0600 and rejected its own readback in an actual local replay. Scope mode handling to the child transaction, prove both module/network 0644 and credential file 0600 under inherited masks, preserve exclusive creation and readback. Report target RC and vetted guard categories, never raw serial buffer or account material. Unknown or partial persistent state requires reconciliation before another credential entry. See EXPERIMENT_LOG.

R66 actual outcome (2026-12-15 11:42 KST): target RC0 and `PROFILE_AND_MODULES_SAVED` from the guarded retry. Verified the actual result archive from Windows Public. This records the expected file modes and payload readback under the scoped mask. Independent checks are needed for module index selection, service activation, and Wi-Fi authentication on boot.

### R67 — parenthesize the full recovery log condition when emitting code
The first recovery controller fixture rejected the wrong shape of a guard: `not` was applied only to the first term of the substituted range condition. Parenthesize the entire generated boolean and test the exact shell-decoded target program for the present/missing endpoint, an empty ring, a sequence gap and a retained kernel fault. Keep the separate historical continuity HOLD across a recovery reboot. A temporary recovery request must occur exactly once after all prechecks and never from the postboot observer. See EXPERIMENT_LOG.

### R68 — verify effective FTDI access before a reboot sequence
USBIPD attachment and a character device with the correct VID/PID are insufficient to establish that the running WSL user can open it. Actual `PermissionError` before the COM12 phase, 0660 `dialout`, ordinary user outside the group, and `sudo -n` requiring authentication were confirmed. Test the actual effective OS access and exclusivity before issuing any reboot command. Use the existing explicit local sudo authentication when required, preserve WSL Interop for the Windows child, and never mark a terminal STOP without reboot acknowledgement as a reboot. Preserve the recovery path instead of bypassing it or changing persistent host privileges. See EXPERIMENT_LOG.

R68 actual follow-up: the documented Windows WSL administrative invocation for the same distribution proved FTDI read permission. Scope it to the approved operation and keep host account/group configuration unchanged. See the 12:20:43 entry in EXPERIMENT_LOG.

### R69 — recent recovery cursor expiry and target guard reporting
The actual sudo-launched recovery precheck completed the first four checks, then STOP before reboot on the kmsg command. The ensuing read-only range shows the old recent reference no longer retained. Distinguish stale recent endpoint, empty window, record/gap and fault in sanitized target output. Pin a new measured endpoint for a specifically approved recovery-only attempt and reject current fault or missing overlap; do not refresh the historic WLAN activation acceptance boundary. Test both valid and expired emitted checks and prove no reboot on guard failure. See EXPERIMENT_LOG.

### R70 — a partial UART boot line after a confirmed reboot requires observation only
Actual UART evidence contains `Restarting system`, U-Boot, LDFW and Linux banner, but an early collector stop on the command-line label cut the line at 331 of 417 bytes. Require a complete newline before accepting a line or await verified native ACM state. Preserve the one reboot already issued and do not retry it after an observer STOP. Verify the live exact bootargs and a changed boot ID with a strictly read-only path. Test with the real truncated archive and new/same boot and dropped-prefix cases. See EXPERIMENT_LOG.

R70 actual outcome: native COM12 observation confirmed the fresh saved profile, a distinct boot ID, and contiguous new kernel sequence 0–1835 on the one reboot already performed. Historical lost interval remains in the record. Existing WLAN activation remains unexecuted.

### R71 — effective exit status and kernel module dependency spelling
The actual WLAN activation review had six target RC0 results and a valid `WLAN_ACTIVATION_REVIEW_PASS` summary, but its inherited main returned 1 because it still compared `READINESS_COLLECTED`. Test the effective wrapper exit predicate in addition to PowerShell and the target result. Keep the original actual archive and don't repeat the successful read solely for the host RC. Actual `modinfo` dependency spellings include dashes while live kernel names use underscores. Normalize module names for comparison before applying the verified six-module order. Preserve the dependency gate and the candidate files' exact paths and hashes.

R49 recurrence (2026-12-15 WLAN boot apply): the full actual payload staged successfully, then a generic `competing or blocked process` stopped the initial install before any persistent change. Retain and verify the existing staged payload. Preserve the prior bounded 10 s protocol with active package/module-task STOP, require a clean process sample, continue monitoring kernel and thermal guards, and report sanitized blocked task and wait channel. Replay the exact transfer/STOP boundary and exercise the active package, persistent D, transient D, clear, and fault fixtures before continuing. See EXPERIMENT_LOG.

### R72 — WLAN firmware priority during APM initialization

Actual boot stopped at seq2000 with all six WLAN modules already Live. The vendor WLBT firmware mapped normal APM IPC setup and valid ACK messages to kernel priority 0. Keep the kernel fault predicate, detect the exact records using the firmware prefix and complete body only during verified link startup, and report the number classified as progress. Replay the actual STOP and two successful firmware-start logs, and test unexpected WLBT priority 0, actual faults, other priority levels, phase boundaries and sequence gaps. Preserve installed modules and inspect the current interface before any recovery.

### R73 — 서비스 계정의 실제 경로 접근권

관리자 계정으로 파일을 쓸 수 있어도 서비스 계정이 상위 디렉터리를 통과할 수 없으면 실행이 실패한다. 14:44 GUI 서비스의 journal은 Permission denied, 기존 libexec는 root:0700이었다. 임시 경로에서 최종 경로로 이동할 때 서비스 UID/GID로 설치 전 디렉터리 탐색과 설치 후 파일 읽기를 각각 검증한다. 기존 전용 폴더의 권한은 유지한다. 0700 거부 및 정상 경로, 실패 후 잔류 파일·링크·리스너와 systemctl 하위 명령 단계를 확인한다.

### R74 — CIS 단독 빌드의 상위 Makefile 경로 상속

M=을 CIS 하위 디렉터리로 지정하면 상위 카메라 Makefile의 subdir-ccflags-y를 잃을 수 있다. 실제 OV5647 단독 빌드가 is-hw-dvfs.h 누락으로 실패했다. 이전 성공 .cmd의 경로 순서와 현재 Config·SoC·벤더 선택을 대조하고 provider Module.symvers를 KBUILD_EXTRA_SYMBOLS로 연결한다. 과거 컴파일러의 미사용 검색 디렉터리까지 모두 존재하도록 요구하지 않는다. 원본 인자 13개 대조, 실제 컴파일·MODPOST·링크, import CRC 및 메타데이터 일치를 검사한다. [12월 15일 실행 기록](archive/20261215-ov-csi_KO.md)에 실패와 복구를 남겼다.

### R75 — 이미 보존한 부팅 구간 내의 EPIPE와 신규 기록 손실 구분

기존 부팅의 관측 기록을 재구성할 때만 동일 boot ID와 SHA-256이 고정된 원본의 0번부터 끝까지 순번과 오류를 검토한다. EPIPE 직전과 직후 레코드를 모두 원본과 바이트 대조하고 두 경계 사이 전체가 원본에 있을 때만 원본에서 보충한다. 구간 번호를 명시해 남긴다. 첫 경계 없음, 내용 차이, 원본 끝 미도달, 원본 밖의 누락, 신규 오류는 중단한다. 촬영 중 실시간 감시에는 이 규칙을 적용하지 않는다. 증거가 없으면 정상으로 추정하지 않는다.

### R76 — 완료된 동작과 증거 전송 실패 분리

COM12에서 E850_END가 수신되어도 중간 행이 유실될 수 있다. 각 구간의 위치·길이·해시와 전체 크기·해시·ZIP CRC·내용 계약을 모두 검사한다. 실제 손상 구간은 거부하고 정상 4096 B 구간은 통과시켰다. 부분 파일과 로그를 유지하고 원본 세션의 부팅 식별자, 서비스 결과, 보존된 경로와 원래 해시를 고정해 새 파일로만 읽는다. 부팅 변경, 원본 부재, 재손상은 중단한다. 촬영·설치·재부팅 등을 전송 복구를 위해 다시 실행하지 않는다.

### R77 — Windows 전용 뷰어의 보조 창 구분

연결 후 MainWindowHandle이 0×0인 보조 창을 가리켰다. 전용 실행 경로와 단일 PID를 확인하고 해당 PID에서 보이는 최소화되지 않은 창 중 기대 크기의 창이 정확히 하나일 때만 선택한다. 0×0은 제외하며 창이 모호하거나 시험 패턴이 없으면 입력 금지. 클릭 수신 표식과 바뀐 화면을 함께 검증한다. [실행 코드](archive/20261215-host-evidence_KO.md)에 정상 재부팅 사례를 보존했다.

### R78 — 온도 읽기 잠금과 실제 상태 이상 분리

기존 snapshot.ko가 LITTLE1에서 -16으로 중단했다. 당시 코드만으로 장치·TMU 잠금 경합과 drvdata 부재를 구별할 수 없다. [수정본](../tools/platform/e850_tmu_init_read.c)은 확인된 두 trylock 경합에만 유한 대기를 허용한다. 대기 중 잠금과 장치 참조를 보유하지 않으며 영역 검사를 다시 시작한다. 상태 불일치·데이터 부재·기한 초과 시 중단한다. 온도 한계와 core·trip 확인은 유지한다. 이전 삽입에서 일부 영역이 성공했더라도 이번 삽입 이후 세 영역과 COMPLETE를 새로 확인한다. 자동 재삽입·강제 해제 금지. [모의 8건 및 서비스 판정 6건](archive/20261215-tmu-debug_KO.md)과 실제 실패 로그를 기준으로 한다.

### R79 — 관측 결과 보존과 요약 분리

임의 조회에서는 preflight.parse의 steps만 사용했는데 마지막 출력이 다른 관측기의 observations를 참조했다. 저장된 JSON부터 검사하고 기본 필드만 출력한다. 이번 파일은 status·steps·details·boot_sha256을 가진다. 관측 결과를 다시 얻기 위해 실험을 반복하지 않는다. 대소문자 무시 BUG: 부분 검색은 실제 seq5의 printk: debug:에도 일치했다. 단순 집계의 해당 분기만 `(^|[[:space:]])BUG:`로 한정한다. 시작·공백 경계 양성 2건 및 실측 debug: 음성 1건을 검사했다. 벤더 [BUG]와 별도 안전 판정기는 유지한다. 셸 및 정규식의 달러 기호 다음 작은따옴표는 JavaScript 문자열 치환에서 후행 본문을 삽입할 수 있다. 치환 콜백 또는 문자열 결합 사용 후 Python 컴파일과 Bash -n을 모두 검사한다. 앞선 생성 실패는 전송 전에 검출했다.

### R80 — 커널 헤더와 설치 구성의 실제 바인딩

PAGE_ALIGNED는 해당 r3에서 linux/mm.h에 있다. 두 드라이버의 첫 빌드에서 암묵 선언 오류를 확인하고 직접 include한 후 다시 빌드했다. 기존 구성의 bootargs는 deployment/opt/e850-platform/startup-plan.json에서 읽고 실기기 파일 해시와 대조한다. 상위 manifest에 bootargs_trial이 있다는 가정은 KeyError를 일으켰다. 크기·해시가 변경된 snapshot.ko는 startup.py와 startup-plan.json을 함께 검토해야 한다. 확인 단계에서는 파일 교체나 모듈 삽입을 하지 않는다.

### R81 — 기동 의존성과 과거 커널 이벤트

서비스 파일 교체 전 이를 검사하는 다른 서비스의 내장 목록도 찾아 변경 전과 변경 후를 모두 검증한다. 독립 구동 서비스가 시험 도구를 호출해서는 안 된다. 커널 진단의 발생 단계와 실제 상태를 함께 검증하고 감시 시작 이후의 장애에 과거 판정을 적용하지 않는다. [실제 1255건 재생과 변형 검사](archive/20261215-tmu-restore_KO.md)에서 원본 및 경고 전 기록 2건, 변형 18건과 HDMI 목록 양성 1건·음성 3건을 확인했다.

### R82 — 뷰어와 원격 세션 생존 구분

0936ac9에서는 보드의 클릭 콜백이 성공했지만 PC에서 색 전환이 확인되지 않았다. 입력 수신과 화면 갱신을 별도 결과로 기록한다. 시간 초과 후에는 연결과 창 소유자를 다시 확인한다. 전용 창이 사라졌으면 재입력하지 않는다. 다시 연결한 경우에도 최초 패턴을 확인한 뒤에만 해당 창에 입력하고 후속 색과 스크린샷을 확인한다.

실제 뷰어 1개에 터널 0개인 상태를 관측했다. 프로세스 유무를 연결 판정에 쓰지 않는다. 사용자가 창을 닫으면 종료한다. 실행기가 만든 창이 남고 터널이 종료된 경우에만 경로와 제목 및 소켓을 재확인하고 정상 닫기를 요청한다. 확인할 수 없으면 중단한다. 인증 실패를 반복하지 않는다. [모의 7건과 적용 이력](archive/20261215-tmu-restore_KO.md)을 참조한다.

### R83 — 초기 온도와 실패 산출물

실패 당시 영역과 m°C 원시 정수를 함께 기록한다. 모듈 적재 전 첫 검사부터 온도 한계, 모드, 에뮬레이션, 누락 판정을 적용한다. 비정상 판독을 버리고 다음 성공을 채택하지 않는다. 조기 중단은 kmsg 생성 이전일 수 있다. 정상 3개와 초기 실패 2개 항목을 구분하고 실제 unit과 로그를 확인한다. 모의 결함은 목표 횟수와 영역에만 주입한다. [R83 모의 및 실패 ZIP](archive/20261215-tmu-restore_KO.md) 참조.

### R84 — 부팅 중 동시 작업과 부분 설정

플랫폼 서비스 성공 후 HDMI와 WLAN 드라이버가 4.524 ms 차이로 시작했다. 첫 접근 전 준비 상태, 작업 중 실제 중단 기준, 완료 후 판독을 각각 검증한다. HDMI의 25번째 전송까지 성공했어도 22/115 쓰기 뒤 55°C에 걸리면 실패로 남긴다. 현재 상태에서 자동 재시작이나 남은 쓰기만 이어서 실행하지 않는다. 의존성 검사에는 실제 대상의 필수 unit을 포함한다. WSL에 없는 필수 unit은 배포본으로 구성하고 모의 항목을 별도로 표시한다. [보존·재생과 회귀 시험](archive/20261215-hdmi-temperature_KO.md) 참조.

### R85 — 첫 전송 전 대기와 마지막 온도 표본

804915f에서 첫 전송 이전의 5회 연속 표본이 기준을 충족한 뒤 최종 여유 검사에서 중단했다. 준비 판정에 쓰는 최종 표본도 시간과 영역별 원시값을 남긴다. 실제 보호선 미만의 유효한 여유 부족은 최초 30초 안에서 연속 횟수를 초기화한다. 55°C 이상, 센서 오류, 커널 이상과 기한 초과는 즉시 중단한다. 첫 접근 이후에는 대기 경로로 돌아가지 않는다. 45°C 일시 이탈과 지속 이탈, 마지막 55°C 및 시간 초과를 분리해 시험한다. PowerShell 네이티브 진단 명령의 stderr는 종료 코드를 함께 기록하고 독립적인 전용 SSH 확인은 계속한다. 인증 실패 시 접속을 반복하지 않는다.

### R86 — 시험 폴더와 부팅 식별자 일치

RAM 시험의 증거 수집기에서 이전 부팅 종류의 폴더 접두어를 남겨 실제 원본을 찾지 못했다. 결과 경로는 제어기의 PRIVATE 전체 이름을 그대로 사용하고 접미어만 조합하지 않는다. 전송 전에 restored-boot.json과 ZIP의 SHA-256, 부팅 일치 및 CRC를 확인한다. 누락 또는 다른 종류의 경로는 장치 접근 전에 거부한다. 경로 수정 후 원본 회수만 진행하며 부팅이나 기능 동작을 반복하지 않는다.

### R87 — 쓰기 경계에서 저장소와 온도 판정 분리

3af2358에서 두 조건을 한 메시지로 처리해 당시 원시값과 원인을 구별할 수 없었다. ext4 오류와 센서·커널 이상은 즉시 중단하고 각 원인을 남긴다. R85의 유효한 온도 여유 부족만 30초 안에서 대기하며 영역별 표본을 기록한다. 대기 중 파일 쓰기나 모듈 적재를 반복하지 않는다. 45→44°C, 지속 45°C, 55°C, 10°C, ext4 오류를 분리해 시험한다. 중단 뒤에는 실제 실패 행과 파일 상태, 부팅 및 해시를 대조한다. 전송한 코드를 재사용할 때도 수정 전후의 전체 바이트와 새 실행 경로를 검증한다.

### R88 — Markdown 본문 링크와 코드 구분

증거 문서의 Python 딕셔너리 속 함수 호출을 상대 링크로 오인했다. 코드 블록은 언어별 구문 검사로 분리하고 본문의 링크만 기준 파일의 상위 경로에서 해석한다. 실제 파일 참조, 없는 파일, 코드 내부의 대괄호와 소괄호가 이어진 표현을 함께 시험한다.

### R89 — 대상 구조체 비트 위치와 리터럴 마스크

ITMON ELF 대조에서 제어 비트를 8비트로 가정하고 마스크가 항상 GENMASK라고 가정해 정상 바이너리를 거부했다. 대상 헤더와 실제 ARM64 심벌 크기·배치를 확인한다. time_val의 시작은 비트 14이며 리터럴 0 세 건도 정확히 대조한다. 미인식 표현을 0으로 바꾸지 않는다. 원본 전체와 잘린 입력·주소 변경·추가 바이트를 검증한다. [실행 기록](archive/20261215-itmon-dvfs_KO.md) 참조.

### R90 — 증분 빌드의 진단 비교와 호스트 검사 한계

이전 빌드에서도 출력된 미사용 함수 경고 때문에 ABI 검사를 중단했다. 빌드 반환값과 함께 원본 파일·선언 행·열·진단 본문과 발생 횟수를 이전 실측 로그와 대조한다. 줄 번호가 바뀌어도 원문과 맥락을 확인한다. 진단 추가·유형 변경·다른 함수 또는 행·실제 오류를 같은 것으로 처리하지 않는다. [실제 빌드와 음성 검증](archive/20261215-dvfs-index_KO.md)을 참조한다. ptrace 환경에서 LeakSanitizer 초기화나 종료가 실패하면 해당 시험은 미완료다. 장치 접근이 없는 C 시험만 분리해 검사기를 유지하고 다시 검증한다.

### R91 — 내장 함수 원문과 시험 파일 길이

동적 컴파일된 함수는 inspect.getsource로 복원할 수 없을 수 있다. 해시가 맞는 입력과 실제 함수 바인딩·코드 상수를 별도로 대조한다. 시험용 파일을 바꾸면 기존 명령의 크기 검사를 없애지 않는다. 적재 파일별 바이트 수와 CRC, booti 크기, 호출 측 예상 명령까지 맞추고 각 불일치가 전송 전에 차단되는지 확인한다. 모의 대조와 WSL 전체 검토를 구분한다.

### R92 — 원격 세션 종료 순서와 체크포인트 위치

R82의 소유자 확인을 유지한다. 실제 연결 후 터널이 먼저 종료되고 뷰어도 닫힌 사례와 사용자가 먼저 닫은 사례를 종료 시간·상태·소켓으로 구분한다. [모의시험](archive/20261215-viewer-reconnect_KO.md)에 동시 종료와 인증 전 중단을 포함한다. 반복되는 Markdown 코드 펜스 한 줄만으로 로그 삽입 위치를 결정하지 않는다. 파일 끝에 추가한 뒤 마지막 제목과 본문을 다시 확인한다.

### R93 — UART 수신 중 미완성 레코드와 시험 재개

728e32c의 UART가 R02의 정상 DPM 등록 문구에서 닫는 괄호 직전에 나뉘었다. 공통 kernel_end 경로에서 타임스탬프와 정확한 미완성 접미사가 일치하는 경우에만 이전 줄까지 판정한다. 이후 원문과 최종 kernel_ok는 유지한다. 실제 끊긴 입력과 완성본, 선행 panic·SError·BUG·Oops를 함께 확인한다. [시험 기록](archive/20261215-itmon-live_KO.md)과 현재 장치의 kmsg를 대조한 뒤 이미 실행된 부팅은 반복하지 않는다. 재개 시 실제 부팅 ID와 이전 기록, 실패 unit·사유 및 저장소 기록 전체를 확인한다.

### R94 — 기동 중 MMC 인터럽트 지연과 실제 저장소 오류 구분

타이머에서 완료 또는 오류 인터럽트가 대기 중일 때 나오는 진단과 실제 I/O 오류를 구분한다. 초기 이력과 기동 중 이벤트의 검증 조건은 다르다. [증거와 회귀 시험](archive/20261215-itmon-return_KO.md)을 참조한다. 경고 이후의 성공적인 명령과 저장소 읽기, 커널 기록의 연속성, 온도·ext4 검사가 모두 필요하다. 같은 기동 구간의 재발, 다른 장치, 실제 오류, 판정 자료가 없는 경우는 허용하지 않는다.

### R95 — 수집 종료와 실제 기동 결과, 뷰어 연결 이력

종료 143만으로 재부팅을 반복하지 않는다. 마지막 성공 표시, 현재 boot, 전체 해시, 기존 접두부, 양 슬롯이 일치할 때만 같은 보관본의 누락분을 별도 파일로 복원하고 끝에서 다시 확인한다. R82의 화면 판정은 중계 지연을 고려해 창 제목과 해당 프로세스의 연결이 함께 보일 때까지 반복 확인한다. 연결 이력이 있고 기존 터널이 종료된 뒤 소켓과 리스너가 모두 없어야 전용 종료 대화상자 경로를 허용한다. 사용자 종료와 낯선 프로세스는 보호한다. [실측과 반례](archive/20261215-wlan-live_KO.md).

### R96 — 임시 프로필의 기능 결과와 원복 분리

기존 안전 검사가 통과했다면 정상 복귀를 기능 판정보다 먼저 끝낸다. ITMON 기능 판정은 시험에서 선택·결합·DATA·PERI가 모두 1이고 일반 복귀에서 모두 0인 기록 각 한 줄만 인정한다. 기존 시험과 복귀 경로 모두 같은 검사를 거친다. 부팅·환경 검증 표시는 무선 접속이나 온도 기능 합격과 구별한다. [회귀 시험](archive/20261215-itmon-fit_KO.md).

### R97 — 카메라 내부 번호와 실제 노드

Pablo의 그룹 번호로 /dev/video 경로를 조립한 뒤 ABSENT를 장치 결합 실패로 간주하지 않는다. 버전별 is-video.h와 is-video.c의 등록 오프셋, 실제 sysfs 이름·문자 장치와 접근 권한을 대조한다. [실보드의 잘못된 번호와 올바른 번호](archive/20261215-camera-access_KO.md)를 회귀 입력으로 삼는다. 접근 가능은 스트리밍 성공과 구분한다.

### R98 — 부팅 파일 세대와 UART 재생

[ITMON 복구 모의시험](archive/20261215-itmon-recovery_KO.md). 과거 RAM 편집 전, 현재 원본, 일회 시험, 재포장 후의 CRC와 크기를 섞지 않는다. 임시 키는 실제 생성 형식인 r과 16진 네 자리만 맞춘다. 기존 read_env_value와 exact_marker를 사용하고 실제 명령을 대조한다. 임의 명령 허용이나 부팅 인자 검증 생략을 금지한다. 내장 모듈의 소스 조회가 불가능하면 실제 함수 바인딩과 보존 입력에 대한 동작으로 확인한다.

### R99 — 신규 배치 경로도 R87 대기 적용

첫 검사만 냉각을 기다리면 해시 계산 후 45°C로 상승한 순간 다시 중단될 수 있다. 준비·복사 직전·완료 후 각 경계에서 R87 방식으로 온도, 감시 기록, 저장소를 함께 검사한다. [실제 기록과 모의시험](archive/20261215-pair-stage_KO.md). 작업 실패의 자동 재실행과 정상 범위 내 냉각 대기는 구분한다.

### R100 — TigerVNC 창 선택과 실연결 구분

MainWindowTitle이 비어 있어도 해당 프로세스의 다른 창에 화면이 있을 수 있다. [관찰과 회귀 시험](archive/20261215-itmon-pair-live_KO.md). 동일 PID, 창 제목과 클라이언트 크기, 전용 루프백 소켓을 함께 확인한다. 소켓만 연결된 상태를 입력 성공으로 보지 않는다. 모의 소켓은 실제 단절 뒤 사라져야 하며, 소켓이 남은 반례에서는 창을 닫지 않는다.

### R101 — 부팅 후 인계 온도와 동일 부팅 재개

R99의 공통 대기를 부팅 후 인계에도 적용한다. 30초 내 44°C 이하로 내려와야 한다. 감시와 저장소·온도 검사는 유지한다. [인계 검사](archive/20261215-itmon-pair-live_KO.md)는 원래 로그의 종료 사유, ZIP 해시·CRC·성공 상태, 신규 부팅 식별과 실제 부팅이 일치할 때만 수집한 ZIP을 재사용한다. 인계 검사가 중단되었다고 정상 부팅을 반복하지 않는다.

### R102 — 감시 파일은 한 실행 경로에서 한 번만 개방

Monitor는 kernel.kmsg를 xb로 생성한다. 온도 대기에 별도 객체를 만들면 다음 감시 생성 시 FileExistsError가 발생한다. 동일 객체의 drain과 close를 사용한다. [실제 생성 코드의 감시 구간 시험](archive/20261215-itmon-pair-live_KO.md)에서 정상·오류 모두 생성·종료가 각각 한 번인지 확인한다. 실패 폴더의 파일 삭제·덮어쓰기 금지.

### R103 — systemd 작업 대기 중단과 실행 상태 분리

유휴 검사는 대기 중인 작업을 비공개 원본에 기록한다. 최대 15초 동안 스스로 끝나기를 기다리고 활동 중인 응용 프로그램, 작업과 종료 억제 상태를 다시 점검한다. 작업을 취소하지 않는다. [모의 시험 및 실측](archive/20261215-itmon-activation_KO.md). 대기가 남거나 조회가 실패하면 교환이나 재부팅을 진행하지 않는다.

### R104 — 연결 종료와 창 상태 변화 시간 분리

[Windows 복구 시험](archive/20261215-default-remote_KO.md). 지연된 창 제목과 소켓 종료를 독립적으로 모의한다. 전용 뷰어와 터널의 기존 정상 연결을 먼저 확인하며 사용자가 닫았거나 상태가 불분명하면 재실행하지 않는다. 실제 종료 상태와 대화상자 도달 여부만 전용 ACL 폴더에 기록한다. 인증 정보·호스트명·창 제목·명령줄을 넣지 않는다. 모의 종료와 실제 전원 전환을 구분한다.

### R105 — 교환 후 부팅 파일 목록 일치

같은 경로가 STAGED와 BOOT_FILES에 있으면 원격 실행 전에 두 목록의 크기와 SHA256이 같아야 한다. 교환 전 프로필을 유지하고 현재 부팅 전용 사본에서만 initramfs를 바꾼다. 활성·백업이 반대인 경우, 다른 경로 충돌, 길이 변경은 거부한다. [실패와 모의 시험](archive/20261216-cpu-rail_KO.md).

### R106 — GUI 프로세스명과 FDT 속성 삭제 인자

표시 이름 Thunar와 실제 comm thunar가 다르다. 동일 사용자·전체 이름을 고정하고 대소문자만 정규화하고, 창과 서비스 상태도 대조한다. 실제 0건 보고와 양성 표본은 [파일 관리자 시험](archive/20261216-xfce_KO.md)을 참조한다. fdtput 1.7.0에서 여러 속성 삭제는 -d 파일 노드 속성… 형식이다. 노드를 반복하면 두 번째 노드를 속성으로 오해한다. 원본을 별도 임시 파일로 복사하고 처리 전후 모든 노드·속성을 대조한다.

### R107 — 완료 증거 재생과 실제 인계 재개 구별

과거 인계가 완료된 경우 itmon.txt와 after-boot1-env.bin이 이미 있다. 실제 미완료 재개에서 두 파일이 있으면 계속 거부한다. 읽기 전용 --review-opp에서만 완료된 자료 두 개의 해시와 보관 ZIP, 원본 로그, 당시 부팅 상태를 함께 검사해 코드를 생성한다. [과거 UART 재생과 복귀 대역 시험](archive/20261216-opp-dvfs_KO.md). 실제 시험 시 새 부팅 ID와 새 서비스 기록 및 현재 환경이 필요하다.

### R108 — Windows OpenSSH 연결 종료값과 로그 파싱

2026-12-16 실측한 sshExit=-1은 기존 양수 정규식에서 누락됐다. 부호 있는 정수로 읽는다. 연결이 성립했던 전용 뷰어가 연결 해제 대화상자로 남고 경로·소켓·리스너 검사까지 통과해야 닫을 수 있다. 종료값이 없거나 다른 창, 살아 있는 연결, 사용자가 닫은 창 등은 재실행하지 않는다. 실제 종료 순서와 모의 시험을 구분한다.

### R109 — 모듈 의존성 열거와 실제 적재 순서

재링크로 modinfo depends 열거 순서가 달라질 수 있다. 이름 정규화 후 중복을 보존하고 정렬해서 대조한다. 누락·추가 항목, 버전 CRC와 vermagic 차이, 실제 적재 순서 위반은 계속 검출한다. initramfs의 deps.txt 및 적재 코드와 함께 검사한다. [실제 비교](archive/20261216-dm-ready_KO.md). 조립 코드를 치환할 때 for 구문의 콜론 누락으로 구문 검사에서 한 번 거부됐다. 생성한 최종 본문을 compile한 뒤 파일 쓰기와 실행으로 넘어간다.

### R110 — Windows 뷰어의 SSH 조회 수명과 치환

전용 조회가 과거 연결의 Bound 소켓만 남긴 사례가 있다. 고정된 SSH 설정과 호스트 키 검증, BatchMode, 단일 연결 시도, 조회 프로세스 25초 한도를 유지한다. 본인이 시작한 조회 프로세스 핸들로만 종료한다. 표준 출력·오류와 암호 원문은 기록하지 않는다. 기존 3회 제한과 사용자 종료 판정은 별도로 유지한다. 모의시험 생성 중 JavaScript replace 문자열의 달러와 작은따옴표 조합이 뒷부분을 삽입해 구문 오류를 냈다. 함수 반환값으로 치환하고 실제 PowerShell 파서와 대역 자식을 사용한다. 성공·잘못된 형식·비정상 종료·지연 4건 및 기존 25건 확인.

### R111 — 부팅 후보의 여유 공간과 목록 응답

[공간과 패키지 실측](archive/20261216-space_KO.md). 전송 전 추가 소요량과 실행 후 여유를 계산한다. 실패한 경우 동일 부팅·SHA256·소유권을 확인한 tmpfs 파일만 재사용한다. 이전 시험본 재사용은 별도 사본과 전체 목록을 확인한 비활성 파일만 허용한다. ACM 목록은 분리 수신 후 전체 해시를 확인한다. 호스트의 ident(bytes)와 보드의 ident(path)를 대역에서 구분한다.

### R112 — WARN_ONCE와 장치 누적 카운터

[송신 시간 초과](archive/20261216-wlan-watchdog_KO.md)는 실제 무선 장애다. 새 장애를 확인할 때 경고 개수와 별도로 모든 큐의 tx_timeout과 드라이버 이벤트를 확인한다. 보관한 사건과 동일한 단일 부팅에 한해 원본과 복구 증거를 결합해 정상 복귀만 허용한다. 타 부팅·기능 시험의 보호 조건에는 예외를 전파하지 않는다. 동적 대역은 실제 호출에 필요한 re까지 바인딩해 새 오류의 거부를 실행한다.

### R113 — VPN과 원격 서비스 준비 시점

VPN 응답만 받은 뒤 조회 제한 시간에 도달한 실제 사례가 있다. [전용 실행기](../tools/desktop/Open-E850.ps1)는 기존 VPN 대기 구간에 등록 대상의 SSH 식별 줄을 확인한다. 공개 포트 추가나 자격증명 전송은 없다. 불완전·다른 프로토콜·빈 응답·길이 초과 및 정상 응답과 기존 대역을 함께 검사한다. 새 커널의 무선 송신 카운터도 검증한다.

### R114 — 증분 빌드의 경고 비교와 분석 도구 실행 환경

- 직전 빌드가 비교할 소스를 컴파일하지 않았다면 경고 수 0은 해당 소스의 기준이 될 수 없다. 실제 컴파일 행과 소스 바이트가 같은 이전 이력을 선정하고 상대 경로·열·선언·경고 원문과 개수를 대조한다. 소스 불일치 또는 신규 경고는 다시 검토한다. 비교 실패 후 같은 소스를 재컴파일하기에 앞서 실제 출력과 적용 패치를 확인한다.
- 2026-12-16 [ISP 표 이동](archive/20261216-isp-layout_KO.md)에서 직전 is-resourcemgr·is-interface-library 빌드의 0개와 is-device-ischain의 기존 5개로 오탐을 재현했다. 실제 5개가 있는 빌드로 대조했다. ptrace 하의 LeakSanitizer 초기화 실패는 분석 환경 실패로 보존하고 허용된 WSL 환경에서 같은 입력과 진단 옵션으로 수행한다.

### R115 — 로그 대조용 sed 구분자와 부분 성공

- SSH·VPN·커널 세 분기 중 VPN의 i/o timeout 안 슬래시가 s 명령의 구분자와 충돌했다. tail과 후속 완료 표시로 종료 코드가 0이 될 수 있다. [합성 로그 전체 경로](archive/20261216-wlan-watchdog_KO.md)에서 일치 행을 분기마다 하나씩 강제하고 그 외 입력·시각은 제외한다. bash -n 외에 실제 sed 실행, 표준 오류와 출력 전체를 확인한다. 누락된 양성 분기는 정상 0건으로 해석하지 않는다.

### R116 — SSH 출력에서 식별 키와 장치 이름 분리

- [ISP 장치 대조](archive/20261216-isp-tuning_KO.md). SSH_RC=0과 완료 표식이 있어도 UnexpectedLine이 있으면 해당 필드는 미확인이다. 첫 시도 미분류 행은 원문을 확인하지 못했다. 두 번째 시도에서는 tr이 DEV=의 등호까지 바꾸는 문제와 *isp*가 disp에 일치하는 문제를 확인했다. 고정 키는 변환 밖에서 쓰고 값만 정규화한다. 합성 @ 이름과 기존 오류 분기, 코어로 한정한 실기기 키 세 개를 대조했다. 미분류 행을 성공으로 숨기거나 다른 정상 필드를 일괄 폐기하지 않는다.

### R117 — 파일 형식 비교에서 버전 정수와 표식 바이트를 구분

- [MCSC 구조 대조](archive/20261216-isp-tuning_KO.md) 첫 검사에서 버전 정수를 ISV8 바이트로 덮어써 동일한 숫자를 출력하고도 실패했다. 헤더 표식과 구조체 버전은 다른 변수로 보관하고 원본 해시, pahole 크기 및 실제 정수 비교를 함께 수행한다. 공식 세 파일은 일치했고 합성 두 번째 항목의 잘못된 버전 및 길이는 거부했다. PDF 추출기도 실행 가능 여부와 페이지 수를 검사한다. 도구 부재와 검색 일치 0건은 구분한다.

### R118 — 부분 복제의 누락 객체와 검색 범위

- [카메라 HAL 대조](archive/20261216-isp-obte_KO.md). blob:none 사본의 여러 객체를 fetch --stdin으로 일괄 요청할 때 bad revision과 did not send all necessary objects가 발생했다. 누락을 검색 결과 0건으로 쓰지 않는다. 확정한 커밋의 ls-tree에서 경로와 OID를 읽고 파일별 git show로 가져와 Git blob 헤더를 포함한 해시를 비교했다. 19개와 11개의 처리가 모두 끝난 경우만 해당 범위에 대해 판정한다. 긴 출력의 앞부분만 보이는 경우 전체 판정에는 별도 집계를 쓴다.

### R119 — PowerShell CLIXML과 SSH 실제 출력 분리

- [보드 없는 모의시험과 실측](archive/20261216-isp-obte_KO.md). -EncodedCommand에서 정상 모의 응답과 별도로 stderr에 876 B의 CLIXML이 있었다. 이 환경에서 XML 바이트를 직접 읽으면 파싱에 실패했고 CP949로 읽은 세 항목은 모두 progress였다. 원래 표적 응답의 stderr가 동일하다고 소급하지 않는다. 명령 길이를 확인한 뒤 같은 모의 입력을 -Command로 전달해 출력 전체 일치와 stderr 0 B를 확인했다. 실제 전송에서도 동일 조건을 요구했다. stderr나 오류를 일괄 숨기지 말고 예상하지 못한 행과 종료 코드·출력 판정을 분리해 보존한다.

### R120 — 동시 빌드 중 결과 소비 시점

- [3AA 시험](archive/20261216-isp-input_KO.md)에서 첫 프로필은 준비됐지만 둘째 DVS 소스가 아직 없어 FileNotFoundError가 발생했다. 두 프로필 빌드 작업의 정상 종료, ABI PASS 두 건, 두 쌍의 출력 파일과 해시를 먼저 확인한다. 누락 디렉터리 거부와 실제 경로 수용을 시험한 뒤 미완료 분기만 진행한다.

### R121 — 문서 내부 코드와 링크 구분

- [송신 카운터 정규식](archive/20261216-isp-input_KO.md)에서 문자 클래스 다음 괄호를 Markdown 링크로 오인했다. 이번 문서에서 사용한 세 백틱 코드 블록을 링크 탐색 전에 분리했다. 코드 앞뒤의 실제 및 누락 경로 두 개가 남고 정규식은 제외되는지 검사했다. 코드 구문은 별도로 확인한다.

### R122 — pinctrl의 장치와 드라이버 이름

- 11850000.pinctrl 장치가 debugfs에서는 11850000.pinctrl-samsung-pinctrl로 나타났다. 고정 경로의 미발견을 핀 값이나 장치 부재로 해석하지 않는다.
- 실제 컨트롤러 주소로 한 디렉터리와 정확한 핀 한 줄만 선택한다. 0개·복수·읽기 실패·DAT 누락은 미확인이다. 추정값으로 역할을 바꾸지 않는다.

### R123 — 중첩된 문자열의 대역 입력

- 두 핀 행을 뜻하는 대역에 리터럴 역슬래시와 n이 들어가 한 행이 됐다. 실제 대상 명령의 개행과 대역 파일 바이트를 구분한다. 실제 셸에 정상 1행, 빈 파일, 개행으로 구분한 2행을 전달하고 각각 RC0, 실패, RC31을 요구한다.

### R124 — USB 장치 상태와 실제 J1 분리 구별

- e850-platform-obs-153a2d770af5에서 물리 분리 중 default가 관찰됐다. default는 리셋으로도 발생한다. UDC 한 번 읽기나 감지 핀 단독 판정은 불충분하다.
- 기존 ACM 연결부터 관찰하고 물리 분리 확인, Windows 연결 상태, 같은 부팅의 독립 경로 및 역할을 대조한다. 단순 리셋, 시간 만료, 재연결, 알 수 없는 상태에서는 Host 전환 금지. 복귀 확인 전에는 J1을 다시 연결하지 않는다.

### R125 — 순환 버퍼의 과거 범위와 실시간 검사의 시작점

- USB 임시 작업의 첫 복합 검사에서 오류 레이블이 누락됐다. 개별 단계와 종료값, 실패한 검사 이름을 함께 남긴다. 추출 대역은 외부 지역 변수까지 바인딩한다.
- 이번 부팅에서 확인한 과거 EPIPE의 오른쪽 끝은 3664에서 3685로 이동했다. 실시간 시험 시작 전 동일 부팅의 검토된 저널 해시·기동 원본·시각·등급 및 보존된 기준 레코드를 함께 요구한다. 이를 원본 손실 복구로 보고하지 않는다. 순환한 앞부분만으로 기능을 판정하지 않는다. 기준 레코드 이후 연속성 검사는 그대로 적용한다. 두 실제 구간과 경계 밖 누락, 중간 누락, 두 번째 EPIPE, 승인되지 않은 부팅을 구별한다.

### R126 — 일회성 작업별 실행 파일과 경로 일치

- SSH의 pair live 호출에서 단일 인자만 검사해 길이만 출력된 적이 있다. 인자 전체와 실제 SSH 종료값, 마지막 표식을 요구한다.
- 임시 전송 단계와 실제 시작한 작업의 경로가 다를 수 있다. 같은 작업 식별자로 worker SHA256과 상태 파일·결과 경로를 묶고 이전 준비본과의 혼용, 빈 파일을 거부한다. e12ed34f5263에서 실패, 실제 경로의 2d79517d1051에서 복귀 확인.

### R127 — U-Boot 단일 셀 표기와 복귀 후 모듈 상태

- 로컬 U-Boot 127a42c7의 cmd/fdt.c에서 단일 셀 값은 0x%08X다. 숫자만 있는 기존 I2C 비교의 성공으로 A–F가 포함된 전압 문자열을 검증할 수 없다. 단위와 서식을 원본 소스에 맞춰 생성하고 네 값에 각각 1을 더한 반례도 거부한다. 단순 Z_OK 모의로는 이 결함을 잡을 수 없다.
- 역할 복귀 후 적재 상태는 실제 이전 모듈의 이름과 Live 상태 전체, 허용한 추가 모듈 1개와 기존 장치 역할까지 대조한다. 수량만 늘리거나 모듈을 강제로 내리지 않는다. 이번 부팅의 R125는 기존 0–1996 원본과 4795 이후 연속 관측 파일을 구분한다. R75의 원본 복원 조건은 변경하지 않는다.

### R128 — 관측 시작 시점과 회귀 시험의 상태 격리

- R125에서 Linux의 첫 읽기가 EPIPE이면 직전 번호가 없다. 검토한 같은 부팅의 저널과 원본 및 독립 기준 해시가 모두 있을 때에만 과거 구간의 첫 EPIPE를 한 번 허용한다. 실제 관측 중 유실, 기준 누락, 반복 EPIPE와 해시 불일치는 거부한다. 3664·3685·3961 경계를 재생했다.
- 모듈 검사 모의 객체가 다음 시험에 남아 FAULT가 누락됐다. 다음 레코드 검사를 시작하기 전에 실제 작업의 네임스페이스를 복원한다. 예외 종류와 거부 지점을 확인하며 KeyError를 음성 시험 통과로 집계하지 않는다.

### R129 — 부팅 디렉터리 교환 후 목록 일관성

- 8f165af는 교환 후 STAGED를 반환하면서 BOOT_FILES에는 교환 전 OPP initramfs를 유지했다. 동일 파일을 가리키는 모든 목록을 실제 경로로 결합하고 사전에 교차 검사한다. 구 버전, 보존 디렉터리와 새 입력을 모두 고정하고 교환 전 복구용 객체는 변경하지 않는다. 변경한 한 해시를 되돌리면 이전 검사 코드와 바이트 단위로 일치해야 한다. 프로필 재적용과 양쪽 변조는 거부한다.

### R130 — 인증 전 열 보호 실패와 기동 단계 구별

- e850-wifi에서 온도 검사가 여러 위치에 있다. 실패 시 영역과 센서 원시값, 모드, 기동 단계를 남긴다. 이미 드라이버가 Live이고 인터페이스가 존재하면 재삽입하지 않는다. 인증 재개와 자동 부팅 판정은 분리한다. 실제 이력과 현재 온도·저장·펌웨어·규제 조건을 모두 대조한다.
- 대소문자를 무시하는 BUG: 부분 검색은 debug:도 검출한다. 기존 단어 경계 검사를 사용하고 실제 두 기록과 BUG: 및 I/O 오류 반례를 재생한다. 시험에서 UDC의 실제 PosixPath와 문자열을 모두 처리한다.

### R131 — 관측별 순번 범위와 원본 해시 결합

같은 부팅에서도 링의 시작이 283→284→286으로 바뀌었다. 다른 호출의 시작 번호를 사용하지 않는다. 원본 겹침, 첫 순번과 끝 순번, SHA256을 함께 수집한다. 이전 해시만 있을 때는 검증된 원본의 모든 가능한 시작점 중 단일 일치 여부와 전체 해시를 함께 확인한다. 일치하지 않으면 적용하지 않는다.

### R132 — 전달 실패와 실제 역할, 링크 상태 구분

- PowerShell rc3만으로 상태 변경 여부를 단정하거나 신호를 다시 보내지 않는다. 원래 작업의 대기·완료 수, 역할 쓰기 수, 신호 파일 존재, UDC와 실제 Windows 연결을 따로 확인한다. 426038198e05의 실제 미전달을 보존했다. 링크 상태에 관계없이 configured는 기존 전환 경로에서 거부한다. 제어기 비활성 상태에서 레지스터를 읽지 않는다.
- 이전 문서 내 명령은 고정 줄 수로 자르지 않고 닫는 구분자까지 구문 검사한다. 가상 sysfs 대역은 지정한 루트만 치환하고 개별 파일까지 디렉터리로 치환하지 않는다. 실제 경로형 인자로 시험한다.

- R75를 신규 USB 관측에도 적용한다. 24b25780a70d의 442→464 사이 생략된 레코드는 0~1996의 원본으로만 확인할 수 있다. 양 경계·전체 SHA256 확인과 단 한 번의 과거 구간 조건이 필수다. 첫 레코드 유실과 실시간 EPIPE는 계속 중단한다.

### R133 — 이미 관측한 분리된 기동 기록과 신규 손실의 구분

- 600초를 넘긴 작업은 사용자 확인이 도착해도 신호를 보내지 않는다. 종료 전의 마지막 링크 표식을 현재 상태로 해석하지 않는다. SSH 일반 계정의 역할 속성은 읽기 권한을 먼저 대조하며 접근 불가를 비활성으로 해석하지 않는다.
- R75의 단일 보충을 반복하지 않는다. 현재 부팅에서 두 누락을 모두 포함하는 442~1150 전 구간을 원본과 독립 저널로 검증한다. 양 끝과 중간 원본 레코드, 실제 남은 바이트와 구간 해시를 확인하며 사전 실측과 다른 추가 손실은 허용하지 않는다. 새 감시의 EPIPE와 다른 부팅에는 적용하지 않는다.

### R134 — USB 장치 세션 종료와 Host 구동의 검증 분리

- 998bbea16f4e에서 물리 분리와 Windows ACM 소멸 후 configured Suspend가 유지됐다. 두 단계 경로에서 첫 신호는 ID=1을 유지하는 장치 세션 종료에만 사용한다. 작업자 확인과 실제 분리 증거가 모두 있어야 하며 Suspend 단독으로 판정하지 않는다. DWC3의 정상 종료 경로와 B_IDLE, not attached를 실측한 뒤에만 새로운 두 번째 신호로 Host 구동을 결정한다. Host 구동 시 configured는 계속 거부한다.
- 신호와 시각을 따로 검증하고 조기·재사용·변조·상태 복귀를 거부한다. 신호 대기 만료의 정상 복귀와 Host 기능 실측을 구분한다. 근거와 회귀는 [실험 기록](archive/20261216-usb-window_KO.md)에 보존한다.

### R135 — 저널 발신자와 kmsg 표기 차이

- R133의 고정 끝 1150을 넘긴 실제 1166은 이력 보존 범위가 이동한 경우다. 동일 부팅의 보관 원본 전체와 저널 해시 및 발신자 필드를 고정하고 442~1996에서 시각, 우선순위, 본문을 대조한다. 분리된 발신자 복원과 실측 세 행의 역슬래시 변환만 허용한다. 원본 해시·현행 EPIPE·새 결함 감시는 유지한다. 경계 밖, 중간 원본 변조, 추가 손실은 거부한다. 모의 시험은 문서의 Bash 래퍼와 Python 본문을 구분해 추출한다.

### R136 — 이전 검증 코드 재사용과 부팅별 실패 범위

- lan_guard의 이전 position_monitor 함수 추출 끝은 다음 함수 lan_history_window로 고정한다. 새 함수를 run_trial 앞에 넣었을 때 과거 경로에 여러 함수가 섞이는 것을 막는다. 이전 생성 결과 해시와 새 부팅용 해시를 따로 검증한다.
- 이번 부팅에서만 이전 5개 작업 실패의 이름·종료 원인·역할 쓰기 부재와 후속 복귀 기록, Wi-Fi 중단과 실제 인증 서비스 복귀를 함께 확인한다. 다른 장애와 추가 실패, 미복귀, 새 로그 유실, 대기 작업, 과온은 허용하지 않는다. reset-failed를 호출하지 않는다. [실행 이력](archive/20261216-wlan-thermal_KO.md).

- R137. Markdown의 실행 블록을 가져올 때 마지막 글자 수로 자르지 않고 heredoc 종결 행을 검증한다. 보존한 Bash 전체를 bash -n으로, Python 본문을 compile로 시험하고 둘 중 하나라도 실패하면 실행하거나 배포하지 않는다.

### R138 — 전송 직후와 유휴 상태의 온도 구분

- e89266aeb3에서 유휴 시 40~41°C였으나 state()와 installed()를 반복한 뒤 46°C로 중단했다. 동일 원인으로 단정하지 않는다. 같은 부팅에서 전체 상태 검사를 조용한 측정 구간 앞으로 옮기고, 반복 중에는 각 센서와 저장소, 커널 연속성을 검사한다. 마지막에 작업·서비스·복구 경로·온도를 확인한다. 정상 재부팅 전 30초 이내 44°C 이하, 55°C 이상·무효 표본·보호 해제·실제 오류 즉시 중단을 유지한다. 두 값은 프로젝트의 작업 조건이다. SoC의 최대 허용 온도로 인용하지 않는다.

### R139 — 전송 완료와 반대 방향 검증 구분

- f90b919464f0의 보드 SHA 확인 후 전체 역방향 읽기 45초가 부족했다. 송신 제한이 150초인 경로에 반대 방향도 파일 크기와 연결 속도를 고려한 별도 제한을 둔다. 기존 경로와 해시, 동일 부팅 확인 뒤 쓰기 없이 읽기만 재개한다. 전송 성공으로 검증을 대체하지 않는다. R137의 원문 추출은 Python import 시작부도 포함해 dry로 확인한다.

### R140 — ACM 바인딩과 제어 통신 성립 구분

- [두 부팅의 실제 순서](archive/20261216-acm-ep0_KO.md)를 회귀 기준으로 유지한다. UDC 디렉터리 생성만으로 Exynos OTG 준비를 판단하지 않는다. 같은 부팅에서 ttyGS0·getty가 있어도 failed to enable ep0out과 not attached가 동반되면 제어 통신 기능 실패다. 이 경우 케이블 분리와 전송을 반복하지 않는다. Windows USB 문제는 연결 경로 및 출현 시각이 일치할 때만 해당 보드 증거로 사용한다. Wi-Fi와 원격 기능은 별도로 확인한다.

### R141 — UART 전송 모의 환경과 실제 부트로더 구분

- 단일 PTY 양 끝에 sb와 rb를 직접 연결한 첫 시도는 35초 후 시간 초과했다. [독립 PTY 시험](archive/20261216-acm-ep0_KO.md)에서는 양쪽의 raw 터미널을 분리하고 양방향 전송, 종료 코드와 수신 바이트를 확인했다. 원인을 한 가지로 단정하지 않는다. 이 시간과 처리량은 115200 bps 실측에 사용하지 않는다.
- 과거 UART의 rintenv 오타 기록을 반영해 새 명령을 보내기 전에 완전한 프롬프트를 확인한다. 기존 initramfs 길이가 고정된 호출부와 새 후보를 섞지 않는다. 계정의 비밀번호 인증 잠금은 빈 비밀번호로 해석하지 않는다.

### R142 — 영상 노드 식별과 응용 경로

- 현재 부팅 e850-wlan-gui-rjyj347v.txt의 이름 검색 0개는 장치 부재를 뜻하지 않는다. [드라이버 약칭과 실제 노드](archive/20261215-camera-access_KO.md)를 함께 대조한다. 영상 장치 접근, DMA 힙 접근, GUI 인증과 실제 화면 출력을 구분한다. xwininfo가 없을 때 해상도와 색 깊이는 인증된 X 서버에서 직접 조회한다.

### R143 — YMODEM과 명령 모드 사이의 경계

- [UART 통합 시험](archive/20261216-acm-ep0_KO.md)에서 rb의 파일 일치만으로는 뒤따르는 CRC 명령의 수신을 보장하지 못했다. 가상 U-Boot 수신기에서 블록 순번·CRC16·종료 헤더·ACK와 텍스트 응답까지 연속 검증한다. 실제 UART에서는 응답을 인위적으로 추가하거나 누락된 문자를 버리지 않는다. 송신 중에만 블로킹으로 전환하고 모든 종료 경로에서 터미널 속성을 복원한다. 주소·크기·프롬프트·CRC가 달라지면 부팅하지 않는다.

### R144 — USB 재열거와 커널 기록의 유효 구간

- [재열거 종료 원본](archive/20261216-acm-ep0_KO.md)과 R133·R135를 사용한다. 단순 순번 비교만 하는 임시 수집으로는 읽는 시점의 EPIPE를 구분하지 못한다. 검증된 기존 원본 저장 방식을 먼저 쓰고 예외 경계와 순번을 보존한다. 442, 812 단일 레코드 뒤 1032~2835 연속이라는 관측은 전체 시스템 안전 검사 통과에 사용할 수 없다. 드라이버의 재시도 횟수는 실제 발생 순번과 해당 빌드 상수로 판정한다. 자동 열거가 끝나면 케이블 반복 조작을 요구하지 않는다.

### R145 — 원격 표시 시작과 실제 수신의 판정

- [NV12 시험](archive/20261216-nv12-view_KO.md)의 첫 line 9 중단은 온도 값을 보존하지 못했고, PC가 보드의 표시 시작 여부를 알기 전에 화면을 검사했다. 이전 44°C 이하 시작과 55°C 미만 운전 조건을 유지한다. 세 센서 상태를 최대 30초 확인하고 실제 온도와 준비 여부를 먼저 전달한다. 준비되지 않았으면 수신 누락으로 분류하지 않는다. 화면에서 색상 세 종류를 관측한 결과를 모든 프레임의 수신·센서 처리량으로 환산하지 않는다.

### R146 — USB 포트와 gadget 등록 시각의 대조

- Windows PnP에서는 날짜 필드명을 고정 위치로 자르면 첫 글자가 누락된다. DEVPKEY_Device_ 접두사 자체를 제거한다. [실제 부팅 순서](archive/20261216-acm-ep0_KO.md)처럼 BUSID, 휴대 기기의 역할, 장치별 도착·제거 시각을 함께 대조한다. b_idle 이외에 UART의 gadget 등록 표식이 ACM 바인딩 전에 한 번 나타나는지 검사하고 중복·해제·순서 역전은 통과시키지 않는다.

### R147 — 모의 초기화 순서와 실제 결합 확인

- [OTG probe 후보](archive/20261216-acm-ep0_KO.md)에서 오류 모의용 bb 파일 변형을 파일 생성 전에 실행해 UnboundLocalError가 발생했다. 대역 파일 생성 뒤 실행 권한 설정 전에 변형하고, 오류 분기에서 UDC가 쓰이지 않았는지 확인한다. 실제 b_idle만으로 probe 완료를 판정하지 않는다. 커널 잠금 구현, 같은 장치, 드라이버 연결, 세션을 확인하고 후보 바이트가 달라지면 송신기 길이·CRC·SHA256과 UART 표식 계약을 함께 갱신한다.

### R148 — 중첩한 셸과 정규식 본문 보존

- [UART 조회](archive/20261216-acm-ep0_KO.md) 준비 중 JavaScript 치환 문자열에서 달러 기호 뒤 작은따옴표가 뒷부분 삽입으로 해석되어 Python에 닫는 괄호가 중복됐다. SyntaxError로 대상 전송 전에 검출했다. 코드 본문 치환은 콜백으로 원문을 반환한다. 실행 전 바깥 Python과 내부 Python의 compile, sh -n, Base64 왕복과 SSH 호출 횟수를 확인한다. 대상 출력이 없으면 모듈 부재로 판정하지 않는다.

### R149 — 재시작을 요청하는 포트와 부트로더를 수신하는 포트 구분

- COM12 없는 부팅에서 과거의 wait_reboot는 PowerShell로 COM12를 먼저 열어야 하므로 UART만으로 실행할 수 없다. [외부 시작 수신](archive/20261216-acm-ep0_KO.md)은 별도 안전 조건과 새로운 FTDI 수신 구간을 전제로 한다. 기존 부팅 기록의 배너·5초 카운트다운·프롬프트를 순서대로 대조하고 오래된 프롬프트, 잘린 표식, 다른 버전과 Linux 출력에서 오송신을 막는다. 단독 sync나 FTDI 연결로 정상 종료를 판정하지 않는다. 재부팅 전에 독립 SSH 관리자 명령의 성공을 실측한다.

### R150 — 직렬 포트 개방 시점과 새 부팅 판정 분리

- [실제 수신 기록](archive/20261216-reset-prep_KO.md)에서 clean_read는 NUL을 제거하므로 반환 문자 수로 물리 수신량을 판정하지 않는다. 원시 로그 위치로 최초 1초와 이후 3초를 구분한다. 첫 구간 무수신 또는 관측한 NUL로 시작하는 2 B 단편에 한해 다음 무통신 구간을 확인한다. 이후 1 B라도 오면 대기 진입을 거부한다. 단편은 부트로더 증거로 쓰지 않는다. 송신 금지 준비 모드와 명시적으로 승인된 외부 시작을 분리한다. 기존 프롬프트·새 부팅 확인, 전송 CRC와 열·저장 조건을 유지한다.

### R151 — 직렬 콘솔과 GUI의 창 제목

- [실제 PuTTY 0.85](archive/20261216-reset-prep_KO.md)는 COM12를 지정했지만 창 제목은 PuTTY였다. 창 제목에 COM 번호가 없다는 이유로 콘솔을 중복 실행하지 않는다. 장치·프로세스·응답·보드 측 작업 결과를 구분한다. 사용자 암호 입력은 자동화와 녹화에서 제외하고 등록된 키의 별도 SSH 세션에서 새 관리자 인증의 종료 상태를 확인한다.

### R152 — QUERYCAP에서 V4L2 코어가 추가하는 기능 비트

- [실제 video130](archive/20261216-isp-ready_KO.md)의 5.10.157 v4l_querycap은 드라이버 반환 후 capabilities와 device_caps 양쪽에 V4L2_CAP_EXT_PIX_FORMAT(0x00200000)을 추가한다. 등록값만 비교하면 오탐이다. 장치 방향과 다중 평면, 스트리밍, DEVICE_CAPS를 포함한 최종값을 확인한다. 실측 1종과 반대 방향 구성 1종 및 한 비트 변경 128건으로 확인했다.

### R153 — 행만 추가하는 패치의 적용 여부

- [ISP 전원 전 검사](archive/20261216-isp-ready_KO.md)는 문맥 없는 삽입만 있어 한 번 적용 후에도 git apply --unidiff-zero --check가 성공했다. 두 번째 적용은 하지 않았다. 최초에는 원본 해시를 강제하고 적용 뒤 결과 해시·역방향 검사·정의와 호출 개수를 확인한다. 재개 시 원본 검사가 실패하고 결과 검사가 성공하는지 확인한다. 예상 외 상태에서는 중단한다.

- R114 재발 방지 보완. MCSC 전용 증분 빌드를 is-device-ischain.c 수정에 재사용할 때도 [같은 소스의 직전 컴파일](archive/20261216-isp-layout_KO.md)을 기준으로 삼는다. 5개 LME·YPP 미사용 경고를 개수만으로 허용하지 않는다. 소스 원문·열·메시지를 일대일 대조하고 신규 진단은 별도 판정한다.

### R154 — 추출한 구조체 경계와 호스트 검사 환경
- 2026-12-17 [프레임 제어 결합 시험](archive/20261217-ov5647-color_KO.md)에서도 ptrace 환경의 LeakSanitizer 종료 오류가 재현됐다. 같은 환경에서 새 센서 조합 시험은 처음부터 일반 WSL에서 수행한다. 검사 옵션을 끄거나 실패를 기능 성공으로 세지 않는다.

- [입력 오류 시험](archive/20261216-isp-ready_KO.md)에서 사용하지 않는 가공 헤더까지 추출해 호스트가 ulong을 알지 못했다. 마지막으로 필요한 표 원소 선언까지만 포함하고 컴파일·실행을 모두 확인한다. 샌드박스에서 LeakSanitizer의 ptrace 제한이 나왔을 때 PASS로 처리하지 않는다. 같은 코드를 일반 WSL에서 ASan·UBSan과 누수 검사를 유지해 실행했다.

### R155 — 명령 생성 시 전송 모드와 인수

- [별도 기동 파일 전송](archive/20261216-isp-stage_KO.md)의 첫 호스트 검사에서 인수가 빠져 전송 전 실패했다. dry와 send를 같은 진입점에 명시하고 허용된 인수 하나가 정확히 있는지 검사한다. 임의 모드를 전송으로 해석하지 않는다. 수정 후 dry 3277자, send는 실제 두 파일에 대해 OV_ONCE_2_FILES_OK를 반환했다.

### R156 — 기존 배치본과 새 사본의 링크 수를 구분

- [실측](archive/20261216-isp-stage_KO.md)에서 기존 /opt/e850-platform/fimc-is.ko는 root:root 0644, 7640472 B, 링크 수 2다. 열람 가능한 다른 이름은 확인하지 못했다. 원본은 읽기만 하며 이 경로에서만 기존 소유권, 절대 경로, 해시와 링크 수 2를 요구한다. 새 입력과 저장 사본에는 1을 유지한다. 이전 검사 재현과 경로·링크 수 음성 포함 5건 통과. 대화형 창은 준비 신호를 기다리고 인증과 실행 실패의 종료 코드를 구분한다.

### R157 — 사용자 창은 검증된 파일 진입점을 사용

- Windows Start-Process의 인코딩된 자식 명령이 액세스 거부로 종료되어 SSH에 도달하지 못했다. [기존 방식](archive/20261216-reset-prep_KO.md)과 같은 -File 및 실제 ACL과 두 파일의 해시 검증을 사용한다. 실행 정책은 변경하지 않는다. CheckOnly와 보드의 비실행 원본 조회를 먼저 통과시킨다.

### R158 — 동적 함수 조회와 커널 로그 구간

- [실제 부팅 준비](archive/20261216-isp-trial_KO.md)에서 동적 헬퍼의 getsource가 실패했다. 기존 원본·바인딩 검사와 실제 참조를 구분한다. R148에 따라 중첩 본문을 실제 전달 형식으로 컴파일한다. EPIPE로 구간이 여러 개면 기존 원문과 모든 중복이 일치하고 전체가 연속인지 확인한다. 마지막 일치 레코드의 해시·순번을 다시 확인하고 그 뒤의 누락은 허용하지 않는다.

- [R158 보완](archive/20261216-isp-trial_KO.md). 기존 i2c_loaded의 같은 booti 문자열이 두 분기에 있어 첫 모의 실행이 유일성 검사에서 중단됐다. 들여쓰기와 분기 및 원본 전체 해시를 확인하고 단일 교체 후 정상과 38개 중단 조건을 모의했다. RAM용 길이를 저장 프로필 전체에서 치환하지 않는다.

### R159 — FTDI 제어와 Windows 창 실행 환경

- e850-isp-boot-gr73f3rr에서 root WSL의 PowerShell 호출이 창 생성 전 종료했다. 같은 CheckOnly 인수에서 WSL 내부 root는 Invalid argument, 기존 일반 WSL에서는 OPEN과 RC0였다. [실제 출력과 재개](archive/20261216-isp-trial_KO.md)에서 FTDI와 UART는 기존 제어기에 두고, 준비 신호를 받은 일반 WSL만 로컬 창을 연다. 창을 못 열었다고 이미 진행 중인 수신기를 임의 종료하거나 재부팅을 다시 요청하지 않는다.

### R160 — FTDI 기동 전 무선 측정 로그 구분

- [실제 4개 레코드](archive/20261216-isp-trial_KO.md)에서 scsc/nl80211_vendor.c 4411·4447 및 slsi_wlan_dump_public_action_subtype의 무선 측정 정보가 수신 직후 들어왔다. 원본 보존과 전체 순서 일치 후 새 3초 정숙을 확인한다. 실제 장애·추가 문자열·프롬프트·잘림은 중단한다. 실제 양성 및 6개 불일치 사례를 재생했다. U-Boot 새 카운트다운 검사는 유지한다.

- R148 보완. 정규식 끝의 달러와 따옴표 조합이 상위 문자열 치환의 후행 본문 참조로 해석됐다. 치환 함수를 써 원문을 유지하고, 검사 묶음은 set -eu로 어느 한 단계 실패도 다음 성공의 종료 코드로 덮지 않도록 한다.

- R160의 다음 수신은 sap_dbg.c:50 slsi_rx_debug WF_FW_INFO였다. 기존 로그 2351·2499에 있는 PHY ID 203C, 인수 3, 횟수 1과 일치한다. 재부팅 전 송신 대기 구간에서만 이전 로그의 동일 레코드와 대조한다. PHY 상태의 의미를 추측하거나 전체 WARN을 정상으로 간주하지 않는다. 새 정숙과 전체 로그 검사를 유지한다.

### R161 — 인증 완료와 재부팅 요청을 분리해 기록

- [시험 창](archive/20261216-isp-trial_KO.md)이 닫혀도 인증이 실패했다고 단정하지 않는다. sudo의 세션 열림, 실제 대상 검사의 도달 지점, systemctl 호출 직전, 새 U-Boot 카운트다운과 부팅 해시를 구분한다. 로컬 종료 코드와 고정된 단계·검사 위치만 남긴다. 암호는 읽거나 기록하지 않는다. 만료 입력에서 종료 사유 기록 및 재부팅 요청 0건 확인.

### R162 — SSH와 sudo의 중첩 PTY

- 사용자 관측 `TRIAL_STOP 86.46.43.4 other session` 및 SSH_RC=84. 관리자 인증 직후의 who를 단순히 SSH의 tty 한 개와 대조하면 sudo 보조 PTY가 별도 접속으로 분류될 수 있다. 보드 저널에 INFO 단계가 없어도 호출 행을 반환한다. /proc에서 직접 상위 sudo의 제어 터미널을 확인한 뒤 SSH 원본, 현재 명령의 실제 tty, 기존 ttyGS0만 허용한다. 임의 pts 전체를 허용하지 않는다. 동일·분리 2건, 타 세션·부모 불일치 등 4건, 만료 시 재부팅 호출 0건을 모의 확인했다. 실측은 [시험 기록](archive/20261216-isp-trial_KO.md)에서 구분한다.

### R163 — 실제 시험 서비스와 초기 온도 조건

- 기존 부팅의 HDMI 기준을 독립 시험에 그대로 적용하면 서비스 식별이 달라진다. 실제 선택된 유닛과 시험 폴더 원본의 inode·해시, 실행 경로, 전체 목록과 원본 구성품을 확인한다. 시험용 HDMI 적용 범위는 RAM으로 제한한다. 패치 재조립 시 여러 hunk 사이의 개행을 보존하고 배포 전 최종 바이트 해시까지 대조한다. 중간 개행이 사라진 구현은 호스트에서 탈락했다.
- 현장 Wi-Fi PHY 직후 온도 56°C를 무시하지 않는다. 최초 PHY 가동 전에 온도 여유가 확보되는지 제한 시간 안에 확인한다. 55°C 이상, 모드·센서 누락, 통신·저장 오류, 기한 초과 시 중단한다. 구동 중인 모듈을 다시 올리지 않는다. [회귀와 실측](archive/20261216-isp-trial_KO.md).

### R164 — 로그 본문 안의 단어 경계

- [종료 기록](archive/20261216-isp-trial_KO.md)에서 대괄호 표현으로 FutureWarning이 발생했고 BUG: 부분 문자열이 slsi_rx_debug:에도 일치했다. 대괄호는 역슬래시로 이스케이프하고 BUG:에는 단어 경계를 쓴다. 기존 원본으로 `-W error` 재판독, 실제 14행과 진짜 BUG:·WARNING: CPU: 및 debug: 대조 통과. 이 판독은 보고서용이다. 구동 중의 커널 안전 검사를 바꾸지 않는다.

### R165 — 재사용한 촬영 감시기와 커널 로그 경계

- 과거 Monitor 사용 시 이미 보존한 기동 범위에서도 첫 읽기 EPIPE가 발생할 수 있다. 기동 원본의 해시와 순번을 확인한 뒤 겹치는 모든 레코드를 바이트 비교한다. 끝 순번 도달 전만 다시 동기화한다. 끝 지점 누락·그 이후 EPIPE 및 공백은 차단한다. 모의 스크립트에도 실제 파일 실행의 __file__을 지정한다. [회귀](archive/20261216-ov-xfce_KO.md).

### R166 — 읽을 수 있는 파일과 디렉터리 목록 접근 구분

- [RAW 원본](archive/20261216-ov-xfce_KO.md)의 상위 폴더는 0710이라 일반 사용자가 glob으로 목록을 읽을 수 없다. 검증한 파일명 4개를 명시하고 각 해시를 확인했다. 권한은 유지했다. 헤더 독립 컴파일 시 실제 HAL의 공용 타입 선언이 필요한지 확인하고 보완한 헤더 범위를 기록한다.

### R167 — 커널 펌웨어 경로와 비활성 보관 위치

- [실제 DDK·RTA 배치](archive/20261216-isp-runtime_KO.md)에서 firmware_class.path가 비어 있어야 한다고 가정해 전송 뒤 중단했다. 기동 계획과 실제 커널 설정을 대조하고 현재 프로필이 지정하는 /lib/firmware만 허용한다. 임시 보관소와 분리하고 기본값을 강제로 바꾸지 않는다. 실제 중단 기록과 일치 1건, 공백·상위 보관소·유사 이름·후보 경로 4건을 대조한다. 해시로 검증한 RAM 입력은 같은 부팅에서 재전송하지 않는다.

### R168 — 이전 FEND와 제출 시각의 상대 순서

- [실제 프리뷰](archive/20261216-live-desktop_KO.md)에서 경고가 없어도 정상인 경우를 검증기가 거부했다. is-device-sensor_v2.c의 1441행 조건은 처리 중인 프레임이 있고 그 번호가 현재보다 클 때만 성립한다. 같은 SS1 단일 요청에서 이전 FEND가 먼저 처리되면 경고가 필수가 아니다. 발생 시 대상·번호·간격과 상태는 계속 검증한다. shot 전진·DMA on과 다음 off·양쪽 DQBUF·오류 비트가 일치해야 한다. seq 3822~3824와 기존 221건, 누락/중복/CSI 실제 오류 변형으로 대조한다. 모의 close 수는 DMA의 fd와 매핑을 각각 세며, EPIPE 구분자마다 원본을 분리한 뒤 연결한다.

### R169 — 카메라 정리 중 중첩 중단과 임시 콘솔 설정

- 이미 STREAMOFF로 진입한 자식이 모니터의 SIGTERM을 받아 LEADER 종료 반환값을 잃었다. 오류를 계속 전파하되 정리 중 두 번째 예외로 정리를 중단하지 않는다. 이전 종료 구간의 두 큐 경고는 전체 부팅 로그 바이트와 실제 전원·참조 수·close를 확인한 해당 순번에만 귀속한다. 새 순번이면 중단한다.
- exec 모의 실행에 __file__을 제공하고 생성한 본문이 실제로 쓰는 개행 바이트를 확인한다. 최초 모의시험에서 중복 이스케이프를 발견했다. 수정 후 정상과 예외 모두 콘솔 설정 복원 확인. 실제 실행 결과는 [프리뷰 이력](archive/20261216-live-desktop_KO.md)에서 구분한다.

### R170 — initramfs 변경 대상이 루프 변수로 덮인 경우

- 첫 생성 시 플랫폼 해시 치환 변수 name이 CPIO 대상 이름을 덮었다. 비교문도 같은 변수를 써서 변경 0건을 놓쳤다. 원본 해시 41d7abe4…가 그대로 나와 제외했다. 별도 키를 사용하고 재파싱 결과에서 실제 본문 차집합이 정확히 bin/stage1-storage 하나이며 새 블록이 1회인지 확인한다. 동일 사본과 대상 누락은 거부한다. [실험](archive/20261216-vga-start_KO.md).

- R170 보완. 모의 건강 검사에서 최초 AST 목록을 고르면 systemctl 인수를 골랐다. 알려진 7개 항목과 첫 항목을 함께 지정한다. 미지 실패, 필수 서비스 실패, 연결 끊김을 주입해 검출했다.

- R170 기록 도구 보완. 바깥 OUTER 본문 안의 문자열에 포함된 PY 표현을 실제 heredoc 시작으로 오인했다. 실제 줄 시작의 종료 레이블까지 같은 레이블로 검사해 14개 블록을 다시 대조했다. 기동 제어기의 개별 compile과 bash -n 결과와 구별한다.

### R171 — 화면 종료 모의 시험에서 실제 통신과 대역 구분

- WSL 격리 환경에서 테스트 소켓 shutdown은 EPERM이었다. 모의 select가 이미 창 종료를 전달한다. 해당 분기는 반환 모의 시험으로만 기록하고 실제 X11 창 종료 후 서비스의 STREAMOFF, PM과 재대기를 따로 확인한다. systemd-analyze에는 실제 의존 유닛도 함께 전달한다.

- R171 보완. X_READY 관측 뒤 호스트에서 sys 미정의로 반환 코드 전달이 실패했다. 대상 본문의 import와 호스트의 import가 다르다. 두 실행 환경의 compile과 호스트 종료 경로를 함께 확인한다.

### R172 — 순환한 부팅 기록, 창 수명과 SSH 종료

- Linux 5.10 printk.c devkmsg_read는 요청 순번과 읽은 순번이 다르면 커서를 이동하고 EPIPE를 반환한다. 실제 관측 812 → EPIPE → 2462–4632. 첫 연결 전에만 보존본의 시작·끝과 겹치는 바이트를 모두 확인한다. 서비스에서 시작할 때 한 번 연결해 유휴 상태에도 읽고, 이후 EPIPE와 순번 누락, 잘못된 중첩, 새 CSI 오류는 중단한다. 부팅 기록을 지우거나 경고를 숨기지 않는다.
- GIO 자식이 SSH 출력을 상속하면 오류창이 남을 때 호스트가 대기한다. 자식의 출력을 개인 RAM 로그로 분리하고 창과 장치 상태를 별도로 판정한다. 생성기 자체에 쓰는 Path 이름도 대역 실행한다. 수정 전 호스트에서 P 누락을 발견했다.

### R173 — transport 응답과 Wi-Fi 기능 판정 분리

- Wi-Fi 전용 preflight.parse는 OBS만 보낸 작업에도 status=STOP을 쓴다. 과거 JSON은 유지한다. OBS에는 rc와 유일한 순서 마커, 전체 대상 명령의 종료값 및 작업별 필수 결과를 사용한다. 카메라 실패도 조회 마커는 정상일 수 있으므로 PM이나 READY 한 개를 통과로 간주하지 않는다. 같은 원본의 실패 16fc808e4388, 정상 bcfd2f89c946, 등록 57c731e037df를 구별한다.

### R174 — 외부 기동 전 준비와 검사 코드의 독립 실행

UART 본문을 문자열로 검사할 때 그 안의 `from pathlib import Path`가 바깥쪽 검사기에 적용되지 않는다. 최초 실행은 Path 미정의로 보드 송신 전 중단했다. 검사기의 별도 import와 이전 원본 재생을 확인한다. Windows의 VPN 경로는 설치된 Program Files 경로로 확인한다. PnP 등록이나 Online 하나로 정상 접속을 판정하지 않는다.

### R175 — procfs의 길이와 SSH 출력

`gzip -1c /proc/last_kmsg`의 SSH 종료값은 0, stderr는 55 B였다. 원문을 저장하지 않아 정확한 메시지는 미확인이다. WSL에서 `gzip -1c /proc/self/status`는 실제 길이가 stat과 다른 가상 파일에서 `file size changed while zipping`을 냈다. `gzip -1c </proc/last_kmsg`로 스트림을 처리한다. stderr를 버리지 않는다. 실제 복구 부팅 ID, 독립 채널의 SHA256과 예약 영역 길이, SSH 종료값 및 gzip 무결성을 함께 확인한다.

R175 정정. `<` 리다이렉션도 procfs 파일을 stdin으로 직접 열기 때문에 동일한 메타데이터를 볼 수 있다. 실제 rc0 stderr 45 B. 대상 gzip을 제거하고 `head -c 2097153`으로 한 바이트 초과까지 식별하며 2097152 B만 수용한다. stderr 발생 시 별도 비공개 보관한다.

### R176 — 실제 패닉과 debug 문자열 회귀

광역 탐색의 대소문자 무시 BUG:는 debug:의 일부와 일치했다. 서비스의 기존 단어 경계와 실제 로그를 사용한다. [#30·#31 재생](archive/20261216-isp-remaining_KO.md) 패닉 관련 9행·정상 진단 6행·인접 오류 5행을 확인했다. 임시 스택 추출기의 일반 문자열 역슬래시 경고는 원문에 보존하고 이후 정규식은 raw 문자열을 쓴다. Markdown 링크 검사에서 코드 블록 안 Python 호출이 링크로 집계돼 코드 블록을 제외한 본문 링크를 다시 확인했다.

R176 보완. 코드 블록 정규식을 검사 명령에 삽입할 때 치환 문자열의 달러 기호와 따옴표가 후행 문자열로 해석됐다. 검사 명령을 직접 구성해 실행했고 6개 문서의 본문 내부 링크 266개 대상이 모두 존재했다.

### R177 — Debian 목록 이름과 압축 파일

WSL 대역에서 도메인이 포함된 목록 이름에 with_suffix('.xz')를 적용해 마지막 점 뒤의 긴 경로 요소가 잘렸다. 대상은 처음부터 원래 이름에 .xz를 덧붙인다. 대역도 with_name(dest.name+'.xz')를 사용했다. 원본·압축본·빈 목록을 구별하고 APT 결과 불일치 시 원본 복귀, 기존 설정과 손상 파일 및 열 상태 거부를 확인했다.

### R178 — UART 대역의 CPU 주소와 PSCI 값

OV5647 부팅 후보의 WSL 대역에서 CPU 노드 순번을 그대로 reg로 반환해 다섯 번째 CPU에서 PSCI map 오류가 났다. 실제 제어기와 DT의 두 클러스터 배치를 따라 0–3, 0x100–0x103으로 대역만 교정했다. 실제 지도 검사는 유지한다. [호출부 재생](archive/20261216-ov-fit-trial_KO.md)에서 8개 모두 확인하고 세 CRC를 하나씩 바꿔 거부를 확인했다.

### R179 — 자동 부팅 UART와 후속 호스트 검사식의 경계

기존 성공 세션 전체를 자동 부팅 UART로 취급하면 나중에 기록한 [HOST] dmesg | grep -Ei 명령의 E850_CORE STOP와 Kernel panic까지 실제 장애로 오인한다. [원본 구간 대조](archive/20261216-ov-fit-trial_KO.md)에서 111793 위치에 systemd 인계, 205103 위치에 호스트 명령을 확인했다. 과거 기록의 재생 입력은 부트로더 배너부터 인계와 USB 설정이 모두 관측되는 지점까지다. 실제 수신은 추가 10초까지 판정하고 이후 보드 로그는 별도로 검사한다. 원문은 보존한다. 실제 패닉, 프롬프트 복귀, 크기 및 USB 상태 오류는 계속 거부한다.

### R180 — 정상 자동 세션과 연속 단절 분리

실제 Windows 로그에서 session 0, 1, 2 모두 데스크톱이 연결됐는데 기존 횟수 제한은 다음 단절에서 대기를 끝낸다. 자동 실행에 한해 SSH keepalive 5초 × 12회 후 터널 생존과 데스크톱 창·연결을 다시 확인해 안정된 세션을 분리한다. 인증 실패는 즉시 중단하고 수동 실행 제한, 사용자 닫기 및 3회 연속 단절 제한은 유지한다. [실제 PowerShell AST 대역](archive/20261216-cam-request_KO.md)의 SFFSFFF 예상값은 네 번째 연결에서 안정 판정 직전까지 0·0·1·2이고 이후 0·1·2다. 대역의 첫 기대값 0010012를 0012012로 교정하고 대기 4개, 반복 5개, 안정 판정 5개를 통과했다.

### R181 — 실제 초기 RAM 파일과 설치 앱을 분리해서 확인

Debian의 6개 파일만 바뀌어도 내장된 /e850-r3-core/core.sh의 과거 온도 검사는 남을 수 있다. 동작 중인 시스템의 /boot 경로, initramfs 해시, CPIO 내부 스크립트와 바깥 사본, 다음 부팅 용도를 각각 확인한다. [실제 48개 초기 모듈과 새 온도 검사](archive/20261216-early-ov_KO.md)에서 기존 cpio_entries는 gzip 바이트를 직접 받고 rows와 contents를 반환한다. 처음에 해제한 newc 바이트를 넘긴 중복 해제로 BadGzipFile이 발생했다. 반면 e850-fix-storage-initramfs.py의 parse는 해제한 newc를 받고 종료 레코드까지 포함한다. 입력 형식과 반환 계약을 구분한다. 22개 대역에서 세 센서·누락·중복·경계값 및 구버전 70°C를 확인했다.

R176 재발 방지 보완. 보관 코드에 Markdown 펜스 문자열이 들어 있으므로 줄 전체가 닫는 펜스인 경우에만 블록을 끝낸다. JS 정규식 문자열 변환은 치환 함수로 처리한다. 일반 치환으로 생긴 검사 명령의 SyntaxError를 고친 후 5개 블록의 SHA256, bash -n, Python 컴파일과 기존 문서 추출을 확인했다.

### R182 — 과거 U-Boot 응답의 경계와 임시 변수명

[초기 OV RAM 전송 준비](archive/20261216-early-ov_KO.md). CRC32의 `==>` 내부에 `=> `가 있어 단순 분할 시 정상 값도 사라진다. CR 정규화 뒤 줄 시작 프롬프트를 확인한다. 첫 fdt header와 마지막 확인을 구분한다. 재생할 때만 첫 setenv 키에서 확인한 임시 접두사를 해당 모듈에 한정해 사용한다. 실제 부팅의 난수와 판정은 그대로 둔다. 65개 명령과 파일별 CRC 반례 3개를 확인했다.

### R183 — 경로 부재 검사 중 문자열과 Path 혼용

[OV 시험 모듈 압축](archive/20261216-ov-reserve_KO.md). need에 넘기는 오류 문자열은 조건의 참·거짓과 관계없이 먼저 계산된다. 부재 검사의 인자가 str이면 f.name에서 AttributeError가 난다. P(f).name으로 통일했다. 원본 대조·권한 파일·기존 경로·불완전 XZ·공간 부족 및 정상 보관 여섯 대역과 실제 제어기 조립, 명령 길이를 함께 검사한다.

R183 대역 구성 보완. 20개 후보 조립의 일부를 추출할 때 바깥 boot와 안쪽 zlib가 누락돼 각각 NameError가 발생했다. 보관한 명령의 SHA256, 원래 boot 값, 실제 대상 본문의 SHA256을 대조하고 부분 실행에 필요한 import를 포함했다. 실제 대상 원문은 수정하지 않았다.

R176 추가. 코드 블록 수를 셀 때에도 시작 펜스와 언어 이름이 줄 전체인 경우만 센다. 부분 문자열 검색은 코드 내부 두 문자열까지 세어 16개가 됐다. 줄 기준으로 보존 명령 14개와 정확히 일치했다.

### R184 — sysfs 시작 경로가 링크인 경우

열 영역을 가리키는 /sys/class/thermal/thermal_zoneN은 링크다. find 기본 동작으로 시작 링크 자체만 검사한 0개를 장치 결함으로 해석하지 않는다. 실제 대상의 cdevN 이름 중 심벌 링크만 검사하고 cdevN_trip_point와 분리한다. [현재 부팅 검증](archive/20261216-phy-cooling_KO.md)에서 0으로 잘못 집계된 세 영역이 각각 8개로 확인됐다.

R38 후속. [HDMI 복원 패치와 과거 로그 재생](archive/20261216-phy-cooling_KO.md). 출력·내장 원본·브리지까지 일치하는 버전에만 적용한다. 메모리 복원 직후 한 번 읽은 bytes를 비교와 해시에 함께 사용한다. /mnt/data의 실험 환경 경로가 없을 때는 실제 보존 ZIP의 구성원 해시를 먼저 확인한다. HPD, 실제 표시, 화면 메모리 복원을 구분한다.

### R185 — 독립 기동 서비스의 준비 판정

[실제 서비스 조회와 회귀](archive/20261216-power-ready_KO.md). 여러 systemctl show 출력을 연속 저장하면 빈 줄이 없다. 실제 Id= 경계와 고유 개수, 중복 속성, 종료 표식을 검사한다. 원본에서 실패·누락·중복·잘림을 거부한다. SSH 배너와 비밀번호 파일 생성은 Type=notify 데스크톱의 준비 완료를 보장하지 않는다. 기존 인증 한 번 안에서 준비를 기다리고 실패·시한 초과·파일 소유 및 링크 오류를 거부한다. 함수 본문 대역은 주석의 소유격 작은따옴표를 코드로 결합해 처음 rc127이 났다. 표현식 줄만 추출한 양쪽 셸 대역과 PowerShell AST의 실제 호출 경로를 함께 확인한다.

R185 추가. powercfg 출력의 16진수 행에는 최소·최대·증분도 포함된다. 실제 다섯 행에서 AC와 DC 레이블을 각각 구분한다. 앞의 0을 설정값으로 추정하지 않는다. 문서 편집 시 중첩 명령의 역슬래시는 원문 문자열로 보존하고 실제 파일의 항목을 대조한다.

### R186 — 부팅 모듈별 실제 패키징 확인

[VBUS와 RTC 원본 대조](archive/20261216-independent-boot_KO.md). 동일 이미지라도 일괄 strip을 가정할 수 없다. 실제 보존본으로 VBUS strip 후 일치와 RTC strip 전 일치를 각각 확인하고 반대 조건은 거부한다. 재빌드의 build ID만 달라도 원본과 동일 판정하지 않는다. 실제 ELF 구간, 참조 CRC, 실행 바이트를 대조하고 검증용 디버그 경로를 맞춘 뒤 전체 해시를 확인한다. 새 환경의 실제 해시와 이전 설치본의 검증 명세는 분리한다.

### R187 — 외부 WLAN 모듈의 상대 경로와 설치본 확인

[SCSC 사례](archive/20261216-fcq-hpd_KO.md). mgt.c의 상대 경로가 요구하는 drivers/misc/samsung/scsc 헤더를 원본 경로 구조 그대로 분리한다. 참조 심벌 CRC, 수출 심벌과 실제 설치된 시작 프로그램의 누적 패치·온도 이관·최종 해시를 대조한다. 후보 쌍의 파일 선택 분기에서 직전 또는 잘린 바이너리를 거부한다. SSH 일반 계정의 파일 접근 실패와 부팅 식별자의 원문·해시를 혼동하지 않는다. 현재 부팅은 저장해 둔 전체 SHA256과 비교한다.

R187 추가. DT 심벌 gpa2가 최종본에서 사라져도 실제 컨트롤러 경로와 핀 뱅크를 대조할 수 있다. 고정 DTB 해시·compatible·기존 pinctrl 기본 상태 부재를 확인하고 전체 정규화 결과를 대조한다. 연결을 확인할 수 없는 상태의 GPIO 값은 단선 증거로 쓰지 않는다.

### PABLO 메타데이터 비교 입력

[실제 사례](archive/20261216-isp-resume_KO.md). is-video.o는 LLVM bitcode라 ELF 판독에 실패했고 pyelftools는 모듈의 재배치 유형 0을 처리하지 못했다. 배포본은 디버그 정보가 제거됐다. 빌드 디렉터리의 strip 전 fimc-is.ko와 AArch64로 만든 비교 객체에 pahole을 사용한다. 빈 결과를 일치로 처리하지 않는다. 구조체 개수와 크기, 필드별 위치·길이, magic 위치와 값을 함께 비교한다. exynos3830과 다른 exynos850을 음성 사례로 유지한다.

### 카메라 노드와 할당기 식별

[SSH 노드 비교](archive/20261216-isp-resume_KO.md)에서 일반적인 video101과 system 힙을 추가 조회했지만 현재 SS1과 할당기 입증에는 사용할 수 없다. is-video.h의 열거 시작값과 실제 capture_session의 Queue 번호·힙 경로·실행 계정을 먼저 대조한다. 미사용 장치의 부재와 사용 중인 장치 오류를 구분한다.

### 링커 대역의 관찰 상태와 실제 캡처 길이

[DMA-BUF 대역 시험](archive/20261216-isp-resume_KO.md)에서 --wrap=ioctl로만 바뀌는 정적 카운터의 관찰이 최적화 수준에 따라 달라졌다. 대역의 관찰 상태만 volatile로 두고 -O0/1/2에서 비교한다. 실제 큐 동기화 수단으로 사용하지 않는다. 고정 영상 크기와 CAPTURE bytesused는 구분하며 장치·형식별로 실제 producer를 확인한다. 다른 장치로 0 허용을 확장하지 않는다.

### Xfce의 systemd 런타임

[실제 실패](archive/20261216-isp-resume_KO.md). 비대화형 SSH에 /run/user/UID를 가정하지 않는다. e850-desktop@의 RuntimeDirectory와 e850-xfce.py의 계정 조회·lstat·0700 검사를 그대로 사용한다. 없을 때 임의 생성하거나 다른 계정 디렉터리로 우회하지 않는다.

### 3AA 프레임 입력과 색 제어

[보정 이식](archive/20261217-ov5647-color_KO.md). 과거 영 초기화 대역은 3AA의 최소 FPS 나눗셈을 실행하지 않아 실기기 필수값이 누락돼도 통과했다. 최소 FPS 0·역전·VGA 상한 초과를 거부하고 유효 입력과 함께 대조한다. is_lib_isp_set_ctrl의 반환 0만으로 처리 성공을 판정하지 않는다. 요청과 결과의 식별자·모드·행렬·게인, 드라이버 오류와 실제 영상까지 구분한다.

### ISP OUTPUT 메타데이터와 오류 주입

[한 프레임 결합 시험](archive/20261217-isp-session_KO.md)에서 I0S 메타데이터 길이가 1 B 줄어도 통과했다. 이전 모의 DQBUF는 길이와 사용량을 채우지 않았다. OUTPUT 대역은 제출한 두 평면의 길이·bytesused를 반환하고 실제 코드에서 type, memory, fd, length, bytesused, data_offset, 인덱스와 오류 비트를 대조한다. CAPTURE의 0 bytesused 예외를 OUTPUT으로 확장하지 않는다. 실패 시 중복 제출·회수가 없는지와 종료 실패를 별도로 확인한다.

### DMA-BUF 권한과 전달

[권한 거부와 대조](archive/20261217-isp-session_KO.md). 기존 익명 메모리 SSH 시험과 COM12의 실제 DMA 할당을 구분한다. 일반 사용자의 heap 직접 열기는 PermissionError였다. 소유권을 바꾸지 않고 기존 관리자 콘솔에서 할당한 버퍼만 인증한 로컬 수신자에게 전달한다. 양방향 SO_PEERCRED, 버퍼 개수·크기, 잘못된 수신자 거부와 종료 시 회수를 확인한다.

### OV5647 설정표와 측정 시간

[타이밍 대조](archive/20261217-ov5647-timing_KO.md) 시 3열 표의 바이트 수와 다음 줄 주소가 공백 정규식으로 연결돼 87건을 131건으로 잘못 읽었다. 행 내부 공백만 허용하고 원본과 순서·개수·마지막 시작 명령을 대조한다. R154처럼 추출 대역에는 필요한 매크로만 포함한다. 커널 전용 is-cis.h를 가져오거나 빈 err 매크로로 조건문을 비워 호스트 빌드가 실패했다. 오류 호출을 계수하고 -Werror를 유지했다. 프레임 간격은 같은 종류 이벤트의 시간 차를 실제 프레임 번호 차로 나눈다.

### 센서 범위 조회의 성공 조건

[OV5647 대조](archive/20261217-ov5647-limits_KO.md)처럼 성공 반환, 초기값 덮어쓰기, 단위, 모드와 일치하는 범위를 함께 검사한다. CALL_CISOPS의 비어 있는 콜백은 성공을 반환할 수 있다. 캐시 사용·직접 호출·미초기화 상태를 구별한다. 현재값과 지원 범위를 구별하며 실제 게인이나 노출로 대체하지 않는다.

### 노출 제어와 색 보정의 구분

[실제 copy_sensor_ctl 분기](archive/20261217-ov5647-limits_KO.md)를 근거로 센서 수동 제어 요청과 WDR을 구분한다. AWB OFF만으로 센서 수동 노출로 판정하지 않는다. 작성 시점과 큐 시작 직전의 변경 사례를 함께 확인하고, 허용 대조군과 거부 시 추가 ioctl 횟수·버퍼 원본 보존을 확인한다.

### 한 프레임 종료와 증거 저장의 회귀 방지

[자동 수집 이력](archive/20261217-isp-observation_KO.md). 첫 시험의 24+syncs 식은 두 번째 동기화와 센서 종료 오류 번호 26을 동시에 선택했다. 주입 위치마다 고유 번호를 할당하고 복합 실패는 별도 사례로 둔다. 프레임 번호 불일치는 -EBADMSG, OUTPUT 길이 차이는 -EPROTO를 실제 구현과 대조한다. ARM64 대역은 uint8_t 선언 전 stdint.h가 필요했고 Python 연계 대역에서 root 인자가 남아 컴파일이 실패했다. 생성한 C의 실제 인자와 선언 순서·심볼을 -Werror로 확인한다. 감시 콜백 예외는 ctypes에 맡기지 않고 실패를 반환해 정리한 뒤 원인을 전달한다. 센서 및 큐 종료와 저장 오류를 구분하고 종료 실패 시 성공 파일을 만들지 않는다.

### 조건부 빌드와 곡선 위치의 오탐

[기본값 시험](archive/20261217-isp-defaults_KO.md). DISABLE_SETFILE에서만 검사 함수 정의와 호출의 조건이 달라졌다. 입력 검사 변경 시 실제 .cmd에서 두 구성의 정의·호출·객체 생성을 확인한다. 전처리 비교의 첫 실패는 merr의 __LINE__이 2921에서 2929로 옮겨진 것이었다. 해당 인자 한 곳만 치환하여 비교하고 나머지 차이는 남긴다. 32쌍 float 곡선의 입력 축만 검사하면 다음 채널과 이어져 4 B 이동한 오탐이 생겼다. 정렬 4종의 실제 생성값과 절단본으로 느슨한 검색과 양 축·끝점이 일치하는 검사를 구분하며, 위치를 모르는 바이너리에 결과를 쓰지 않는다.

### 기존 조립 코드의 이름공간 및 ARM64 실행 파일

[초기 후보 실행](archive/20261217-isp-sirc_KO.md). 해시가 고정된 이전 코드를 exec로 읽을 때 같은 src 이름을 사용해 Path가 str로 바뀌었다. 별도 사전에서 필요한 함수와 문자열만 가져오고 원래 입력 파일을 끝까지 확인한다. 호스트와 ARM64를 묶을 때 설치된 qemu-aarch64-static 경로 및 컴파일러를 먼저 확인한다. 호스트 파서 통과 후 qemu-aarch64 부재로 실패한 경우 해당 ARM64 분기부터 재개한다. 최종 출력은 검사 완료 후 별도 개인 경로에만 보존한다.

### 기존 RAW 비교 코드의 함수 경계

[고정 광원 계산](archive/20261217-isp-fixed_KO.md)의 상한 초과만 분리할 때 tone 함수만 지우고 그 함수의 끝점 검사를 남겨 입력을 읽은 직후 NameError가 발생했다. 변환을 포함하는 시험에는 그 검사를 유지하고, 선형 값 비교에는 사용하지 않는 함수와 호출을 함께 제외한다. 두 경로에서 같은 4개 프레임의 상한 초과 수가 맞는지 대조한다.

### 장치 해제 후 결과 발행

[카메라 점유 시험](archive/20261217-isp-owner_KO.md). C 프레임 저장이 끝나도 소유자가 장치와 매핑을 해제하고 로그 및 유휴 여부를 확인하기 전에 결과를 발행하지 않는다. 종료 시 점유와 늦게 도착한 CSI CRC 두 사례에 대해 원본만 남고 성공 보고서와 화면 파일은 없는지, 경쟁하는 프로그램이 종료 중에도 점유하지 못하는지 확인한다.

### R172 추가 · 장시간 가동 후 정상 전환

[실측](archive/20261217-independent-power_KO.md)에서 초기 원본과 현재 커널 순환 버퍼가 겹치지 않았다. 감시 서비스의 시작 시각·재기동·원본 구독과 동일 부팅 저널을 함께 확인한다. 양쪽 시각·우선순위·커널 내용 일치, 중간 커서 유일성, 누락 진단 및 기존 오류 판정이 필요하다. 실시간 구간은 원본 순번 연속성을 유지한다. 하나라도 확인할 수 없으면 이 경로를 이용해 전환하지 않는다. 부팅 직후의 기존 원본 검사와 서비스는 유지한다.

R172 실물 대조 통과. 임시 점검이 남긴 failed 상태도 is-system-running에 영향을 준다. 실패한 유닛 이름 전체·종료 코드·로그가 이번 검사와 모두 일치할 때만 그 유닛을 지정해 reset-failed하고 원본 로그를 보존한다. 임시 확인에는 별도 로그 및 --collect를 사용한다. 다른 유닛의 실패를 무시하지 않는다.

장비 명령을 보존할 때 최상위 heredoc의 실제 종료 줄을 기준으로 잘라 그 안에 포함된 다른 명령이 호스트에서 실행되지 않게 한다. 이번 WSL 모의 실행의 마지막 PowerShell 조회에서 소켓 접근 오류를 확인했다. 새 명령은 줄 끝을 정규화한 다음 따옴표를 연결하고 bash -n, 실제 입력의 Python compile, 환경별 실행을 구분한다.

### R188 · 부팅 중 Wi-Fi 접속과 원격 DNS 시작 조건

[연결 지연 실측](archive/20261217-independent-power_KO.md)에서 드라이버 ready 이후 한 채널만 스캔해 인증 전에 DNS가 90초 시간 초과했다. 허용 채널과 동일 네트워크 신호를 비교하고 실제 EAP·DHCP, networkd의 wlan0 IPv4, 사설 DNS, VPN·SSH·Xfce와 Windows 뷰어의 시작을 분리한다. 먼저 wlan0:routable 및 IPv4를 기다린다. 인증 완료 및 임대 검증은 그대로 둔다. 네트워크가 없을 때 무선 드라이버나 인증을 반복 재시작하지 않는다. COM12로 서비스를 복구한 부팅은 독립 기동 통과로 보지 않는다.

R188 추가. Windows 자동 프로그램이 기록 중인 로그에 Get-FileHash를 경로로 실행하면 읽기 공유 위반이 발생했다. 같은 기간 시작한 두 관측기의 오류를 연결 실패로 분류하지 않는다. FileShare.ReadWrite로 읽어 메모리에 고정한 길이와 SHA256을 사용한다. 열린 로그의 최종 파일 해시와 구분한다. PowerShell 문자열의 내부 작은따옴표는 Bash 인자 경계와 분리한다. 시작 시각은 사용자 LED 보고와 혼동하지 않고 새 세션의 시각만 비교한다.

등록된 보드 한 대에 대한 Windows PowerShell 진단에서 네이티브 프로그램의 no reply가 ErrorActionPreference=Stop으로 NativeCommandError를 발생시켰다. 명시한 대상의 응답 없음과 로컬 조회 자체의 오류를 구분한다. 자동 프로그램의 판정은 기존 조건을 유지한다.

### R189 · DC 차단 시각, DHCP 대기와 종료 상태

재부팅의 RTC 유지와 완전 전원 차단은 별도로 확인한다. S2MPU12 초기화와 Debian 빌드 시각 보정, 인증서 유효 기간, EAP·DHCP 순서를 같은 boot ID의 monotonic 시각으로 비교한다. 시각 오류를 계정 오류로 간주하거나 인증서 검증을 끄지 않는다. 이전에 실패했던 연결을 자동 반복하지 않는다. 공식 시각 복원 패키지의 이전·이후 시각 모의 검사와 실제 새 부팅 검사를 구분한다.

ACM ReadUntil 명령 하나는 12초 한도다. 설치가 이미 systemd에 접수된 뒤 응답만 늦으면 이름과 본문 해시가 일치하는 유닛 로그를 회수하고 패키지·유닛·시각 파일을 확인한다. 설치를 재시도하지 않는다. 긴 관측은 호스트의 별도 수신 구간을 두고 실제 PowerShell 파서로 점검한다. UART를 꽂을 때 DC를 먼저 빼야 하는 배치에서 케이블 연결을 위해 강제 차단하지 않는다.

### R190 · 시간대 상대 링크와 오프라인 설치 준비

`timedatectl set-timezone` 결과의 `../usr/share/zoneinfo/Asia/Seoul`을 절대 경로 문자열과 직접 비교해 중단했다. `resolve(strict=True)`의 최종 대상, 데이터 SHA256, 실제 `+0900`을 함께 대조한다. 다른 대상·잘못된 해시·깨진 링크는 거부한다. 임시 유닛 실패는 원인과 로그를 보존하고 해당 유닛 하나만 처리한다. Debian 제어 파일 추출 시 상위 디렉터리를 먼저 만들고, systemd 의존성 검사는 상위 플랫폼 유닛 정의를 포함한다. 관리자 전용 유닛은 대상 root에서 확인한다.

### R191 · 생성된 대상 함수의 전역 참조

main 내부 import는 별도 deploy 함수에 전달되지 않는다. 최종 전달 본문을 `__file__`과 실행되지 않는 `__name__`으로 적재해 함수와 중첩 코드의 LOAD_GLOBAL에서 전역·내장 이름을 대조한다. 2c4d55ba…에서 shutil 1개, 수정본 cbdb2d5d…는 0개다. 문법 검사와 별개로 누락된 이름을 확인한다.

### R192 · 바탕화면 준비와 실제 상태 관측

Type=simple 시작은 작업 폴더 생성 완료를 보장하지 않는다. 소켓 활성화나 유닛 순서만 믿지 않는다. 소유자·0700·경로가 일치하는 runtime을 기준으로 workspace와 Desktop의 부재·동시 생성을 처리한다. 이전 버전에서 발생한 FileNotFoundError를 재현하고 먼저 시작하는 아이콘 2종과 세 아이콘 병행, 링크·변조·권한 5건을 검사한다. `is-system-running`이 비정상일 때도 먼저 개별 유닛·다른 기능·실제 안전 상태를 저장한 뒤 해당 결과에 맞게 실패 판정을 유지한다. 이전 `running`·이번 `degraded` 증거를 구분한다.

### R193 · DMA 동기화와 큐 실패 뒤 정리

DQBUF의 대기와 DMA_BUF_IOCTL_SYNC 중단을 분리한다. 성공한 접근 시작마다 종료를 확인하고 오류 경로에서 같은 장치 작업을 반복하지 않는다. 정상 순서는 정상 입력에서 검사하고 중단 시험에서는 해당 시점까지 취득한 소유권·역순 정리·미저장을 확인한다. [호출 55 오탐과 메타데이터 누락](archive/20261217-isp-prepare_KO.md)을 재현했다. 대역에 필요한 헤더를 직접 포함하고 실제 소스와 한 번에 컴파일하여 심볼 충돌도 잡는다. ptrace 제한으로 LSan이 시작하지 못하면 미검증으로 기록하고 가능한 실행 환경에서 다시 확인한다.

### R194 · 닫힌 파일 기술자 번호 재사용

숫자 fd의 유효 기간은 close까지다. 종료 후 영상 검토가 같은 번호를 재사용한 [관측 대역](archive/20261217-isp-prepare_KO.md)에서 이전 DMA 버퍼로 오인했다. 열린 집합에서 제거하고 장치 종료 순서, 매핑 수명, 남은 fd와 최종 산출물의 유무를 함께 비교한다. 서로 다른 fd가 같은 DMA-BUF를 가리키는 경우도 장치 번호·inode로 확인한다.

### R195 · 관리자 창 시작과 SSH 인증 구분

Windows PowerShell 스크립트와 인수가 파서를 통과해도 자식 프로세스가 실행됐다는 증거는 없다. [4100 이벤트와 분리 시험](archive/20261217-isp-prepare_KO.md)에서 같은 길이의 일반 대조군이 통과했지만 로그인 창 생성은 거절됐다. 시작 여부, SSH 상태, 메모리 전달과 회수 결과를 분리한다. 비밀번호와 전체 콘솔 출력은 기록하지 않는다. Windows 정책을 유지하고 등록된 OpenSSH와 엄격한 호스트 키 검증을 사용한다.

### R196 · 삼성 DMA 힙 및 콜백 수명

[실물 재현](archive/20261217-isp-dma_KO.md)에서 현재 빌드의 실제 exporter와 일반 system_heap 구현을 구분했다. 첫 mmap 직후 생기는 추적 fd는 해당 모듈 note·현재 PID·파일 유형·O_RDWR·비상속·개수를 모두 확인한다. 프로세스 수명인 추적 파일을 강제로 닫지 않는다. ctypes 콜백은 같은 타입을 기준 측정 전에 준비한다. 번호만으로 예외 처리하지 않는다. 추가 fd·다른 PID·다른 모듈·추적 중복과 DMA inode 또는 매핑 잔류를 반드시 거절한다. 실제 오류 시 통신·처리·정리 결과 및 오류 종류와 행 번호를 따로 저장하고 원문의 자격증명을 공개하지 않는다.

### R197 · 명령 병합 시 heredoc 경계

이미 끝난 셸 명령에 Python 본문을 이어 붙이지 않는다. 첫 boot5state의 중복 구분자를 bash -n이 전송 전에 거절했다. 최종 조합에서 셸 문법 및 내부 Python compile과 실제 경로의 dry 검사를 수행한다.

### R198 · ISP 내부 크기와 실제 적용 범위

[ARM64 실행](archive/20261217-isp-arm64_KO.md)의 ecRead1에서 로그 경로의 OS 콜백이 없어 간접 호출이 실패했다. 모의 환경에서는 잠금과 복원, 출력, 할당과 해제를 함께 제공해 짝과 경계, 예상 경로를 확인한다. 실제 진단을 기록한다. TuneSetApply 내부 반환 1은 정상·1바이트 부족 모두에서 나왔고, 읽기 성공 문자열은 미등록 구역을 건너뛴 경우에도 나왔다. 대상 버전의 파일 범위와 구역 길이, ReadBytes와 SkipBytes, 최종 사용량, 보정 및 실제 출력의 근거를 구분한다. 길이 불일치 입력을 실물로 보내지 않는다.

### R199 · 모의 ARM64 포인터 수명과 범위

[api1 재현 및 정정](archive/20261217-isp-arm64_KO.md)에서 실제 길이로 파일을 복사하자 스트림 문맥 65296바이트를 덮었다. 초기화 때 넣은 ID만으로 판정하지 않는다. 주소와 길이의 반열린 구간을 산정해 기존 잘못된 예를 거부하고 분리된 배치를 확인한다. 복사 후 ID와 스트림 번호를 대조하고 실제 소비 함수 진입 때 인자를 다시 확인한다. 이전 객체 주소는 모듈을 다시 링크하면 재사용하지 않는다.

### R200 · 센서 모듈과 스트림 식별값의 출처

[상위 DICO 실행](archive/20261217-isp-arm64_KO.md)에서 모듈 ID 219를 속성 버퍼에 넣은 하위 호출과 실제 상위 호출의 인자가 달랐다. 명칭이나 초기값에 의존하지 않고 호출부, 구조체를 채우는 함수와 최종 사용 위치까지 확인한다. 모듈은 고정하고 스트림 0·1과 각 보정 배열 위치를 교차 확인한다. 커널의 CFI 진입점과 함수 본체를 구분한다. 기기 초기화에 없는 시험용 콜백이 진단을 유발하면 실제 초기화를 연결해 같은 진단 및 인접 결함을 대조한다.

긴 WSL 실행문 이력을 묶을 때 프로세스 인자가 길어 실행 전에 실패하면 한 번에 넘기는 분량을 줄인다. 이미 쓴 기록의 끝을 확인하고 이어 쓰며, 원본과 차이를 재구성해 모든 SHA256과 문법을 검사한다.

### R201 · 커널 조회와 캐시 분기

[OV5647 드라이버 연결](archive/20261217-isp-arm64_KO.md)에서 프레임워크의 여섯 조회가 모두 CIS 함수까지 분기해야 한다고 가정해 정상 게인 조회를 실패로 판정했다. 소스의 캐시 적중 조건, 초기값을 만든 코드, 실제 데이터 읽기, 최종 소비값을 연결한다. 노출 두 함수의 형식 검사와 호출, 네 게인의 캐시 적중을 구분한다. 잘못된 CFI 형식, 0인 pclk와 무효 게인 등 실제 실패도 검사한다.

### R202 · 단일 부팅의 두 바인드와 PID 1

[ISP 프로필 조립](archive/20261217-isp-integration_KO.md)에서 두 번째 bind 실패 후 첫 번째 해제까지 실패할 때 상속한 `exit 1`은 initramfs PID 1도 종료시킨다. 선택 후보와 기존 대체 구성 각각에서 롤백 실패 시 원인을 기록한 뒤 hold로 들어가야 한다. 두 바인드 성공, 각 마운트 실패, 복구 성공 및 복구 실패, 위조한 파일과 링크를 별도로 확인한다. 모의 마운트 결과를 실제 전환이나 복구 성공으로 사용하지 않는다.

### R203 · UART CRC 대역과 실제 로더 분리

[시험 부팅 기록 대조](archive/20261217-isp-integration_KO.md)에서 대역을 만드는 첫 문자열 치환이 잘못된 자리에서 새 CRC를 같은 값으로 치환했다. 이전 CRC가 정확히 한 번 존재하고 대응 후에는 0회, 새 값이 한 번임을 검사한다. 실제 후보 크기·CRC·주소 범위와 로더의 검사는 독립시킨다. 정상 입력 및 3개 CRC, 크기, 끝 주소, 잘못된 경로를 모두 대조한다.

### R204 · 절대 경로와 링크를 구분하는 패키지 입력 검사

[ISP 실물 경로](archive/20261217-isp-active_KO.md) pkg16에서 저장소 상대 경로와 resolve()의 절대 경로를 비교해 color.py를 잘못 거절했다. 검증할 경로를 작업 디렉터리부터 절대 경로로 구성하고, 그 뒤에 resolve() 결과를 비교한다. 양쪽을 먼저 resolve()하면 같은 내용의 링크를 놓친다. 원본, 동일 내용의 심볼릭 링크, 잘린 내용으로 구분을 확인한다.

### R205 · systemd 진입점과 한 단계 내려간 촬영 소유자

[ISP 실물 경로](archive/20261217-isp-active_KO.md) 최초 래퍼를 그대로 합치면 fork 후에도 PID 1의 직계 자식만 허용해 촬영 프로세스를 거절한다. 준비기 SHA256을 검증한 뒤 한 위치만 바꿔 최상위 소유자는 부모 PID 1, 촬영 자식은 그 소유자 PID만 허용한다. WSL에서 정상 두 가지와 잘못된 부모·고아·다른 자식 세 가지를 대조했다. 초기 대역이 spref와 os를 빠뜨려 NameError가 났고, 일반 파일로 printk 첫 필드만 쓰면 나머지 세 값이 사라졌다. 실제 진입부 전체를 실행하고, 읽기 4필드·쓰기 1필드를 반영한 대역과 자식 예외·신호·중복 호출을 검사한다.

### R206 · OV5647 모드의 소비 시점과 요청 종료 증거

[ISP 실물 경로](archive/20261217-isp-active_KO.md) 처음에는 모든 S_INPUT을 마친 뒤 SS1 S_FMT를 보냈다. 실물에서 is_sensor_g_ex_mode:3384(!device->cfg)가 #2585·2587·2596에 발생하고 #2616에야 모드가 정해졌다. 센서 크기 지정 직후에 SS1 S_FMT를 한 번만 호출하고, 이후의 입력과 객체 생성은 이 결과에 의존하게 해야 한다. 실패 시 다른 입력과 가동을 금지한다. 실물 로그의 2525–2691 연속 구간과 종료 상태를 보존한다. 실시간 감시의 첫 오류 뒤 추가 오류가 회수 범위를 끊을 수 있어, 무결성 검사·오류 탐지와 기록 보존을 분리한다. 원래 실패는 유지하고 과거 실패 구간의 무결성과 정리 상태를 대조한 경우에만 수정 후 독립 시험으로 넘어간다. 새 호출에서 같은 오류가 나면 즉시 중단한다.

### R207 · 반환된 프레임과 장치 정지 판정 분리

[ISP 실물 경로](archive/20261217-isp-active_KO.md) M0P DONE(0), 큐 종료와 사용자 영역 STREAMOFF 성공만으로 정상 종료로 판단할 수 없다. #2890~2891 RgbGamma WriteTable의 32개 지점 규격 불일치, #3114·3126 CINFIFO, #3145·3151 3AA 정지 실패를 원문과 함께 보존한다. 이후 같은 생산자의 문제를 추적하되 실제 장애와 무관한 일반 경고 문자열은 판정 기준으로 쓰지 않는다. 촬영을 멈춘 뒤에 발생하는 지연 오류도 포함해 센서, 3AA, ISP 및 MCSC 반환과 정리 상태를 따로 대조한다.

### R208 · N23 수동 곡선과 SIRC의 감마 표 적용 구별

[ISP 실물 경로](archive/20261217-isp-eof_KO.md) setfile의 X와 Y 배열 검증을 통과해도 프레임의 TONEMAP_MODE_CONTRAST_CURVE가 런타임 표를 바꿀 수 있다. DDK 모드 1에서 채널 입력을 넘기고 2·3에서 입력을 넘기지 않는 분기를 실제 명령어로 대조했다. 이 후보는 FAST를 사용하고 요청의 곡선 필드는 모두 0임을 SS1 QBUF에서 대조한다. 구형 라이브러리는 다른 심벌이므로 잘못된 인자 수로 호출하지 않는다. WriteTable의 원래 두 경고와 18개 표의 인덱스 32를 한 단위만 변경해도 경고가 나는지, 원래 18개 표는 통과하는지 확인한다. 실물 결과에서 같은 경고가 있으면 튜닝 미통과다. 다른 오류 탐지와 원본 기록은 그대로 유지한다.

### R209 · 연속 DMA 소유권과 매칭

[ISP 실물 경로](archive/20261217-isp-stream_KO.md) 각 요청은 SS1·31P·M0P 및 I0S의 반환과 모든 CPU 동기화 종료를 확인한 뒤 새 제어값으로 큐에 넣는다. 요청 번호와 실제 센서 프레임을 분리한다. 이전 프레임 재사용, 메타 불일치, 중간 입출력·동기화·정지 오류를 주입하고 중단 후 재제출이 없는지 확인한다. 모의 코드에 uint8_t를 선언 전 사용하거나 같은 줄에 서로 다른 조건문을 이어붙인 초판은 -Werror가 거부했다. 선언 순서와 중괄호를 수정하고 WSL 및 ARM64 모의·실제용 4개 빌드를 모두 통과시킨다.

### R210 · vb2 완료와 실제 CSI 오류를 분리

[ISP 실물 경로](archive/20261217-isp-stream_KO.md) is-video.c에서 비어 있는 비차단 DQBUF의 -EAGAIN도 오류 로그를 낸다. is-video-3aap.c와 is-video-isp.c의 poll은 정상 준비 비트도 오류로 출력한다. 신호를 직접 반환하는 is-video-sensor.c의 SS1과 is-video-mcsp.c의 M0P에 대해서만 POLLOUT과 POLLIN을 기다린다. vb2_core_poll은 완료 큐의 DONE 또는 ERROR에서 신호를 반환한다. DQBUF의 오류 플래그, 프레임 식별자 검사, 커널 로그·온도 감시를 모두 유지한다. 상위 모형의 첫 조립은 with 본문 누락으로 구문 오류가 나서 실행 전 차단했다. 중첩 exec 본문까지 포함해 실제 과거 오류와 변조·누락 및 인접 장애를 재생한다.

### R211 · 버퍼 상태와 취소 시 DMA 동기화

[ISP 실물 경로](archive/20261217-isp-stream_KO.md) SS1·M0P 준비가 P31·I0S 반환까지 보증하지 않는다. is-video.c의 QUERYBUF → vb2_querybuf에서 해당 슬롯의 QUEUED만 대기하고 DONE만 DQBUF로 보낸다. EIO·ERROR·모순·빈 상태는 중단한다. 모의 I0S 조회 오류에서 정상 완료의 8번째 DMA 동작을 강제한 검사가 실패했다. 이때 실제 필요한 동작은 아직 잠긴 M0P 메타데이터 fd 25의 READ END다. 이를 명시적으로 검사한다. 모의 프로그램의 placement는 내부 로드 공간과 구분하여 호출한다. 45건과 로그 24건, 배치 3건 통과. 실제 CSI 중첩 검출은 그대로 둔다.

### R212 · 실행 본문 보존 및 출력 전송 분리

[ISP 실물 경로](archive/20261217-isp-window_KO.md) 정규식 끝의 달러와 닫는 작은따옴표가 이어지면 JavaScript 치환 문자열에서 뒤쪽 본문을 삽입하여 Python 문법이 깨졌다. 문자열을 삽입할 때 콜백으로 원문을 반환하고, 내부 WSL 시험과 실제 COM12에 전달할 Python 문자열을 각각 역직렬화하여 SHA256이 고정된 원문과 전부 대조한다. 뷰어는 root 소유 소켓과 상대 UID를 검사한다. 격리된 펌웨어 폴더가 일반 사용자에게 보이지 않는다는 이유로 정상 서비스에 대한 접속을 차단하지 않는다. 생산자가 폴더·해시·모듈·보호를 검증한다. WSL 소켓 전송은 샌드박스 안에서 EPERM이므로 실제 WSL 로컬 IPC로 확인했다.

### R213 · 선행 입력 수명과 슬롯별 반환 확인

[ISP 실물 경로](archive/20261217-isp-window_KO.md) SS1과 P31의 다음 요청은 직전 I0S 완료에 의존할 필요가 없다. 하지만 같은 DMA-BUF는 양쪽 완료 및 CPU 접근 END 이전에 재사용할 수 없다. is-device-ischain.c의 findex 지정과 is-hw-mcscaler-v3.c의 한 번에 한 M2M 처리 조건을 지킨다. 요청·fcount·findex·fd·메모리 영역을 함께 검증한다. 정상 취소와 센서 결함을 구별하고 조기 종료는 접수량까지만 회수한다. 모의 장치 코드에 DMA와 QUERYBUF 분기를 추가할 때 기존 문자열이 중복되어 치환 검사가 중단됐다. 함수 안의 다음 검사까지 포함해 유일성을 확인하고, 타입 및 선언 순서를 수정한 뒤 양쪽 -Werror 빌드를 통과했다. 회귀 45건과 세 슬롯 24건, 모의 로그 36·배치 3·IRQ 17건을 확인했다.

### R214 · C 배열과 호출자 슬롯 수 일치

[ISP 실물 경로](archive/20261217-isp-window_KO.md) 실물 수신기와 Python 래퍼의 세대가 섞이면 C가 요구하는 배열 길이가 호출자보다 클 수 있다. 새 API e850_preview_depth를 읽어 실제 배열 길이와 일치해야 한다. 기존 1개 슬롯의 진입점은 그대로 둔다. WSL 모의에서 유효 색 제어 객체를 초기화하기 전 확인해 NameError가 발생했던 시험을 수정하고 0·1·2·3·5의 불일치가 모두 할당 직후 생성자 진입 전에 거부되는지 검증했다.

### R215 · Tk와 별도 X11 연결의 판독을 동기화

[ISP 실물 경로](archive/20261217-isp-window_KO.md) 화면 24번째 표본의 assert가 실제 앱을 닫아 불필요하게 센서 흐름이 중단됐다. update_idletasks 후 Tk 연결의 동기 질의를 끝내고 별도 XGetImage로 읽는다. 좌표는 저장하지 않는다. 픽셀 불일치는 실제와 예상 자료를 보존하고 종료 후 표시 판정에 반영한다. 커널과 열 보호는 즉시 유지한다. 비카메라 X11 시험 패턴 끝 2개가 8비트 범위를 넘은 ValueError는 67개 전부의 크기·범위를 먼저 계산해 방지한다. 수정 후 실제 X11에서 67개와 5개 표본 모두 통과했다.

### R216 · 중단 뒤에도 원인과 시각을 보존하고 결과를 분리

[ISP 실물 경로](archive/20261217-isp-live_KO.md) `fdfe77b`에서는 원인 seq 9059 이후 중단 처리 중 9103·9123·9124 오류가 뒤따랐다. 최초 오류 및 연쇄 예외를 함께 보존하고 시각·일부 쌍 보존을 종료 검사 성공에 종속시키지 않는다. 대상이 예외를 기록만 하면 `ExecMainStatus=0`이 나올 수 있다. 실패 반환과 수신·표시·복귀 증거를 각각 검사한다. 출력 상한은 단일 요청 수에서 초기 3개를 빼고, 영상이 없는 결과에는 정상 영상 통계를 실행하지 않는다. 마지막 kmsg는 `DEVICE` 등 부속 행을 포함하므로 레코드 헤더 단위로 분해하고 전체 바이트와 번호 연속성을 확인한다. 실제 #42 단일 행 끝과 #43 복수 행 끝의 회귀 및 seq 0~9226 대조 완료. 다음 실험 전 예외 경로 및 상한 모의를 포함한다.

### R217 · MCS0 동시 상태와 실제 프레임 실패 분리

[ISP 실물 경로](archive/20261217-isp-live_KO.md) is-hw-mcscaler-v3.c 107의 0x3은 같은 IRQ 처리 중 FS와 FE 비트가 모두 설정된 상태다. 각각의 처리 분기가 있고 별도 overflow 분기와 구별된다. interface/is-interface-ischain.c 706~718의 정상 경로만 DONE을 남긴다. 확인한 모듈 쌍, 4슬롯, I0S 동시 1건, 정확한 MCS0 메시지인 경우에만 결과를 보류하고 그 요청의 정상 DONE과 C에서 검증된 DQ의 슬롯·요청·프레임을 대조한 뒤 전달한다. 종료 시 마지막 FS·FE·DMA와 C 반환도 대조한다. 기록 보존과 온도 보호는 유지한다. #41/42의 384개 일치, #43의 193번 실제 DQ 없음, 가상 일치·불일치·다른 비트·중복·NDONE·공백·시간 초과·닫기 및 비활성 경로 검증. R216은 코드의 실제 반환 분기 2개, 표시 상한과 오판 6개, 보존 순서 검증을 추가했다.

### R218 · X11 가림과 프레임 불일치 구분

[ISP 실물 경로](archive/20261217-isp-live_KO.md) XGetImage에서 가려진 영역은 실제 앱 입력과 다를 수 있다. #43~44의 309픽셀 차이를 단색화 예외로 허용하지 않는다. 800×600 데스크톱에서 같은 창으로 카메라 없이 재현하고 XTranslateCoordinates로 다른 최상위 창이 그 위치를 덮는지 확인했다. 표시 위치를 바꾸고 전체 바이트 비교를 그대로 유지한다.

### R219 · 실행 이력의 원문과 차분 입력 구별

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 원문 이름과 제목의 쌍을 차분 함수에 전달해 bb280dd에서 비어 있는 diff가 생겼다. 실물 실행 전에 원문을 복구했다. 이력 묶음은 두 항목의 배열과 실제 원문을 확인한 뒤 작성한다. 빈 diff와 undefined를 거부하고 전체 bash 개수, 개별 SHA256과 구문을 확인한다. CPIO 검사 시 경로 끝 문자를 추정하지 말고 실제 대입문과 bind 개수를 검사한다.

### R220 · COM12 외부 프로세스 시간 초과와 보드 실행 결과를 분리

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 현재 실험 호출부에서 TimeoutExpired가 발생하면 완결된 stdout 줄만 보존하고 rc 124 및 WINDOWS_TRANSPORT:TimeoutExpired로 표시한다. 실행 인수와 잘린 마지막 STEP, 자격증명을 출력하지 않는다. 종전 고정 해시 체인과 제한 시간은 유지한다. 직전 작업 ID의 systemd 상태와 로그를 독립 조회한다. 재실행하거나 성공을 가정하지 않는다. 정상 전송과 시간 초과 대역에서 실제 preflight.parse 및 helper 복원, 비밀 인수 제외를 확인한다.

### R221 · 등록된 SSH 포트로 상태 조회

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 진단에서 일반 SSH 포트 22를 가정해 ssh -G 결과 검사에서 멈췄다. 실제 설치기와 Open-E850.ps1은 등록된 VPN 대상의 2222만 사용한다. 같은 설정 파일, 단일 대상, StrictHostKeyChecking과 BatchMode를 유지하고 양쪽 소스와 실제 유효 설정을 대조한다. 가상 2222와 22 불일치로 회귀 확인. 이 오류 이전의 연결 실패는 원래 정상 설정으로 실행된 독립 관찰이다.

### R222 · 새 ISP 서비스의 첫 부팅 이력에 포함된 Default

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 오프라인에서 실제 Monitor.attach를 호출하자 두 커널 시작 기록의 162번 iommu: Default domain type: Translated가 fault 부분 문자열로 탐지됐다. drivers/iommu/iommu.c의 기본 변환 모드 안내다. 이번 실물 시험은 이전 기록을 검토한 커서로 시작해 이 결함이 드러나지 않았다. 단어 Default 안의 fault만 제외하고 같은 줄의 별개 fault, violation과 IOMMU_PAGE_FAULT·TranslationFault 등은 검출한다. 개별 메시지를 삭제하지 않는다. 실물 2021개 행 중첩, 손상과 단절, 오류 동반 시 중단까지 회귀한다. 종전 실제 패닉과 독립된 문제다.

### R223 · C 소스 패치의 문맥 공백 검사

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 탭 들여쓰기를 가진 문맥 행은 git diff --check에서 공백 다음 탭으로 보인다. 검사 설정을 유지하고 기존 카메라 패치와 같은 문맥 0 형식을 사용한다. 원문 SHA256과 변경 후 SHA256을 고정하고 git apply --unidiff-zero --check 및 patch --fuzz=0으로 이미 빌드한 소스와 일치하는지 확인한다. 두 번 나타나는 같은 원문에서 첫 대입은 보존한다.

### R224 · 재시작 조건의 실제 호출 분기 검증

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 기존 재부팅 호출기에서 check 분기의 명시적인 조건문을 찾는다. 로컬 변수만 사용한 초안은 명령 생성 전 거부됐다. 이 조건문을 원래 형태로 유지하고 호출기 원문·해시를 대조한다. 실제 함수에서 check로 배치만, restart로 정상 재시작 하나만, 부팅 식별·권한·입력·활동·커널·마감 조건 오류에서 재시작 0회임을 호스트에서 검증한다.

### R225 · 첫 CSI 열기 전과 이미 사용한 IRQ의 준비 조건

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 449537a 이후 실제 시험 부팅에서 자동 서비스는 기동했지만 카메라를 열기 전 idle_routes → irq_state → value가 FileNotFoundError로 멈췄다. #46을 포함한 같은 부팅 내 재사용 결과는 새 부팅의 첫 open을 보증하지 못한다. DT·GIC 소유자, /proc/irq 실제 생성 시점, 초기/종료 마스크와 effective_affinity를 나누어 확인한다. 없는 파일을 허용하는 것으로 끝내지 않고, 등록 직후와 스트림 전의 정책 적용과 검증, 실제 반환까지 확인해야 한다. 임의의 IRQ 번호, 동작 중인 타 소유자, 준비되지 않은 HW, 읽기·쓰기 실패는 통과시키지 않는다.

### R225 확인 · CSI가 등록될 때만 경로 설정

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 실제 비어 있는 IRQ 139를 구 버전에 재생해 같은 누락을 확인했다. is_sensor_front_start의 CSI s_stream이 성공해야 csi_request_irq와 register_irq_proc가 끝난다. Linux의 초기 설정 단계가 끝나기 전에 사용자 공간에서 CSI별 affinity를 미리 쓸 수 없다. 서비스가 첫 await_frame의 커널 검사에서 실제 CSI 소유자, 초기 마스크, hint와 유효 CPU를 확인한 뒤 CPU 4를 지정한다. 첫 프레임 전달 전에 실제 경로가 준비되지 않으면 거부한다. 부모는 자식이 실패해도 이미 설정한 IRQ를 복원한다. 두 번째 실행부터 원래의 등록된 IRQ 경로를 사용한다. 실측 로그로 구 구현 실패 및 수정 후 cold/hot 정상과 14개 반례를 모의 검증했다.

### R226 · R172 임시 점검 수명과 전송 단위 분리

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 직전 점검의 FileNotFoundError로 failed 상태가 남았고 다음 검사에서 systemctl is-system-running이 비정상으로 종료했다. 검사기는 이 부팅의 두 일회성 유닛 전체, 스크립트 SHA, Transient·Result·종료 코드, 종료 줄과 원인, 촬영 미진입을 확인하고 원문을 별도 저장한 뒤 해당 두 유닛만 reset-failed한다. 후속 systemd-run은 --collect와 전용 파일로 완료를 확인한다. 다른 실패, 누락, 해시 변동, 카메라 진입은 금지한다. 전달 인자의 축약은 systemd-run을 만드는 줄에만 적용한다. 넓은 치환으로 포함한 Python의 --property까지 변형된 모의를 SHA 대조로 차단했고 실제 전송 진입 전 길이와 해시를 재검사했다.

### R227 · 한 배치의 같은 이름 heredoc 경계

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 원문 회수용 WSL 블록의 첫 PY 시작과 마지막 PY 종료를 합쳐 읽는 검사가 실제 셸에 없는 괄호 오류를 만들었다. 같은 구분자도 각 시작에서 다음 종료 행까지만 Python으로 컴파일하고 전체 배치는 bash -n과 SHA256 대조를 유지한다. 실제 2개 Python 구간 및 기존 보관 블록 전체를 다시 검증했다. 보드 명령은 수정 전 호출되지 않았다.

### R228 · 복합 셸의 ACM 실패와 원문 분리

[ISP 실물 경로](archive/20261217-isp-default_KO.md) e4cd1d867c9a에서 ACM 단계 5가 종료 1을 냈는데 set -e와 명령 치환의 결합으로 표준 결과를 표시하기 전에 종료했다. WSL의 0600 JSON으로 복구했다. 이전 내장 Python은 추출해 컴파일되므로 구문 오류로 단정하지 않는다. 이후 상태와 표준 출력을 먼저 보존한 후 오류를 반환한다. 커널 로그는 파일로 옮긴 뒤 SHA를 확인해 실행하고 기존 파일을 덮어쓰지 않는다.

### R229 · 순환 버퍼 사후 회수와 실시간 연속 감시

[ISP 실물 경로](archive/20261217-isp-default_KO.md) 초기 비연속 EPIPE가 항상 출력 길이 0에서 온다는 가정이 17바이트 뒤 실패했다. 커널 printk.c devkmsg_read는 이미 교체된 기록 요청에 EPIPE를 반환하고 현재 읽을 수 있는 순번으로 이동한다. 사후 분석 수집에 한해 원본을 자르지 않고 EPIPE 오프셋도 남긴다. 실제 감시의 누락 차단은 그대로 두며, 보관본과 바이트가 겹쳐 끊김 없이 이어진 구간만 판정에 사용한다. 이전 17바이트와 EPIPE의 모의 입력을 회귀 검사한다.

### R230 · PHY 기동 소유권과 이미 올라온 wlan0

[ISP 실물 경로](archive/20261217-isp-vblank_KO.md) networkd가 장치 등록 직후 주소 프로필을 적용하면서 기동기 자체의 준비 검사와 겹쳤다. 3회 온도 준비 중 1회만 기록되고 실제 WLBT 기동과 겹친 dwmmc0 IRQ 대기가 유효 구간 밖에서 판정됐다. 앞으로는 링크 UP 요청 주체를 명확히 하고 준비·IRQ 대기·저장 진행·PHY 응답을 함께 검증한다. 현재 부팅은 원문과 SHA가 일치하는 초기 이력 및 단발 이벤트, 무결한 전체 기록과 실제 직접 읽기를 요구한다. 다른 이벤트, 재발, CRC·I/O 오류, 온도 초과를 허용하지 않는다.

### R231 · 재현 입력의 고유 집합과 전이 의존성

실물 dpkg 목록과 전용 디렉터리 추출 목록을 이름·버전·아키텍처로 결합한다. 중복 2개가 있는 375+4개 사례에서 고유 deb가 377개인지 검사한다. 헤더 가드로 내용 일부가 제외돼도 전처리기는 include 대상을 열어야 한다. ExynosCameraConfig.h 누락은 실패로 유지하고 원 출처의 고정 헤더로 실제 ARM64 링크와 산출물 15개 비교를 완료한다. 파일 크기가 같은 변조, 초과 길이, 누락, 심볼릭 링크와 상위 경로 이탈을 거부한다.

### R232 · 실행 경로와 설치 파일의 대응

파일 목록과 해시가 맞아도 서비스가 호출하는 파일이 없을 수 있다. 새 묶음을 발행하기 전에 실제 배치 트리의 Exec 실행 경로와 앱 진입점을 검사한다. 이전 2038bea3…에서 빠진 HDMI 시작기와 입력이 다른 링크가 거부되고, 보완한 1f7ef982…에서 서비스·소켓 16개와 아이콘의 프로젝트 경로가 연결되어야 한다. 활성화 조건, 런타임 생성 파일, 모듈과 펌웨어, 서비스 기동과 화면은 따로 확인한다. 빌드 도구 설정 파일을 치환할 때 공백 수를 임의로 가정하지 말고 원본 버전과 치환 결과 해시를 함께 대조한다.

### R233 · 동적 압축을 사용하는 고정 도구

같은 Gitiles 커밋을 다시 요청하면 gzip의 크기와 해시가 달라질 수 있다. 해시를 무시하거나 새 응답을 곧바로 정답으로 대체하지 않는다. 이력의 정상 아카이브와 대조하여 모든 경로·종류·권한·길이·파일 해시 또는 심볼릭 링크 목적지를 정렬한 명세가 같을 때만 추출한다. 절대 경로, 이탈, 중복, 특수 파일과 내용 변조를 거부한다. 실행 전에 고정 버전까지 확인한다. E850의 r450784e 두 응답은 항목 6,686개의 명세가 일치했다.

### R234 · UART 재생 범위와 실제 RAM 도구

과거 로그의 제어기 기록과 실제 UART 수신 문자를 구분한다. 새 부팅의 배너와 카운트다운을 하나씩 확인하고 다른 버전, 중복, 로그인, 커널 진입, 혼합된 제어기 문구에서는 송신하지 않는다. 원본 로그를 유지한다. PowerShell이 대상 셸의 변수를 먼저 확장하거나 JavaScript 치환이 `$'` 뒤 문자열을 삽입하지 않도록 리터럴과 함수 치환을 쓴다. 호스트의 xxd 옵션을 RAM BusyBox에도 가정하지 않는다. 실물과 같은 ARM64 BusyBox의 uudecode 입력, 셸 구문과 실제 수신한 파일의 SHA-256을 확인한다.

### R235 · 가상 직렬 포트의 대용량 수신

COM12가 열리고 부트 콘솔이 응답해도 대용량 바이너리의 완전 수신이 보장되지 않는다. 4 MiB 연속 송신에서 타임아웃 및 종료 표지가 섞인 짧은 수신이 발생했다. 요청당 128 KiB로 송신을 제한하고 정확히 32회 받은 뒤 해당 블록 종료 표지와 보드 SHA-256을 대조한다. 파일에 쓰고 다시 읽어서 같은 해시가 확인된 경우에만 다음 블록을 승인한다. 최종 표지·길이·소유권·파일시스템·부팅 원본을 모두 확인하기 전에는 완료 파일을 만들지 않는다. 검증되지 않은 부분 파일을 이어 쓰거나 자동으로 재시도하지 않는다. 크기 불일치, 심볼릭 링크, 잘못된 superblock을 거부하는 검사를 유지한다.

### R236 · 진행 표시와 실제 종료 판정

개별 `Unpacking`, `Configuring` 메시지 수는 선행 패키지·반복 설정 탓에 dpkg의 패키지 수와 다르다. 이전 빌드의 C 컴파일 수는 링크와 ABI 검사를 포함하지 않는다. 실측 바이트, 개별 처리 중인 항목과 종료 코드를 구분한다. 파일 최종 이름과 길이, 빌드 성공과 ABI 대조, dpkg-query 전체 버전·아키텍처 일치와 dpkg --audit 출력 없음 등 실제 완료 조건을 우선한다. 기존 표시창의 백분율만으로 성공이나 정지를 판단하지 않는다.

### R237 · 종료 명령 뒤의 직렬 포트 소멸

명령 이전의 전송 실패, 종료 요청 송신 이후의 장치 제거와 실제 전원 종료를 구분한다. `SerialPort.Close`의 예외와 호스트 종료 코드는 그대로 남긴다. 송신 흔적과 독립 UART의 `Power down` 및 Exynos 전원 콜백 진입, ACM 장치 소멸을 대조한다. 콜백 전의 단절, 장치 재등장, 커널 오류나 상태 불일치에서는 종료 성공으로 가정하거나 자동 재시도하지 않는다. 보조 CPU의 종료 시점에 벤더 debug-snapshot이 출력한 스택은 원본을 보존하고 생산자와 콜백 및 커널 오류 유무로 판정한다. 연결 로그 최종 수정 시각만으로 현재 상태를 판정하지 않는다. 열린 파일의 마지막 이벤트·실제 뷰어·소켓을 함께 확인한다.

### R238 · 커널 패치의 파일 모드와 배포 빌드의 식별자

후속 소스를 별도 디렉터리에서 비교할 때는 원본 인덱스의 경로와 실행 비트를 보존한다. WLAN C 파일 두 개의 100755가 임시 비교본에서 100644로 표시되어 적용 경고가 발생했다. 패치의 모드 필드 두 개만 고쳐 깨끗한 별도 인덱스에서 진단 출력 없이 같은 트리가 만들어짐을 확인했다. 빌드가 바뀌면 GNU build-id, 모듈 길이와 해시도 바뀔 수 있다. 원본 심벌 전체와 모듈별 가져온 심벌 CRC·의존성·vermagic을 검증한 결과로만 운용 서비스의 기대값을 갱신한다. DTB와 initramfs 길이도 새 파일에서 산출한다.

### R239 · 크기가 0인 파일과 없는 파일 구분

초기 RAM 목록에서 길이만으로 일반 파일을 추리면 0바이트 `modules.devname`이 누락된다. CPIO의 파일 종류와 경로, 길이, 소유권, 모드, 내용을 구분한다. 기존 파일과 새로 조립한 압축본을 모두 역변환해 경로 집합을 대조한다. 빈 파일도 SHA-256으로 확인하며 값이 없거나 두 번 이상 나타나는 코드 고정값 치환은 거부한다. 검증용 코드도 실제 검사 함수의 `ValueError`를 확인한다.

### R240 · 빌드 진행과 출력 수신의 독립성

PC 명령이 143으로 끝났는데 ARM64 격리 컨테이너와 dpkg가 계속 동작했다. 수신 중단을 설치 실패나 성공으로 판정하지 않는다. 빌드별로 읽기 전용 입력의 절대 경로와 컨테이너 ID를 대조하고, 아직 출력 전인 경우에만 같은 실행에 표준 입력과 신호 전달 없이 다시 연결한다. 다른 컨테이너에는 접근하지 않는다. 기존 파일은 덮지 않는다. 완료 표지, 패키지 검증, 아카이브 경로·개인정보·필수 항목을 모두 확인한다. 일부만 받은 tar를 이어 붙이지 않는다.

### R241 · 설치물의 실행 경로와 장치별 상태

Debian의 패키지 목록만으로는 수동 배치한 Mali 사용자 라이브러리를 복원할 수 없다. rootfs의 활성 서비스·모듈·펌웨어 외에 사설 라이브러리 경로와 symlink도 기존 기능 시험의 로드 경로와 대조한다. 과거 `deb_file`은 경로 앞에 `./`를 스스로 붙이므로 인수는 `usr/...` 형태여야 한다. Arm 원본의 다른 보드용 부팅 스크립트는 사용하지 않는다. 원본이 없으면 사용자 공간 OpenCL 미포함을 표시한다. 최초 로그인 정보는 설치본별로 만들고, 암호·VPN 키·기존 UUID·호스트 키는 이식하지 않는다. 시스템과 모듈 검사에 쓰는 권한·소유권은 실제 이미지 안에서 다시 읽어 확인한다.

### R242 · fakeroot의 소유권·ACL과 Linux capability

호스트 샌드박스의 UID 매핑에서 tar가 소유권 변경 시 EINVAL, 일반 WSL에서도 빈 ACL 복원에 EOPNOTSUPP를 냈다. fakeroot에서는 실제 chown을 시도하지 않고 가상 UID·GID를 기록한다. GNU tar에서 무조건 ACL 복원을 요청하지 않는다. 먼저 전체 PAX를 검사해 시간·경로·크기와 승인한 ping의 CAP_NET_RAW 외 권한 항목이 하나라도 있으면 중단한다. 유일한 xattr를 가상 파일에 정확히 복원하고 debugfs로 이미지 안의 20 B를 전부 대조한다. 확장 속성을 포기하거나 모든 파일을 root:root로 바꿔 통과시키지 않는다. 디렉터리·sudo·shadow·홈의 권한 및 실제 소유자도 확인한다. 오류가 대량 발생하면 작업 경로와 프로세스의 인수를 확인해 실패한 임시 추출만 끝낸다.

### R243 · 필수 값 누락과 실제 파일 불일치

새 기기의 빈 /etc/machine-id에 대한 일반 비교의 기대 모드가 None이라 0644도 실패로 판정했다. 검사 항목을 만들 때 모드가 정수인지 확인하고 shadow만 별도 소유자 규칙으로 검사한다. 일반 권한·내용·링크 불일치는 읽기 전용 검사에서 함께 수집하고, 하나라도 다르면 배포 폴더로 내보내지 않는다. 미완료 자료를 비공개로 분리해 보존한다. 긴 정규식을 다른 언어의 문자열 치환으로 옮길 때는 달러 기호와 작은따옴표가 치환 메타문자로 해석되지 않도록 슬라이스 또는 콜백을 사용한다. 진입점 구문과 함수 중복 여부를 확인한다.

### R244 · 읽기 도구의 현재 프로필과 생성기 검증 범위

이전 U-Boot 읽기 코드는 과거 PC 전용 기준표와 초기 부팅 파일명을 사용한다. 새 이미지에서는 빌드 정보·SHA-256을 검증하고 16 MiB 단위의 상대 LBA·CRC32를 U-Boot 접근 전에 계산한다. `--image-dir`만으로는 포트를 열지 않는다. 실제 읽기에는 지정한 FTDI 장치와 현장의 U-Boot 프롬프트, DRAM·LMB 및 p24 판정이 모두 필요하다. 이전의 잘못된 0:24 조회와 실제 192개 응답을 재생하고 새 0:18 목록의 정상·누락·오류를 모의 입력으로 확인한다.

호스트에서 systemd-analyze가 성공해도 응용 프로그램 경로의 파일이 있다는 증거로 삼지 않는다. debugfs rdump 목적지의 같은 이름 디렉터리를 미리 만들면 하위 파일을 건너뛸 수 있다. 별도 디렉터리로 추출하고 UID 처리 진단을 확인한 후 배포 목록의 경로·내용·링크와 대조한다. 활성화 여부와 실기기 검증은 별도로 판정한다.

### R245 · 과거 실행 기록의 장치 고유값과 공개본

과거 Fastboot 명령줄과 단일 보드 전용 컨트롤러의 고정 식별자가 문서·코드에 남아 있었다. 원본을 먼저 권한이 제한된 개인 폴더에 바이트 단위로 보존한다. 공개 문서에는 대체 문자열을 사용하고 새 설치에서는 실습자가 현재 대상으로 확인한 값만 쓴다. 기존 보드 전용 보관 코드는 공개본에서 환경 입력의 해시를 원래 대상과 대조한 뒤에만 기존 검사로 넘어간다. 임의의 단일 장치 자동 선택이나 여러 장치 허용으로 차단 조건을 완화하지 않는다.

누락·다른 값·끝 공백과 기존 값, 모의 장치 목록 일치·불일치를 실제 포트와 분리해 시험한다. 장치 확인 전에 포트를 열거나 외부 명령을 실행할 수 없어야 한다. 기존 이력과 현재 공개 트리를 구분해 검사하고 링크 이동 시 코드 블록과 인라인 코드를 제외해 상대 경로와 제목 앵커를 점검한다.

### R246 · 배포 파일을 실제로 여는 계정의 권한

생성기가 정한 모드와 이미지의 모드가 같아도 일반 사용자에게 접근권이 없을 수 있다. Xfce 아이콘을 따라가서 로더와 서비스를 실행하는 계정을 구분한다. 호스트의 조립 계정으로 파일을 열 수 있는지만 검사하면 root 소유의 배포 파일에서 생기는 오류를 놓친다.

공통 catalog 단계에서 사용자 파일 12개의 0644와 상위 디렉터리의 0755, 촬영용 isp.so와 세 펌웨어의 0600 및 전용 디렉터리 0700을 검사한다. ext4를 읽을 때도 실제 종류·모드·소유자와 /부터의 접근 경로 및 ACL을 대조한다. 기존 0600 표시 라이브러리, 누락·링크 대체·상위 경로 차단·보호 파일 공개를 거부해야 한다. 호스트의 ARM64 변환 시험과 실물 촬영은 별도로 판정한다.

### R247 · ARM64 표시 변환 시험의 기준 바이트

일반 계정의 읽기, 동적 로드, RGB 출력 비교를 분리한다. 인라인 시험을 다른 언어의 문자열에 넣으면 PPM 헤더의 LF가 역슬래시와 n 두 문자로 바뀔 수 있다. 예상 헤더는 16진수 `50 36 0a 36 34 30 20 34 38 30 0a 32 35 35 0a`이다. 헤더와 전체 RGB 길이 및 색을 비교하고 1바이트 짧은 입력을 거부하는지 확인한다. 재현 예시를 감싸는 here-document의 끝 표식은 본문에 없는 별도 문자열로 선택하고 셸과 내부 Python 양쪽을 검사한다.
