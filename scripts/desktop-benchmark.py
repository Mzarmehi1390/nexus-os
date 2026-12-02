#!/usr/bin/env python3
"""Collect a lightweight, read-only Linux desktop resource snapshot."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def read_memory() -> dict[str, int]:
    values: dict[str, int] = {}
    for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
        key, _, remainder = line.partition(":")
        fields = remainder.split()
        if fields and fields[0].isdigit():
            values[key] = int(fields[0])
    return values


def read_cpu_ticks() -> tuple[int, int]:
    fields = Path("/proc/stat").read_text(encoding="ascii").splitlines()[0].split()
    ticks = [int(value) for value in fields[1:]]
    idle = ticks[3] + (ticks[4] if len(ticks) > 4 else 0)
    return sum(ticks), idle


def read_processes() -> list[dict[str, int | str]]:
    processes: list[dict[str, int | str]] = []
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            stat = (proc / "stat").read_text(encoding="utf-8")
            # comm is parenthesized and may itself contain spaces.
            comm = stat[stat.find("(") + 1 : stat.rfind(")")]
            rss_kib = 0
            for line in (proc / "status").read_text(encoding="ascii").splitlines():
                if line.startswith("VmRSS:"):
                    rss_kib = int(line.split()[1])
                    break
            if rss_kib:
                processes.append({"pid": int(proc.name), "name": comm, "rss_kib": rss_kib})
        except (FileNotFoundError, ProcessLookupError, PermissionError, ValueError, IndexError):
            continue
    return sorted(processes, key=lambda item: int(item["rss_kib"]), reverse=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=10, help="CPU sampling interval (1-300 seconds)")
    args = parser.parse_args()
    if not 1 <= args.seconds <= 300:
        parser.error("--seconds must be between 1 and 300")

    memory_before = read_memory()
    total_before, idle_before = read_cpu_ticks()
    time.sleep(args.seconds)
    total_after, idle_after = read_cpu_ticks()
    memory_after = read_memory()

    total_delta = total_after - total_before
    idle_delta = idle_after - idle_before
    cpu_busy_percent = (
        round(100.0 * (total_delta - idle_delta) / total_delta, 2)
        if total_delta > 0
        else None
    )

    result = {
        "sampling_seconds": args.seconds,
        "cpu_busy_percent_system_wide": cpu_busy_percent,
        "memory_kib": {
            "total": memory_after.get("MemTotal"),
            "available": memory_after.get("MemAvailable"),
            "available_before": memory_before.get("MemAvailable"),
        },
        "top_processes_by_rss": read_processes()[:20],
        "notes": [
            "Read-only snapshot; run after the desktop has settled at idle.",
            "System-wide CPU includes kernel and background activity.",
            "RSS values are per-process and shared pages can be counted more than once.",
            "Compare candidates only under identical VM, display, and workload conditions.",
        ],
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
