#!/usr/bin/env python3
"""Security checks for a release-profile M1 rootfs, ESP tree and build info.

Usage: check_release_rootfs.py <rootfs> <esp-tree> <m1-build-info.txt>

Exit 0 only when every release hardening check passes.
"""
import re
import stat
import sys
from pathlib import Path


def fail(msg):
    print(f"FAIL: {msg}")
    return 1


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    rootfs = Path(sys.argv[1])
    esp_tree = Path(sys.argv[2])
    build_info_path = Path(sys.argv[3])
    failures = []

    def check(cond, msg):
        if cond:
            print(f"PASS: {msg}")
        else:
            failures.append(msg)
            print(f"FAIL: {msg}")

    # 1. Account posture: no usable password hash anywhere in /etc/shadow.
    shadow = (rootfs / "etc/shadow").read_text().splitlines()
    root_fields = None
    for line in shadow:
        fields = line.split(":")
        if len(fields) < 2:
            continue
        if fields[0] == "root":
            root_fields = fields
        if not (fields[1].startswith("*") or fields[1].startswith("!")):
            failures.append(f"account {fields[0]} has a usable password hash")
    check(root_fields is not None and root_fields[1] == "*",
          "root password is locked ('*') in /etc/shadow")
    check(not any(f.startswith("account ") for f in failures),
          "no account has a usable password hash")

    # 2. No SSH daemon, host keys or trust.
    # Note: the Debian systemd package owns an empty /etc/ssh/ssh_config.d.
    check(not (rootfs / "usr/sbin/sshd").exists()
          and not (rootfs / "usr/sbin/dropbear").exists(),
          "no sshd/dropbear binary")
    check(not list(rootfs.glob("etc/ssh/ssh_host_*")), "no SSH host keys")
    authorized = list(rootfs.rglob("authorized_keys"))
    check(not authorized, "no authorized_keys files")

    # 3. No test instrumentation.
    for rel in (
        "usr/local/sbin/nexus-m1-probe.sh",
        "etc/systemd/system/nexus-m1-probe.service",
        "etc/systemd/system/nexus-m1-probe.timer",
        "etc/systemd/system/timers.target.wants/nexus-m1-probe.timer",
    ):
        check(not (rootfs / rel).exists(), f"probe artifact absent: {rel}")

    # 4. Console login is masked.
    for unit in ("serial-getty@ttyS0.service", "getty@tty1.service"):
        p = rootfs / "etc/systemd/system" / unit
        check(p.is_symlink() and str(p.readlink()) == "/dev/null",
              f"{unit} is masked to /dev/null")

    # 5. Network update timers are masked.
    for unit in ("apt-daily.timer", "apt-daily-upgrade.timer"):
        p = rootfs / "etc/systemd/system" / unit
        if (rootfs / "lib/systemd/system" / unit).exists():
            check(p.is_symlink() and str(p.readlink()) == "/dev/null",
                  f"{unit} is masked to /dev/null")

    # 6. File modes.
    def mode(rel):
        return stat.S_IMODE((rootfs / rel).stat().st_mode)
    def uid_gid(rel):
        st = (rootfs / rel).stat()
        return st.st_uid, st.st_gid

    check(mode("etc/shadow") == 0o640, "/etc/shadow mode 0640")
    check(mode("etc/gshadow") == 0o640, "/etc/gshadow mode 0640")
    if (rootfs / "root").is_dir():
        check(mode("root") == 0o700, "/root mode 0700")
    check(mode("tmp") & 0o1777 == 0o1777, "/tmp is sticky and world-writable (1777)")
    check(mode("etc/passwd") == 0o644, "/etc/passwd mode 0644")

    # Rootfs checks run before ownership replay on unprivileged hosts, so only
    # enforce numeric ownership when the build ran as root.
    import os
    if os.geteuid() == 0:
        check(uid_gid("etc/shadow") == (0, 42), "/etc/shadow owner root:shadow")
        check(uid_gid("etc/gshadow") == (0, 42), "/etc/gshadow owner root:shadow")
        check(uid_gid("etc/passwd") == (0, 0), "/etc/passwd owner root:root")

    # 7. Boot loader hardening.
    loader = esp_tree / "loader/loader.conf"
    loader_text = loader.read_text() if loader.exists() else ""
    check("editor no" in loader_text, "systemd-boot editor disabled")
    recovery = esp_tree / "loader/entries/nexus-recovery.conf"
    rec_text = recovery.read_text() if recovery.exists() else ""
    check("systemd.unit=rescue.target" in rec_text,
          "recovery boot entry uses rescue.target")
    check(not re.search(r"init=/bin/(ba)?sh|single\b", loader_text + rec_text),
          "no passwordless init=/bin/sh or single boot option")

    # 8. Build metadata must describe a release image.
    info = {}
    for line in build_info_path.read_text().splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            info[k] = v
    check(info.get("image_profile") == "release", "build info: image_profile=release")
    check(info.get("root_account") == "locked", "build info: root_account=locked")
    check(info.get("serial_getty") == "masked", "build info: serial_getty=masked")
    check(info.get("probe") == "absent", "build info: probe=absent")

    if failures:
        print(f"\nRELEASE CHECK FAIL: {len(failures)} failure(s)")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("\nRELEASE CHECK PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
