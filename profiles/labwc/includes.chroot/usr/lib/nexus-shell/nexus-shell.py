#!/usr/bin/env python3
"""Nexus Shell command entry point.

This is the first owned shell control surface. Keep actions explicit and
allow-listed; never accept arbitrary shell strings from callers.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import selectors
import subprocess
import sys
import time


def run_launcher() -> int:
    launcher = "/usr/lib/nexus-shell/nexus-launcher.py"
    if not os.path.isfile(launcher):
        print("Nexus graphical launcher is not installed.", file=sys.stderr)
        return 127
    try:
        return subprocess.run(
            ["/usr/bin/python3", launcher],
            check=False,
            stdin=subprocess.DEVNULL,
        ).returncode
    except OSError as exc:
        print(f"Unable to start Nexus launcher: {exc}", file=sys.stderr)
        return 126


def session_info() -> int:
    fields = {
        "desktop": os.environ.get("XDG_CURRENT_DESKTOP", ""),
        "session_type": os.environ.get("XDG_SESSION_TYPE", ""),
        "wayland_display": bool(os.environ.get("WAYLAND_DISPLAY")),
        "display": bool(os.environ.get("DISPLAY")),
        "desktop_session": os.environ.get("XDG_SESSION_DESKTOP", ""),
        "session_bus": bool(os.environ.get("DBUS_SESSION_BUS_ADDRESS")),
        "runtime_dir_available": os.path.isdir(os.environ.get("XDG_RUNTIME_DIR", "")),
    }
    print(json.dumps(fields, sort_keys=True))
    return 0



def _run_display_command(command: list[str], timeout: float = 3, max_bytes: int = 262144) -> subprocess.CompletedProcess:
    """Capture a command's stdout without ever buffering more than max_bytes + 1."""
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be a finite positive number")
    try:
        timeout_seconds = float(timeout)
    except (OverflowError, ValueError):
        raise ValueError("timeout must be a finite positive number") from None
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ValueError("timeout must be a finite positive number")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 0:
        raise ValueError("max_bytes must be a non-negative integer")
    if not isinstance(command, list) or not command or any(not isinstance(arg, str) for arg in command) or not command[0]:
        raise ValueError("command must be a non-empty list of strings")
    process = subprocess.Popen(
        command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    assert process.stdout is not None
    output = bytearray()
    deadline = time.monotonic() + timeout_seconds
    selector = None
    timed_out = False
    excessive = False
    try:
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                break
            events = selector.select(remaining)
            if not events:
                timed_out = True
                break
            chunk = os.read(process.stdout.fileno(), min(65536, max_bytes + 1 - len(output)))
            if not chunk:
                selector.unregister(process.stdout)
                break
            output.extend(chunk)
            if len(output) > max_bytes:
                excessive = True
                break
        if timed_out or excessive:
            try:
                process.terminate()
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=0.2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        else:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                process.kill()
                process.wait()
            else:
                try:
                    process.wait(timeout=remaining)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    process.kill()
                    process.wait()
    finally:
        # Also reap the child when selector setup/read fails unexpectedly.
        if process.poll() is None:
            try:
                process.terminate()
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=0.2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if selector is not None:
            selector.close()
        process.stdout.close()
    if timed_out:
        raise subprocess.TimeoutExpired(command, timeout_seconds)
    if excessive:
        return subprocess.CompletedProcess(command, 0, stdout="x" * (max_bytes + 1), stderr="")
    return subprocess.CompletedProcess(
        command, process.returncode,
        stdout=output.decode("utf-8", errors="replace"), stderr="",
    )


def display_info() -> int:
    """Report sanitized, read-only output state from the active Wayland session."""
    try:
        completed = _run_display_command(["/usr/bin/wlr-randr"], timeout=3, max_bytes=262144)
    except FileNotFoundError:
        print("Display diagnostics unavailable: wlr-randr is not installed.", file=sys.stderr)
        return 127
    except subprocess.TimeoutExpired:
        print("Display diagnostics timed out.", file=sys.stderr)
        return 124
    except OSError as exc:
        print(f"Unable to inspect displays: {exc}", file=sys.stderr)
        return 126
    if completed.returncode != 0:
        print("Display diagnostics failed in the active session.", file=sys.stderr)
        # Signal termination uses negative subprocess return codes; CLI
        # exit statuses must remain in the 0..255 range.
        return completed.returncode if completed.returncode > 0 else 1

    if len(completed.stdout) > 262144:
        print("Display diagnostics returned excessive output.", file=sys.stderr)
        return 1

    outputs = []
    current = None
    for line in completed.stdout.splitlines():
        if len(line) > 4096:
            print("Display diagnostics returned an oversized line.", file=sys.stderr)
            return 1
        if line and not line[0].isspace():
            name = line.split(maxsplit=1)[0]
            if re.fullmatch(r"[A-Za-z0-9_.-]+", name):
                current = {"name": name}
                outputs.append(current)
                if len(outputs) > 64:
                    print("Display diagnostics returned too many outputs.", file=sys.stderr)
                    return 1
            else:
                current = None
            continue
        if current is None:
            continue
        match = re.match(r"^\s+(Enabled|Position|Transform|Scale):\s*(.*?)\s*$", line)
        if match:
            key, value = match.groups()
            if key == "Enabled" and value.lower() in ("yes", "no"):
                current["enabled"] = value.lower() == "yes"
            elif key == "Position" and re.fullmatch(r"-?\d+,\s*-?\d+", value):
                current["position"] = value
            elif key == "Transform" and re.fullmatch(r"[a-z-]+", value):
                current["transform"] = value
            elif key == "Scale" and re.fullmatch(r"\d+(?:\.\d+)?", value):
                scale = float(value)
                if math.isfinite(scale) and scale > 0:
                    current["scale"] = scale
            continue
        mode = re.match(
            r"^\s+([1-9]\d{0,4})x([1-9]\d{0,4}) px, "
            r"(\d{1,3}(?:\.\d{1,6})?) Hz\s+\(current\)\s*$",
            line,
        )
        if mode:
            width, height, refresh_text = mode.groups()
            refresh = float(refresh_text)
            if math.isfinite(refresh) and refresh > 0:
                current["current_mode"] = (
                    f"{width}x{height} px, {refresh_text} Hz"
                )

    output_names = [output["name"] for output in outputs]
    if len(output_names) != len(set(output_names)):
        print("Display diagnostics returned duplicate output identifiers.", file=sys.stderr)
        return 1

    print(json.dumps({"outputs": outputs}, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="nexus-shell")
    subparsers = parser.add_subparsers(dest="action", required=True)
    subparsers.add_parser("launcher", help="open the application launcher")
    subparsers.add_parser("session-info", help="print non-sensitive session diagnostics")
    subparsers.add_parser("display-info", help="inspect connected display modes and layout (read-only)")
    args = parser.parse_args()

    if args.action == "launcher":
        return run_launcher()
    if args.action == "session-info":
        return session_info()
    if args.action == "display-info":
        return display_info()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
