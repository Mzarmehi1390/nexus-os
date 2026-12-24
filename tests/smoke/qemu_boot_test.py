#!/usr/bin/env python3
"""Nexus M1 QEMU/OVMF smoke test.

Boots an M1 test-profile image in QEMU with OVMF, captures the serial console,
verifies the boot probe, logs in on ttyS0 as root, runs storage/network/memory
checks and exercises the systemd rescue.target recovery path.

The test profile requires an explicit ephemeral password. Pass it with
NEXUS_TEST_ROOT_PASSWORD or --root-password. There is no default credential.

Exit status 0 means all required checks passed. The full serial log is written
to build/test-logs/m1-boot-serial.log (or the path given by --log).
"""
import argparse
import os
import re
import select
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

REQUIRED_CHECKS = [
    "kernel_x86_64",
    "pid1_systemd",
    "root_ext4",
    "root_rw",
    "storage_rw",
    "network_link",
    "network_gateway",
    "network_dns",
    "network_tls",
    "input_nodes",
    "input_keyboard",
    "no_failed_units",
]


class QemuSession:
    def __init__(self, args, log_path: Path, capture_only: bool):
        self.log_path = log_path
        self.log = open(log_path, "wb")
        self.buffer = bytearray()
        self.capture_only = capture_only
        env = os.environ.copy()
        env.setdefault("QEMU_BIN", args.qemu_bin)
        env.setdefault("OVMF_CODE", args.ovmf_code)
        env.setdefault("OVMF_VARS", args.ovmf_vars)
        env.setdefault("MEM_MB", str(args.mem_mb))
        env.setdefault("SMP", str(args.smp))
        env.setdefault("SERIAL", "stdio")
        env.setdefault("DISPLAY_MODE", "none")
        self.proc = subprocess.Popen(
            [str(REPO / "scripts" / "run-qemu.sh"), str(args.image)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=env,
        )
        self.start = time.monotonic()

    def read_until(self, pattern: bytes, timeout: float) -> bool:
        rx = re.compile(pattern)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if rx.search(bytes(self.buffer)):
                return True
            remaining = max(0.0, deadline - time.monotonic())
            r, _, _ = select.select([self.proc.stdout], [], [], min(0.5, remaining))
            if r:
                data = os.read(self.proc.stdout.fileno(), 65536)
                if not data:
                    break
                self.buffer.extend(data)
                self.log.write(data)
                self.log.flush()
            if self.proc.poll() is not None and not r:
                break
        return bool(rx.search(bytes(self.buffer)))

    def send(self, text: str) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(text.encode())
        self.proc.stdin.flush()

    def send_slow(self, text: str, delay: float = 0.03) -> None:
        # QEMU serial input can overrun the guest UART FIFO under TCG.
        for ch in text:
            self.send(ch)
            time.sleep(delay)

    def close(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.log.close()


def text_of(buf: bytearray) -> str:
    return bytes(buf).decode("utf-8", "replace").replace("\r", "")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default=str(REPO / "out" / "nexus-m1-amd64.img"))
    ap.add_argument("--log", default=str(REPO / "build" / "test-logs" / "m1-boot-serial.log"))
    ap.add_argument("--qemu-bin", default=os.environ.get("QEMU_BIN", "qemu-system-x86_64"))
    ap.add_argument("--ovmf-code", default=os.environ.get("OVMF_CODE", "/usr/share/OVMF/OVMF_CODE_4M.fd"))
    ap.add_argument("--ovmf-vars", default=os.environ.get("OVMF_VARS", "/usr/share/OVMF/OVMF_VARS_4M.fd"))
    ap.add_argument("--mem-mb", type=int, default=int(os.environ.get("MEM_MB", "512")))
    ap.add_argument("--smp", type=int, default=int(os.environ.get("SMP", "2")))
    ap.add_argument("--boot-timeout", type=float, default=float(os.environ.get("BOOT_TIMEOUT", "240")))
    ap.add_argument("--root-password", default=os.environ.get("NEXUS_TEST_ROOT_PASSWORD"))
    ap.add_argument("--skip-interactive", action="store_true")
    args = ap.parse_args()

    if not args.skip_interactive and not args.root_password:
        print("ERROR: no test password. Set NEXUS_TEST_ROOT_PASSWORD or pass --root-password.", file=sys.stderr)
        return 2

    log_path = Path(args.log)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    image = Path(args.image)
    if not image.is_file():
        print(f"ERROR: image not found: {image}", file=sys.stderr)
        return 2

    print(f"booting {image} under QEMU/OVMF (log: {log_path})", flush=True)
    s = QemuSession(args, log_path, capture_only=False)
    failures = []
    try:
        if not s.read_until(rb"NEXUS_M1_PROBE_END status=(PASS|FAIL)", args.boot_timeout):
            failures.append("boot probe did not finish within timeout")
            return 1

        serial = text_of(s.buffer)
        checks = dict(re.findall(r"NEXUS_CHECK (\S+) (PASS|FAIL)", serial))
        for name in REQUIRED_CHECKS:
            if checks.get(name) != "PASS":
                failures.append(f"required check not PASS: {name} (got {checks.get(name)})")
        m = re.search(r"NEXUS_M1_PROBE_END status=(PASS|FAIL)", serial)
        if not m or m.group(1) != "PASS":
            failures.append("probe did not report status=PASS")
        for key in ("kernel", "os", "root_fstype", "net_addr", "mem_used_kb", "uptime_s", "boot"):
            mm = re.search(rf"NEXUS_M1 {key}=(.+)", serial)
            print(f"  {key}: {mm.group(1).strip() if mm else 'MISSING'}")
        if "network_tls" in checks:
            print(f"  network_tls: {checks['network_tls']}")
        print("  checks:", " ".join(f"{k}={v}" for k, v in sorted(checks.items())))

        if not args.skip_interactive:
            if not s.read_until(rb"nexus-m1 login:", 30):
                failures.append("serial login prompt not found")
            else:
                s.send_slow("root\n", 0.03)
                if not s.read_until(rb"Password:", 15):
                    failures.append("password prompt not found")
                else:
                    s.send_slow(args.root_password + "\n", 0.03)
                    if not s.read_until(rb"root@nexus-m1:~#", 30):
                        failures.append("root shell prompt not found after login")
                    else:
                        print("  interactive serial login: PASS")
                        s.send_slow("stty -echo\n", 0.03)
                        if not s.read_until(rb"root@nexus-m1:~#", 15):
                            failures.append("prompt not found after stty -echo")
                        s.buffer.clear()
                        cmd = (
                            "printf 'NEXUS_%s\\n' SHELL_BEGIN; id; uname -r; "
                            "findmnt -no FSTYPE,OPTIONS /; "
                            "ip -br addr show scope global; "
                            "awk '/^(MemTotal|MemAvailable):/{printf \"%s %s %s\\n\", $1, $2, $3}' /proc/meminfo; "
                            "systemd-analyze 2>&1 | head -1; "
                            "cat /etc/hostname; "
                            "printf 'NEXUS_STATE=%s\\n' \"$(systemctl is-system-running 2>&1)\"; "
                            "awk '/^cpu /{print \"CPUS\", $2,$3,$4,$5,$6,$7,$8,$9}' /proc/stat; "
                            "sleep 5; "
                            "awk '/^cpu /{print \"CPUE\", $2,$3,$4,$5,$6,$7,$8,$9}' /proc/stat; "
                            "printf 'NEXUS_%s\\n' SHELL_END\n"
                        )
                        s.send_slow(cmd, 0.025)
                        if not s.read_until(rb"NEXUS_SHELL_END", 40):
                            failures.append("interactive shell command output missing")
                        else:
                            shell_out = text_of(s.buffer)
                            mod = re.search(r"NEXUS_SHELL_BEGIN(.*?)NEXUS_SHELL_END", shell_out, re.S)
                            shell_body = mod.group(1) if mod else ""
                            print("  shell output:")
                            for line in shell_body.strip().splitlines():
                                print(f"    {line}")
                            if "uid=0(root)" not in shell_body:
                                failures.append("interactive shell did not run as root")
                            if "ext4 rw" not in shell_body:
                                failures.append("root filesystem not ext4 rw in interactive shell")
                            sm = re.search(r"NEXUS_STATE=([a-z-]+)", shell_body)
                            state = sm.group(1) if sm else "missing"
                            print(f"  final systemd state: {state}")
                            if state not in ("running", "degraded"):
                                failures.append(f"systemd final state not running/degraded: {state}")
                            bm = re.search(r"Startup finished in (.+)", shell_body)
                            if bm:
                                print(f"  systemd-analyze: Startup finished in {bm.group(1).strip()}")
                            cs = re.search(r"CPUS\s+([0-9 ]+)", shell_body)
                            ce = re.search(r"CPUE\s+([0-9 ]+)", shell_body)
                            if cs and ce:
                                s_vals = [int(x) for x in cs.group(1).split()]
                                e_vals = [int(x) for x in ce.group(1).split()]
                                d = [b - a for a, b in zip(s_vals, e_vals)]
                                total = sum(d)
                                idle = d[3] + (d[4] if len(d) > 4 else 0)
                                pct = (idle / total * 100.0) if total > 0 else 0.0
                                print(f"  idle CPU (5s sample, guest /proc/stat): {pct:.1f}% idle")

                        # Recovery path: switch to rescue.target, confirm sulogin, return to default.
                        s.buffer.clear()
                        s.send_slow("systemctl isolate rescue.target\n", 0.03)
                        if not s.read_until(
                            rb"Enter root password for system maintenance|Give root password for maintenance",
                            60,
                        ):
                            failures.append("rescue.target maintenance prompt not reached")
                        else:
                            print("  rescue.target prompt: PASS")
                            rescue_ok = False
                            for attempt in range(1, 4):
                                time.sleep(1.0)
                                s.buffer.clear()
                                s.send_slow(args.root_password + "\n", 0.08)
                                s.read_until(rb"Login incorrect|root@nexus-m1:~#|rescue login:|# ", 20)
                                text = text_of(s.buffer)
                                if "Login incorrect" in text:
                                    print(f"  rescue password attempt {attempt}: rejected, retrying")
                                    if not s.read_until(
                                        rb"Enter root password for system maintenance|Give root password for maintenance",
                                        15,
                                    ):
                                        break
                                    continue
                                if re.search(r"root@nexus-m1:~#|rescue login:|# ", text):
                                    rescue_ok = True
                                    break
                            if not rescue_ok:
                                failures.append("rescue shell not reached")
                            else:
                                print("  rescue.target shell: PASS")
                                time.sleep(1)
                                s.buffer.clear()
                                s.send_slow("printf 'NEXUS_%s\\n' RECOVERY_OK\n", 0.04)
                                if not s.read_until(rb"NEXUS_RECOVERY_OK", 20):
                                    failures.append("recovery shell command failed")
                                else:
                                    print("  rescue.target shell command: PASS")
                                    s.send_slow("exit\n", 0.05)
                                    if not s.read_until(rb"nexus-m1 login:", 60):
                                        failures.append("did not return to default target after rescue")
                                    else:
                                        print("  return from rescue.target: PASS")
        return 0 if not failures else 1
    finally:
        s.close()
        if failures:
            print("\nFAIL:", flush=True)
            for f in failures:
                print(f"  - {f}", flush=True)
        else:
            print("\nPASS: all required M1 smoke checks passed", flush=True)


if __name__ == "__main__":
    sys.exit(main())
