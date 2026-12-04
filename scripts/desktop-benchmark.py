#!/usr/bin/env python3
"""Collect a lightweight, read-only Linux desktop resource snapshot."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


PROC_ROOT = Path("/proc")


def read_memory(proc_root: Path = PROC_ROOT) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in (proc_root / "meminfo").read_text(encoding="ascii").splitlines():
        key, _, remainder = line.partition(":")
        fields = remainder.split()
        if fields and fields[0].isdigit():
            values[key] = int(fields[0])
    return values


def read_cpu_ticks(proc_root: Path = PROC_ROOT) -> tuple[int, int]:
    lines = (proc_root / "stat").read_text(encoding="ascii").splitlines()
    fields = lines[0].split() if lines else []
    if not fields or fields[0] != "cpu" or len(fields) < 5:
        raise ValueError("invalid aggregate CPU counters in proc stat")
    try:
        ticks = [int(value) for value in fields[1:]]
    except ValueError as exc:
        raise ValueError("invalid aggregate CPU counters in proc stat") from exc
    if any(value < 0 for value in ticks):
        raise ValueError("negative aggregate CPU counter in proc stat")
    # Linux guest and guest_nice are already included in user and nice.
    # Count only the first eight fields to avoid double-counting them.
    total = sum(ticks[:8])
    idle = ticks[3] + (ticks[4] if len(ticks) > 4 else 0)
    return total, idle

def calculate_cpu_busy_percent(
    total_before: int, idle_before: int, total_after: int, idle_after: int
) -> float | None:
    """Return a valid CPU percentage, or None for inconsistent counter deltas.

    Linux documents the iowait counter as unreliable; it can decrease on some
    systems. Do not turn such samples into misleading values above 100%.
    """
    total_delta = total_after - total_before
    idle_delta = idle_after - idle_before
    if total_delta <= 0 or idle_delta < 0 or idle_delta > total_delta:
        return None
    return round(100.0 * (total_delta - idle_delta) / total_delta, 2)


def _read_kib_metric(path: Path, metric: str) -> int | None:
    try:
        for line in path.read_text(encoding="ascii").splitlines():
            key, _, remainder = line.partition(":")
            fields = remainder.split()
            if key == metric and fields and fields[0].isdigit():
                return int(fields[0])
    except (FileNotFoundError, ProcessLookupError, PermissionError, ValueError):
        return None
    return None


def read_processes(proc_root: Path = PROC_ROOT) -> list[dict[str, int | str]]:
    processes: list[dict[str, int | str]] = []
    for proc in proc_root.iterdir():
        if not proc.name.isdigit():
            continue
        try:
            stat = (proc / "stat").read_text(encoding="utf-8")
            # comm is parenthesized and may itself contain spaces or parentheses.
            comm = stat[stat.find("(") + 1 : stat.rfind(")")]
            rss_kib = _read_kib_metric(proc / "status", "VmRSS") or 0
            pss_kib = _read_kib_metric(proc / "smaps_rollup", "Pss")
            if rss_kib or pss_kib:
                item: dict[str, int | str] = {
                    "pid": int(proc.name),
                    "name": comm,
                    "rss_kib": rss_kib,
                }
                if pss_kib is not None:
                    item["pss_kib"] = pss_kib
                processes.append(item)
        except (FileNotFoundError, ProcessLookupError, PermissionError, ValueError, IndexError):
            continue
    return sorted(
        processes,
        key=lambda item: int(item.get("pss_kib", item["rss_kib"])),
        reverse=True,
    )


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

    cpu_busy_percent = calculate_cpu_busy_percent(
        total_before, idle_before, total_after, idle_after
    )

    result = {
        "sampling_seconds": args.seconds,
        "cpu_busy_percent_system_wide": cpu_busy_percent,
        "memory_kib": {
            "total": memory_after.get("MemTotal"),
            "available": memory_after.get("MemAvailable"),
            "available_before": memory_before.get("MemAvailable"),
        },
        "top_processes_by_pss": read_processes()[:20],
        "notes": [
            "Read-only snapshot; run after the desktop has settled at idle.",
            "System-wide CPU includes kernel and background activity.",
            "PSS apportions shared pages; RSS counts shared pages in every process.",
            "PSS is omitted for processes whose smaps_rollup cannot be read.",
            "CPU percentage is omitted when counters are non-monotonic or inconsistent.",
            "Compare candidates only under identical VM, display, and workload conditions.",
        ],
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
