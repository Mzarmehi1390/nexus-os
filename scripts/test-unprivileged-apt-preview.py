#!/usr/bin/env python3
"""Exercise APT simulation as an ordinary user; this script never mutates packages."""
from __future__ import annotations

import json
import os
import sys

from nexus.system.apt_preview import AptPreviewService


def main() -> int:
    if os.geteuid() == 0:
        print("refusing to run the unprivileged preview check as root", file=sys.stderr)
        return 2

    preview = AptPreviewService(timeout_seconds=45).preview("install", ("curl",))
    print(json.dumps({
        "operation": preview.operation,
        "requested": list(preview.requested),
        "change_count": len(preview.changes),
        "summary": preview.summary,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
