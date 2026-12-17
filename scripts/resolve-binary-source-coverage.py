#!/usr/bin/env python3
"""Resolve direct and transitive binary package sets to Debian source metadata."""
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

def run(args: list[str]) -> str:
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT)

def read_package_list(path: pathlib.Path) -> list[str]:
    names = []
    for raw in path.read_text().splitlines():
        value = raw.split("#", 1)[0].strip()
        if value:
            names.append(value.split()[0])
    return list(dict.fromkeys(names))

def resolve_closure(profile: str, direct: list[str]) -> set[str]:
    # Ask APT's own solver for the exact no-Recommends dependency closure on
    # the current amd64 Trixie indexes; do not reimplement Debian dependency rules.
    output = run(["apt-get", "--simulate", "--no-install-recommends",
                  "--no-install-suggests", "install", *direct])
    closure = set(direct)
    for line in output.splitlines():
        match = re.match(r"^Inst\s+([^\s:]+)(?::[^\s]+)?(?:\s|$)", line)
        if match:
            closure.add(match.group(1))
    if not closure:
        raise ValueError(f"{profile}: APT returned an empty package closure")
    return closure

def main():
    rows = []
    failures = []
    profile_summary = {}
    for profile, path in INPUTS:
        if not path.is_file():
            failures.append(f"missing package list: {path.relative_to(ROOT)}")
            continue
        direct = read_package_list(path)
        try:
            closure = resolve_closure(profile, direct)
        except Exception as exc:
            failures.append(f"{profile}: dependency closure failed: {exc}")
            continue
        profile_summary[profile] = {
            "direct_package_count": len(direct),
            "resolved_closure_count": len(closure),
            "dependency_only_count": len(closure - set(direct)),
            "solver": "apt-get --simulate --no-install-recommends --no-install-suggests",
            "architecture": "amd64",
        }
        for binary in sorted(closure):
            try:
                binary_paras = [fields(p) for p in paragraphs(run(["apt-cache", "show", binary]))]
                if not binary_paras:
                    raise ValueError("no binary metadata")
                # apt-cache show can return multiple versions/architectures. Select
                # the current candidate matching apt-cache policy, not paragraph 0.
                policy = run(["apt-cache", "policy", binary])
                candidate_match = re.search(r"Candidate:\s*(\S+)", policy)
                candidate = candidate_match.group(1) if candidate_match else ""
                if not candidate or candidate == "(none)":
                    raise ValueError(f"APT has no candidate version (policy: {policy.strip()})")
                b = next((p for p in binary_paras if p.get("Version") == candidate), None)
                if b is None:
                    available = sorted({p.get("Version", "") for p in binary_paras})
                    raise ValueError(
                        f"candidate {candidate} is absent from apt-cache show metadata; "
                        f"available versions: {available}"
                    )
                binary_version = b.get("Version", "")
                architecture = b.get("Architecture", "")
                source_field = b.get("Source", "")
                match = re.match(r"^([^\s(]+)(?:\s+\(([^)]+)\))?$", source_field)
                source = match.group(1) if match else binary
                requested_source_version = match.group(2) if match and match.group(2) else binary_version
                source_paras = [fields(p) for p in paragraphs(run(["apt-cache", "showsrc", source]))]
                exact = next((p for p in source_paras if p.get("Version") == requested_source_version), None)
                selected = exact or (source_paras[0] if source_paras else {})
                if not selected:
                    raise ValueError(f"source metadata not found for {source}")
                # apt-cache showsrc may resolve a binary-name alias to a differently
                # named Debian source package. The Source paragraph's Package field
                # is canonical; never retain the lookup alias as the source name.
                canonical_source = selected.get("Package", "").strip()
                if not canonical_source:
                    raise ValueError(
                        f"source metadata for lookup {source} has no canonical Package field"
                    )
                source = canonical_source
                rows.append({
                    "profile": profile,
                    "binary_package": binary,
                    "binary_version": binary_version,
                    "architecture": architecture,
                    "direct_package": binary in direct,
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
    document = {
        "schema_version": 2,
        "distribution": "Debian 13 (trixie)",
        "repository_metadata": "APT binary and source indexes from configured signed repositories",
        "dependency_scope": "APT simulated install closure; Recommends and Suggests excluded",
        "profiles": profile_summary,
        "binary_package_entry_count": len(rows),
        "unique_binary_package_count": len({(r["profile"], r["binary_package"]) for r in rows}),
        "unique_source_package_count": len({r["source_package"] for r in rows}),
        "unresolved_count": len(failures),
        "packages": rows,
        "unresolved": failures,
    }
    output.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    print("Dependency closure: " + ", ".join(
        f"{name}={item['resolved_closure_count']}" for name, item in profile_summary.items()))
    print(f"Mapped {len(rows)} binary package entries to {document['unique_source_package_count']} unique source packages; unresolved: {len(failures)}")
    print(f"Wrote {output}")
    if failures:
        print("\n".join(failures), file=sys.stderr)
        raise SystemExit(1)

if __name__ == "__main__":
    main()
