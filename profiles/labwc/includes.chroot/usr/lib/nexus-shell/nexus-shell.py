#!/usr/bin/env python3
"""Nexus Shell command entry point.

This is the first owned shell control surface. Keep actions explicit and
allow-listed; never accept arbitrary shell strings from callers.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys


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


def main() -> int:
    parser = argparse.ArgumentParser(prog="nexus-shell")
    subparsers = parser.add_subparsers(dest="action", required=True)
    subparsers.add_parser("launcher", help="open the application launcher")
    subparsers.add_parser("session-info", help="print non-sensitive session diagnostics")
    args = parser.parse_args()

    if args.action == "launcher":
        return run_launcher()
    if args.action == "session-info":
        return session_info()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
