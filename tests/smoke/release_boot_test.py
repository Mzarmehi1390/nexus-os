#!/usr/bin/env python3
"""Boot the M1 release image in QEMU/OVMF and check that it reaches multi-user.

The release image has no probe, no serial getty and a locked root account.
This test only verifies clean boot through the serial console:
  - kernel starts,
  - systemd reaches multi-user.target and graphical.target,
  - no unit fails, no emergency/rescue prompt appears,
  - no login prompt appears on the serial console.

Usage: release_boot_test.py [--image PATH] [--log PATH] [--timeout SECONDS]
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
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class Session:
    def __init__(self, args):
        env = os.environ.copy()
        env.setdefault("QEMU_BIN", args.qemu_bin)
        env.setdefault("OVMF_CODE", args.ovmf_code)
        env.setdefault("OVMF_VARS", args.ovmf_vars)
        env.setdefault("MEM_MB", str(args.mem_mb))
        env.setdefault("SMP", str(args.smp))
        env.setdefault("SERIAL", "stdio")
        env.setdefault("DISPLAY_MODE", "none")
        self.log_path = Path(args.log)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log = open(self.log_path, "wb")
        self.proc = subprocess.Popen(
            [str(REPO / "scripts" / "run-qemu.sh"), str(args.image)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=env,
        )
        self.buffer = bytearray()

    def pump(self, timeout):
        r, _, _ = select.select([self.proc.stdout], [], [], timeout)
        if r:
            data = os.read(self.proc.stdout.fileno(), 65536)
            if not data:
                return False
            self.buffer.extend(data)
            self.log.write(data)
            self.log.flush()
            return True
        return True

    def wait_for(self, pattern, timeout):
        rx = re.compile(pattern)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            text = ANSI.sub("", bytes(self.buffer).decode("utf-8", "replace").replace("\r", ""))
            if rx.search(text):
                return True
            if self.proc.poll() is not None:
                return bool(rx.search(text))
            self.pump(min(0.5, max(0.0, deadline - time.monotonic())))
        return False

    def drain(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.pump(0.5)

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.log.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default=str(REPO / "out" / "nexus-m1-amd64.img"))
    ap.add_argument("--log", default=str(REPO / "build" / "test-logs" / "m1-release-boot-serial.log"))
    ap.add_argument("--qemu-bin", default=os.environ.get("QEMU_BIN", "qemu-system-x86_64"))
    ap.add_argument("--ovmf-code", default=os.environ.get("OVMF_CODE", "/usr/share/OVMF/OVMF_CODE_4M.fd"))
    ap.add_argument("--ovmf-vars", default=os.environ.get("OVMF_VARS", "/usr/share/OVMF/OVMF_VARS_4M.fd"))
    ap.add_argument("--mem-mb", type=int, default=int(os.environ.get("MEM_MB", "512")))
    ap.add_argument("--smp", type=int, default=int(os.environ.get("SMP", "2")))
    ap.add_argument("--timeout", type=float, default=float(os.environ.get("BOOT_TIMEOUT", "240")))
    args = ap.parse_args()

    image = Path(args.image)
    if not image.is_file():
        print(f"ERROR: image not found: {image}", file=sys.stderr)
        return 2

    print(f"release boot: {image} (log: {args.log})", flush=True)
    s = Session(args)
    failures = []
    try:
        if not s.wait_for(r"Linux version \d+\.\d+", min(120.0, args.timeout)):
            failures.append("kernel banner not seen within timeout")
        if not s.wait_for(r"Reached target multi-user\.target", args.timeout):
            failures.append("multi-user.target not reached within timeout")
        if not s.wait_for(r"Reached target graphical\.target", args.timeout):
            failures.append("graphical.target not reached within timeout")
        if not failures:
            s.drain(5.0)
        text = ANSI.sub("", bytes(s.buffer).decode("utf-8", "replace").replace("\r", ""))
        for line in text.splitlines():
            if re.search(r"Failed to start|Failed with result|emergency mode|Emergency Mode", line):
                failures.append(f"boot error line: {line.strip()[:160]}")
                break
        if "NEXUS_M1_PROBE_BEGIN" in text:
            failures.append("probe ran in release image")
        if re.search(r"nexus-m1 login:|Enter root password for system maintenance|Give root password for maintenance", text):
            failures.append("login or rescue prompt appeared on release serial console")
        print("  kernel: %s" % (re.search(r"Linux version (\S+)", text).group(1) if re.search(r"Linux version (\S+)", text) else "MISSING"))
        print("  multi-user.target reached: %s" % ("yes" if "Reached target multi-user.target" in text else "no"))
        print("  graphical.target reached: %s" % ("yes" if "Reached target graphical.target" in text else "no"))
        return 0 if not failures else 1
    finally:
        s.close()
        if failures:
            print("\nRELEASE BOOT FAIL:", flush=True)
            for f in failures:
                print(f"  - {f}", flush=True)
        else:
            print("\nRELEASE BOOT PASS", flush=True)


if __name__ == "__main__":
    sys.exit(main())
