#!/usr/bin/env python3
"""Verify ordered boot milestones in a captured live-image serial console log.

A changed guest framebuffer only proves the firmware menu was left behind. This
tool reads the serial console log that the boot workflow already captures and
reports which boot milestones actually appeared, in which order, with the line and
kernel timestamp of each. It turns "the screen changed" into named evidence.

It verifies what the log contains. It does not prove hardware support, installer
correctness or interactive desktop behaviour.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "build/boot-evidence/BOOT-MILESTONES.json"
SCHEMA_VERSION = 1
EXCERPT_LIMIT = 200

# name, pattern, required. Patterns match the serial console of a Debian live
# image that reaches a Plasma session; see live/auto/config for the console
# kernel arguments that make the session log there at all. display-manager must
# match the real SDDM unit or process, not the bare word: run #20 proved a
# live-config keyboard hook prints "sddm keyboard-configuration" long before
# SDDM itself starts, which produced a false first match and an order violation.
# The display-manager milestone precedes graphical-target because systemd only
# completes graphical.target once the display manager is active; run #21
# recorded SDDM starting (line 1729) before graphical.target was reached
# (line 1759), which the previous milestone order mislabelled a violation.
MILESTONES = (
    ("kernel", re.compile(r"Linux version \d+\.\d+", re.IGNORECASE), True),
    ("live-initramfs", re.compile(r"live-boot|Begin: Running /scripts/", re.IGNORECASE), True),
    ("systemd", re.compile(r"systemd\[1\]", re.IGNORECASE), True),
    ("display-manager", re.compile(r"\bsddm\.service\b|\bsddm\[\d+\]", re.IGNORECASE), True),
    (
        "graphical-target",
        re.compile(r"Reached target (Graphical Interface|graphical\.target)", re.IGNORECASE),
        True,
    ),
    (
        "desktop-session",
        re.compile(r"startplasma|plasmawayland|Plasma session", re.IGNORECASE),
        True,
    ),
    ("desktop-shell", re.compile(r"plasmashell", re.IGNORECASE), False),
)
KERNEL_TIME = re.compile(r"^\s*\[\s*(\d+\.\d+)\]\s*")


def fail(message: str) -> None:
    print(f"boot milestones: {message}", file=sys.stderr)
    raise SystemExit(1)


def read_log(path: pathlib.Path) -> tuple[bytes, str]:
    if not path.is_file():
        fail(f"serial console log not found: {path}")
    raw = path.read_bytes()
    return raw, raw.decode("utf-8", errors="replace")


def examine(text: str, allowed_missing: set[str]) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for name, pattern, required in MILESTONES:
        required_now = required and name not in allowed_missing
        match = pattern.search(text)
        if match is None:
            results.append(
                {
                    "name": name,
                    "pattern": pattern.pattern,
                    "required": required_now,
                    "status": "missing",
                    "line": None,
                    "kernel_time": None,
                    "excerpt": "",
                }
            )
            continue
        line_number = text.count("\n", 0, match.start()) + 1
        # split("\n"), not splitlines(): the serial console separates lines with
        # \r\n (and sometimes \r\r\n), and splitlines() also splits on a bare
        # \r, which made the excerpt come from a different physical line than
        # the counted match.
        line = text.split("\n")[line_number - 1]
        timestamp = KERNEL_TIME.match(line)
        results.append(
            {
                "name": name,
                "pattern": pattern.pattern,
                "required": required_now,
                "status": "matched",
                "line": line_number,
                "kernel_time": float(timestamp.group(1)) if timestamp else None,
                "excerpt": line[:EXCERPT_LIMIT],
            }
        )
    return results


def order_violations(results: list[dict[str, object]]) -> list[str]:
    """Report milestones that appear out of order.

    Journal forwarding can deliver a record long after it was generated, so a
    later line can carry an earlier kernel timestamp; run #20 showed the
    graphical.target record arriving about forty seconds after the sddm records
    that logically precede it. Order is therefore judged by the kernel timestamp
    when both milestones carry one, and by the line number only as a fallback.
    """
    problems: list[str] = []
    previous: tuple[str, int, float | None] | None = None
    for result in results:
        if result["status"] != "matched":
            continue
        name = str(result["name"])
        line = int(result["line"])
        kernel_time = result["kernel_time"]
        if previous is not None:
            previous_name, previous_line, previous_time = previous
            if kernel_time is not None and previous_time is not None:
                out_of_order = float(kernel_time) < previous_time
                detail = (
                    f"at {float(kernel_time):.3f}s before {previous_name} "
                    f"at {previous_time:.3f}s"
                )
            else:
                out_of_order = line < previous_line
                detail = f"at line {line} before {previous_name} at line {previous_line}"
            if out_of_order:
                problems.append(f"{name} appeared {detail}")
        previous = (name, line, kernel_time)
    return problems


def write_atomic(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
    ) as stream:
        stream.write(text)
        temporary = pathlib.Path(stream.name)
    temporary.replace(path)
    path.chmod(0o644)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=pathlib.Path)
    parser.add_argument("--output", type=pathlib.Path, default=None)
    parser.add_argument(
        "--allow-missing",
        action="append",
        default=[],
        help="treat this milestone as optional (repeatable)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit non-zero when a required milestone is missing or out of order",
    )
    parser.add_argument("--label", default="", help="label recorded with the evidence")
    args = parser.parse_args(argv)

    known = {name for name, _, _ in MILESTONES}
    unknown = sorted(set(args.allow_missing) - known)
    if unknown:
        fail(f"unknown milestone(s) in --allow-missing: {unknown}")

    raw, text = read_log(args.log)
    results = examine(text, set(args.allow_missing))
    violations = order_violations(results)
    missing = [str(result["name"]) for result in results if result["required"] and result["status"] != "matched"]
    output = args.output or DEFAULT_OUTPUT

    document = {
        "schema_version": SCHEMA_VERSION,
        "generated_by": "scripts/verify-boot-milestones.py",
        "label": args.label,
        "log": {
            "path": args.log.name,
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "milestones": results,
        "missing_required": missing,
        "order_violations": violations,
        "acceptance": (
            "Boot-to-desktop evidence is complete only when every required milestone "
            "is matched in order. A matched milestone proves console output, not "
            "hardware support, installer correctness or interactive behaviour."
        ),
    }
    write_atomic(output, json.dumps(document, indent=2) + "\n")

    for result in results:
        marker = "PASS" if result["status"] == "matched" else ("MISS" if result["required"] else "optional")
        location = ""
        if result["status"] == "matched":
            location = f"line {result['line']}"
            if result["kernel_time"] is not None:
                location += f" at {result['kernel_time']:.3f}s"
        print(f"{marker:8} {result['name']:18} {location}".rstrip())
        if result["status"] == "matched":
            print(f"          {result['excerpt']}")
    print(f"Evidence: {output}")
    if missing:
        print(f"Missing required milestones: {', '.join(missing)}")
    for violation in violations:
        print(f"Order violation: {violation}", file=sys.stderr)

    if args.strict and (missing or violations):
        fail(
            f"{len(missing)} required milestone(s) missing, "
            f"{len(violations)} order violation(s)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
