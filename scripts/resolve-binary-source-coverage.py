#!/usr/bin/env python3
"""Resolve binary package names in Nexus package lists to Debian source metadata."""
from __future__ import annotations
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
INPUTS = [
    ("default", ROOT / "config/package-lists/nexus-desktop.list.chroot"),
    ("developer", ROOT / "config/package-lists/nexus-developer.list.chroot"),
    ("compatibility", ROOT / "config/package-lists/nexus-compatibility.list.chroot"),
]

def paragraphs(text: str):
    return [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]

def fields(paragraph: str):
    result = {}
    current = None
    for line in paragraph.splitlines():
        if line.startswith((" ", "\t")) and current:
            result[current] += "\n" + line[1:]
        elif ": " in line:
            current, value = line.split(": ", 1)
            result[current] = value
    return result

def apt(*args: str) -> str:
    return subprocess.check_output(["apt-cache", *args], text=True, stderr=subprocess.PIPE)

def main():
    rows = []
    failures = []
    for profile, path in INPUTS:
        if not path.is_file():
            failures.append(f"missing package list: {path.relative_to(ROOT)}")
            continue
        names = []
        for raw in path.read_text().splitlines():
            name = raw.split("#", 1)[0].strip()
            if name:
                names.append(name.split()[0])
        for binary in names:
            try:
                binary_paras = paragraphs(apt("show", binary))
                if not binary_paras:
                    raise ValueError("no binary metadata")
                b = fields(binary_paras[0])
                binary_version = b.get("Version", "")
                architecture = b.get("Architecture", "")
                source_field = b.get("Source", "")
                match = re.match(r"^([^\s(]+)(?:\s+\(([^)]+)\))?$", source_field)
                source = match.group(1) if match else binary
                requested_source_version = match.group(2) if match and match.group(2) else binary_version
                source_paras = [fields(p) for p in paragraphs(apt("showsrc", source))]
                exact = next((p for p in source_paras if p.get("Version") == requested_source_version), None)
                selected = exact or (source_paras[0] if source_paras else {})
                if not selected:
                    raise ValueError(f"source metadata not found for {source}")
                rows.append({
                    "profile": profile,
                    "binary_package": binary,
                    "binary_version": binary_version,
                    "architecture": architecture,
                    "source_package": source,
                    "requested_source_version": requested_source_version,
                    "resolved_source_version": selected.get("Version", ""),
                    "exact_version_match": exact is not None,
                    "maintainer": selected.get("Maintainer", ""),
                    "directory": selected.get("Directory", ""),
                })
            except Exception as exc:
                failures.append(f"{profile}:{binary}: {exc}")
    output = ROOT / "build/source-coverage/BINARY-SOURCE-MAP.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({
        "schema_version": 1,
        "distribution": "Debian 13 (trixie)",
        "repository_metadata": "APT binary and source indexes from configured signed repositories",
        "profiles": [name for name, _ in INPUTS],
        "binary_package_count": len(rows),
        "unresolved_count": len(failures),
        "packages": rows,
        "unresolved": failures,
    }, indent=2, ensure_ascii=False) + "\n")
    print(f"Resolved {len(rows)} binary package entries; unresolved: {len(failures)}")
    print(f"Wrote {output}")
    if failures:
        print("\n".join(failures), file=sys.stderr)
        raise SystemExit(1)

if __name__ == "__main__":
    main()
