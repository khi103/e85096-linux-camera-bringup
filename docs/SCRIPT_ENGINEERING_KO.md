# E850-96 스크립트 작성 및 회귀 방지 표준 (필수)

기준: 2026-12-10 KST. 사용자 요청으로 기존 실험에서 발생한 자동화 오류를 다음 작성 작업의 필수 입력으로 지정한다. 이 문서는 AGENTS.md와 함께 적용하는 작업 규칙이며, 신규 실험 또는 수정 스크립트를 작성하기 **전**에 읽고 검증해야 한다. 실험 기록만 추가하고 다음 코드에서 누락하는 방식은 금지한다. 이전 성공 결과와 복구 경로를 유지하며, 현재 상태 및 다음 실행은 HANDOFF_KO.md를 우선한다.

## 1. 작성 전 필수 절차

1. 실제 main HEAD, AGENTS.md, HANDOFF_KO.md, 이 문서, 관련 EXPERIMENT_LOG 항목을 읽는다. 현재 보드 상태, 마지막 실제 PASS, 현재 후보와 기존 복구 이미지의 정확한 식별정보를 확인한다. 이전 대화 기억이나 오래된 스크립트의 이름만으로 판단하지 않는다.
2. 해당 기능에 이미 성공한 명령, parser, build/transfer/boot helper 및 수정 패치를 찾고 정확한 소스와 SHA256을 확인한다. 원본을 바탕으로 변경 범위를 제한한다. 이전 수정이 최신 실행 경로에 **실제로 연결되는지** 확인한다.
3. 새 진입점부터 host(), helper 로더, wrapper, closure, 동적 import/exec, target payload, PowerShell, sudo/UART child의 재진입까지 호출 관계를 추적한다. 어느 전역, 함수, 상수, 경로, 모듈 객체가 실제로 사용되는지 확인한다. 단순히 새 함수를 정의하거나 import했다고 수정 적용으로 간주하지 않는다. 환경에 따른 모든 분기와 실행 순서를 검토한다.
4. 실제 관측된 실패를 아래 회귀 목록에 대조한다. 수정 영역 및 영향을 받는 후속 분기의 정상/오류 입력을 테스트한다. 접근할 수 없는 실제 소스, 장비, 환경은 명시한다. 누락된 원본을 임의로 재구성하거나 실행하지 않은 시험을 PASS로 기록하지 않는다.
5. 검증 완료 후에만 사용자에게 다음 실행을 전달한다. 예측 가능한 동일 원인 STOP을 사용자 반복 실행으로 확인하는 방식을 금지한다. 실제 위험을 검증할 수 없는 단계는 HOLD하고 필요한 최소 조건을 설명한다.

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

R01~R15의 세부 증거 및 수정 이력은 EXPERIMENT_LOG.md의 해당 STEP 항목을 참조한다. 이 목록은 모든 오류의 전수 목록이 아니다. 새 오류가 확인되면 원인, 수정 위치, 재발 검사, 실제 검증 수준을 추가하고 기존 항목을 삭제하지 않는다. hardware/firmware 실제 결함과 assistant의 작성/통합/검사 오류를 분리한다.

### R04 recurrence: 2026-12-11 long bootargs command

Actual camera lifecycle trial UART stopped during a long setenv bootargs echo after all three boot file loads/CRCs succeeded. Seven raw NULs in the UART log, truncated command, no prompt, no FDT change or booti established. Do not assume transport root cause or accept a partial echo. Operator subsequently confirmed U-Boot version and exact nine LMB reservations. For this interrupted pre-FDT state recheck all three original RAM CRCs, exact complete nonoverlapping reservations and unchanged non-bootargs env/MMC. Unlike an already-resized FDT resume, raw DTB CRC must still match. Split the known intended bootargs into short volatile scratch values (individual piece <=57 chars), read each back exactly; reconstruct and compare the complete string via short U-Boot variable-expansion tests, then existing FDT setup, short exact FDT-args comparison and verified PSCI map. New comparison/setenv commands <=150 ASCII bytes; raw UART logging and exact full echo/prompt retained. Never repeat long literal setenv or long bootargs property dump, reload already reserved bytes, reset, saveenv, or bypass verification. Preserve previous prepared payload and exact postboot program. Parent and sudo UART worker must use new resume path rather than inherited reboot worker. Actual truncated echo, operator layout and 15 negative mock/parser/package cases locally tested; actual serial timing/U-Boot semantics/WSL/PowerShell and target resume still NOT RUN. Shutdown warning SMP failed to stop secondary CPUs 0-1 also recorded separately; not resolved by transport change.

### R14 camera probe publication / automatic userspace open (2026-12-11)

Actual same-session R04 resume passed RAM CRC, short bootargs/FDT, CPU8 native Debian, TMU and candidate transfer. The lifecycle trial now stopped during FIMC-IS provider insmod, kernel seq1632 vendor [BUG] is_group_close:1900(group->instance >= IS_STREAM_COUNT). Monitor correctly stopped; provider insmod completion RC and post-stop state unknown. Do not conflate this with transport or R13 compile failures. Actual archived sensor probe registers leader/VC video nodes before group/subdevice/DMA initialization and sets IS_SENSOR_PROBE only at end; group probe resets instance/id and state; actual automatic node open/close interleaves with node registration, and early ischain open/close also precedes core is_probe:end. Exact interleaving is not instrumented. Review both core and sensor readiness and the actual file-open call graph before releasing nodes; not just MCS close or stream-off. Proposed internal release/acquire core-ready flag and existing IS_SENSOR_PROBE publish/check with barriers, common is_resource_open gate before resource mutation, direct sensor-open guard, propagate failed group probe. No struct ABI change, no suppressing udev, no removal of BUG checks or broad fault allowlist. Early open may return -EAGAIN; post-ready explicit QUERYCAP and real capture/cleanup required. Actual source replay of prior six source hashes, new three file transforms, entire C lexical/GCC preprocessed-mode checks, compiled actual resource-open function mock reproducing old premature access and 9 new assertions, 5 negative hash/input cases PASS. Actual ARM64 and concurrent kernel operation NOT RUN. Preserve previous full module/source/patch before incremental same-workspace build, keep previous compact/ready unchanged; check ABI after build. No runtime retry or live unload. New runtime must independently prove core/sensor readiness, no [BUG] and clean repeated capture. Prior R12 stop/ownership repair remains untested.

### R15 actual multi-plane format contract (2026-12-11)

R14 trial actually passed provider/CIS insmod, core readiness seq1484, sensor1 readiness seq1522 and QUERYCAP; no vendor BUG or standard CPU warning in contiguous seq0..1623. Chip ID0x5647. Finite application then stopped BEFORE STREAMON/QBUF because assistant assumed VC0 nplanes=1. Actual both leader and VC0 REQBUFS/QUERYBUF return 4 buffers, 2 planes [384000,51200]. Exact STEP48 is-video.c SBGGR10 entry uses 1 + NUM_OF_META_PLANE. Distinguish frame/metadata plane count, advertised lengths, mapped allocation lengths and actual pixel data. Fix the capture program, not the kernel format or warning gates. Validate exactly both two-plane geometries, four buffers, distinct valid DMABUF fds, both 2x mappings (768000 and 102400 B), metadata bounds, keep plane0 only as RAW, original paired drain/stream-off/format/kmsg guards. Prior mock assumed a single-plane VC and failed to represent actual driver; future fixtures must reproduce the recorded negotiation and source-defined meta plane before testing capture loops. Actual prior failure and original real RAW replay; old guard fails, two corrected mock cycles pass, 36 negative cases incl geometry, metadata, fd, flags, close, hash/state, new PM/clock/queue errors and local actual chunk/unpack roundtrip. Same-boot resume only if actual previous log prefix, stage identity, all modules Live, no open/blocked camera tasks, driver binding and runtime-suspended sensor verified. No repeat querycap open, reboot, reload or kernel rebuild. Retain old actual PM suspend log -22/submodule NULL and already clk on (later close/suspend logged 0 and counters 0); reject recurrence in new records, not claim clock/power fully fixed. Actual WSL retained tar source and live sysfs/UART/ACM/driver/scene tests NOT RUN here. No assertion of functional capture yet.

## 4. 작성 및 전달 전 필수 검증 게이트

아래는 적용 대상인 모든 새 코드/통합 변경에 대한 필수 체크리스트다. 적용되지 않는 항목은 N/A의 근거를, 실제 실행 환경 부재로 수행하지 못한 항목은 NOT RUN/BLOCKED의 근거를 남긴다. 무조건적인 일괄 PASS를 금지한다.

- [ ] 최신 HEAD 및 실제 checkpoint 일치, 마지막 실제 결과와 다음 미완료 gate 확인.
- [ ] 원본/기존 성공 artifact/수정본의 SHA256, 크기 및 source anchor 확인. 정확한 변경분과 영향을 받는 호출 경로 비교. 기존 수정 누락, 오래된 전역/경로/날짜/이름/marker 혼입 검사.
- [ ] 적용되는 R01~R15 및 신규 회귀 항목 검사. 실제 이전 로그로 parser 재현, 정상 입력이 통과하고 결함 입력은 기대 단계에서 STOP. 누락/손상/잘못된 state, 중복/잘림, nonzero RC, timeout, 실제 kernel fault, parent/worker 재진입을 검증.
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
