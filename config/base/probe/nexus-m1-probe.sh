#!/bin/sh
# Nexus M1 boot probe.
# Runs once at boot from nexus-m1-probe.service as root.
# Writes machine-readable evidence to the serial console and to
# /run/nexus-m1-probe.log so the host smoke test can verify the boot.
set -u

LOG=/run/nexus-m1-probe.log
mkdir -p /run
: > "$LOG"

say() {
    printf '%s\n' "$*" >> "$LOG"
    printf '%s\n' "$*" > /dev/console
}

check() {
    name="$1"; shift
    if "$@" >/dev/null 2>&1; then
        say "NEXUS_CHECK $name PASS"
        return 0
    fi
    say "NEXUS_CHECK $name FAIL"
    return 1
}

FAILS=0

say "NEXUS_M1_PROBE_BEGIN"

# The probe is started by a timer during the boot transaction, so systemd can
# still report "starting" while this script runs. Record that state as
# information only; the host smoke test checks the final state after login.
STATE=$(systemctl is-system-running 2>/dev/null || true)
say "NEXUS_M1 systemd_state_during_probe=${STATE:-unknown}"

# Identity / kernel / init
say "NEXUS_M1 kernel=$(uname -r)"
say "NEXUS_M1 arch=$(uname -m)"
say "NEXUS_M1 os=$(awk -F= '/^PRETTY_NAME=/{gsub(/"/,"",$2); print $2}' /etc/os-release)"
say "NEXUS_M1 cmdline=$(cat /proc/cmdline)"

check kernel_x86_64 sh -c '[ "$(uname -m)" = "x86_64" ]' || FAILS=$((FAILS + 1))
check pid1_systemd sh -c '[ "$(cat /proc/1/comm)" = "systemd" ]' || FAILS=$((FAILS + 1))

# Storage: root must be ext4, read-write
say "NEXUS_M1 root_fstype=$(findmnt -no FSTYPE / 2>/dev/null || echo unknown)"
say "NEXUS_M1 root_options=$(findmnt -no OPTIONS / 2>/dev/null || echo unknown)"
check root_ext4 sh -c '[ "$(findmnt -no FSTYPE / 2>/dev/null)" = "ext4" ]' || FAILS=$((FAILS + 1))
check root_rw sh -c 'grep -q " / .* rw" /proc/mounts' || FAILS=$((FAILS + 1))

if dd if=/dev/zero of=/var/tmp/nexus-probe.bin bs=1M count=4 2>/dev/null \
   && printf 'nexus-storage-ok\n' >> /var/tmp/nexus-probe.bin \
   && grep -q 'nexus-storage-ok' /var/tmp/nexus-probe.bin; then
    rm -f /var/tmp/nexus-probe.bin
    say "NEXUS_CHECK storage_rw PASS"
else
    rm -f /var/tmp/nexus-probe.bin
    say "NEXUS_CHECK storage_rw FAIL"
    FAILS=$((FAILS + 1))
fi

# Network: wait up to 30 seconds for DHCP IPv4
IFACE=""
i=0
while [ "$i" -lt 30 ]; do
    IFACE=$(ip -o -4 addr show scope global 2>/dev/null | awk '{print $2; exit}')
    [ -n "$IFACE" ] && break
    i=$((i + 1))
    sleep 1
done

say "NEXUS_M1 net_iface=${IFACE:-none}"
if [ -n "$IFACE" ]; then
    say "NEXUS_M1 net_addr=$(ip -o -4 addr show dev "$IFACE" | awk '{print $4; exit}')"
    say "NEXUS_M1 net_route=$(ip -o -4 route show default | head -1)"
    check network_link sh -c '[ -n "$(ip -o -4 addr show scope global)" ]' || FAILS=$((FAILS + 1))
    check network_gateway sh -c 'ping -c 1 -W 3 10.0.2.2' || FAILS=$((FAILS + 1))
    if getent hosts deb.debian.org >/dev/null 2>&1; then
        say "NEXUS_CHECK network_dns PASS"
    else
        say "NEXUS_CHECK network_dns FAIL"
        FAILS=$((FAILS + 1))
    fi
    if curl -fsS -m 8 -o /dev/null https://deb.debian.org/debian/ 2>/dev/null; then
        say "NEXUS_CHECK network_tls PASS"
    else
        say "NEXUS_CHECK network_tls FAIL"
        # TLS is recorded separately; offline CI can still pass the core gate.
    fi
else
    say "NEXUS_CHECK network_link FAIL"
    FAILS=$((FAILS + 1))
fi

# Input: kernel input devices must be visible
say "NEXUS_M1 input_devices=$(ls /dev/input/event* 2>/dev/null | tr '\n' ' ')"
check input_nodes sh -c 'ls /dev/input/event* >/dev/null 2>&1' || FAILS=$((FAILS + 1))
check input_keyboard sh -c 'grep -qi "keyboard" /proc/bus/input/devices' || FAILS=$((FAILS + 1))

# Memory, uptime and boot time
MEMTOTAL_KB=$(awk '/^MemTotal:/{print $2}' /proc/meminfo)
MEMAVAIL_KB=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
MEMUSED_KB=$((MEMTOTAL_KB - MEMAVAIL_KB))
say "NEXUS_M1 mem_total_kb=$MEMTOTAL_KB"
say "NEXUS_M1 mem_available_kb=$MEMAVAIL_KB"
say "NEXUS_M1 mem_used_kb=$MEMUSED_KB"
say "NEXUS_M1 uptime_s=$(cut -d' ' -f1 /proc/uptime)"
if command -v systemd-analyze >/dev/null 2>&1; then
    ANALYZE=$(systemd-analyze 2>&1 || true)
    printf '%s\n' "$ANALYZE" >> "$LOG"
    printf 'NEXUS_M1 boot=%s\n' "$(printf '%s\n' "$ANALYZE" | head -1)" > /dev/console
fi

FAILED_UNITS=$(systemctl --failed --no-legend --plain 2>/dev/null | awk '{print $1}' | tr '\n' ' ')
say "NEXUS_M1 failed_units=${FAILED_UNITS:-none}"
check no_failed_units sh -c '[ -z "$(systemctl --failed --no-legend --plain 2>/dev/null | awk "{print \$1}")" ]' || FAILS=$((FAILS + 1))

if [ "$FAILS" -eq 0 ]; then
    say "NEXUS_M1_PROBE_END status=PASS fails=0"
else
    say "NEXUS_M1_PROBE_END status=FAIL fails=$FAILS"
fi
touch /run/nexus-m1-probe.done
exit 0
