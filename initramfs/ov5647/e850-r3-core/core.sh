#!/bin/busybox sh
# E850 early core initialization before MMC. Requires e850.core_test=1.
set -eu
BB=/bin/busybox
D=/e850-r3-core/modules
L=/e850-r3-core-runtime
say(){ echo "E850_CORE $*"; printf '<6>E850_CORE %s\n' "$*" > /dev/kmsg; }
fail(){ say "STOP $*"; exit 1; }
trap 'rc=$?; if [ "$rc" -ne 0 ]; then say "STOP rc=$rc"; fi' EXIT
[ "$(id -u)" = 0 ] && [ "$(uname -r)" = '5.10.157-debian-r3-g3b6b9ca51034-dirty' ] || fail identity
[ "$(cat /proc/1/comm)" = busybox ] || fail pid1
case " $(cat /proc/cmdline) " in *' e850.core_test=1 '*) ;; *) fail no_approval_flag;; esac
case " $(cat /proc/cmdline) " in *' cpuidle.off=1 '*) ;; *) fail idle;; esac
[ "$(cat /sys/devices/system/cpu/online)" = 0-7 ] || fail cpu_online
[ ! -e /sys/block/mmcblk0 ] && ! grep -q '^/dev/mmc' /proc/mounts || fail storage_active
[ ! -d /sys/module/e850_cpuhp ] || fail cpuhp
[ ! -e "$L" ] || fail previously_attempted
mkdir "$L"; cd "$D"; "$BB" sha256sum -c sha256.txt || fail module_hash
for n in ems exynos_thermal exynos_dm exynos_acme; do [ ! -d /sys/module/$n ] || fail already_loaded_$n; done
for p in /sys/devices/system/cpu/cpufreq/policy*; do [ ! -e "$p" ] || fail preexisting_policy; done
"$BB" dmesg > "$L/baseline"
check_log(){
    "$BB" dmesg > "$L/now"
    k=$(wc -l < "$L/baseline")
    "$BB" head -n "$k" "$L/now" > "$L/prefix"
    "$BB" cmp -s "$L/prefix" "$L/baseline" || fail dmesg_overflow_or_change
    "$BB" tail -n +$((k+1)) "$L/now" > "$L/delta"
    if "$BB" grep -Ei 'kernel panic|Unable to handle kernel|Internal error: Oops|(^|[^[:alnum:]_])BUG:|WARNING: CPU:|soft lockup|hard lockup|RCU.*stall|acpm_tmu.*IPC error|Unhandled fault|SError|divide by zero|CFI failure|Failed to initialize TMU' "$L/delta"; then fail kernel_fault; fi
}
load(){
    n=$1
    set -- $(grep "^$n " deps.txt)
    [ "$1" = "$n" ] || fail dependency_manifest; shift
    for dep in "$@"; do [ -d /sys/module/$dep ] || fail missing_dependency_$dep; done
    [ ! -d /sys/module/$n ] || fail already_loaded_$n
    say "LOAD $n"
    "$BB" timeout 60 "$BB" insmod "$D/$n.ko" || fail insmod_$n
    [ -d /sys/module/$n ] || fail module_absent_$n
    check_log
}
thermal(){
    seen0=0; seen1=0; seen_g3d=0
    for z in /sys/class/thermal/thermal_zone*; do
        [ -f "$z/type" ] || fail thermal_type
        t=$(cat "$z/type")
        case "$t" in
            LITTLE0|LITTLE0_THERMAL) seen0=$((seen0+1));;
            LITTLE1|LITTLE1_THERMAL) seen1=$((seen1+1));;
            G3D|G3D_THERMAL) seen_g3d=$((seen_g3d+1));;
            *) fail thermal_unexpected_zone;;
        esac
        [ "$(cat "$z/mode")" = enabled ] || fail thermal_disabled_$t
        v=$(cat "$z/temp") || fail thermal_read_$t
        case "$v" in ''|*[!0-9]*) fail thermal_value_$t;; esac
        [ "$v" -ge 5000 ] && [ "$v" -ne 10000 ] && [ "$v" -lt 76000 ] || fail thermal_limit_$t
        say "TEMP $t $v"
        for f in "$z"/trip_point_*_temp; do [ -f "$f" ] && say "TRIP $t ${f##*/} $(cat "$f")"; done
    done
    [ "$seen0" -eq 1 ] && [ "$seen1" -eq 1 ] && [ "$seen_g3d" -eq 1 ] || fail thermal_zone_count
    check_log
}
if [ ! -d /sys/module/freq_qos_tracer ]; then load freq_qos_tracer; fi
[ "$(readlink -f /sys/bus/platform/devices/freq-qos-tracer/driver)" = /sys/bus/platform/drivers/freq-qos-tracer ] || fail qos_unbound
load ems
[ "$(cat /sys/module/ems/parameters/provider_ready)" = Y ] && [ "$(cat /sys/module/ems/parameters/scheduler_ready)" = N ] && [ "$(cat /sys/module/ems/parameters/policy_failed)" = N ] || fail ems_provider
load exynos_thermal
for z in LITTLE0 LITTLE1 G3D; do [ -L "/sys/bus/platform/devices/10070000.$z/driver" ] || fail tmu_unbound_$z; done
thermal
load exynos_dm; load exynos_acme
for p in /sys/devices/system/cpu/cpufreq/policy0 /sys/devices/system/cpu/cpufreq/policy4; do
    [ -d "$p" ] || fail policy_missing
    say "POLICY ${p##*/} related=$(cat "$p/related_cpus") cur=$(cat "$p/scaling_cur_freq")"
    v=$(cat "$p/scaling_cur_freq"); case "$v" in ''|*[!0-9]*) fail frequency_invalid;; esac; [ "$v" -gt 0 ] || fail frequency_zero
    [ -f "$p/scaling_available_frequencies" ] || fail frequency_table_missing
    say "FREQ_TABLE ${p##*/} $(cat "$p/scaling_available_frequencies")"
done
[ "$(cat /sys/devices/system/cpu/cpufreq/policy0/related_cpus)" = '0 1 2 3' ] && [ "$(cat /sys/devices/system/cpu/cpufreq/policy4/related_cpus)" = '4 5 6 7' ] || fail policy_coverage
[ "$(cat /sys/module/ems/parameters/tables_ready)" = Y ] && [ "$(cat /sys/module/ems/parameters/policy_failed)" = N ] || fail ems_tables
thermal
# Explicit trial boot flag authorizes this one-way publication. Do not retry/unload.
say ACTIVATE_SCHEDULER
printf '1\n' > /sys/module/ems/parameters/activate_scheduler || fail scheduler_activation
[ "$(cat /sys/module/ems/parameters/scheduler_ready)" = Y ] && [ "$(cat /sys/module/ems/parameters/policy_failed)" = N ] || fail scheduler_readiness
sleep 2
[ "$(cat /sys/devices/system/cpu/online)" = 0-7 ] || fail cpu_changed
thermal
say 'CORE_BASIC_RUNTIME_PASS; no stress or forced thermal trip; storage not yet tested'
