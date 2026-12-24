# 13 — M1 Bootable Linux Base: Implementation Report

**Milestone:** M1 — Bootable Linux base (see `docs/08-roadmap-and-milestones.md`)  
**Date:** 2026-12-24  
**Branch:** `freebuff/6a54aa7f7a7c738610393750` (fast-forwarded to `context/architecture-and-roadmap` at `d18126e`)  
> **Historical report (superseded in part by [docs/14](14-m1-hardening-and-release-gate.md)).** This document records the original M1 prototype: it used a fixed test password (`nexus`), included the probe in the only profile, and did not run `scripts/build-rootfs.sh` end to end. The hardening change removes the fixed password, makes release the default profile, adds package locking and the release gate, and reruns the build/tests. Use `docs/14` and `docs/evidence/m1-hardening/` for current M1 status and evidence; the original evidence remains in `docs/evidence/m1/` for history.

**Status at the time:** **PASS for the QEMU + OVMF + TCG validation target.** Not yet validated on KVM, physical hardware, or GitHub Actions CI.

## 1. What was built

A reproducible pipeline that builds a bootable x86_64 UEFI disk image from the pinned Debian Stable Minimal foundation and boots it under QEMU with OVMF.

| Artifact | Path |
|---|---|
| Base package list | `config/base/packages.list` |
| Networkd DHCP config | `config/base/networkd/20-wired.network` |
| Boot probe service/timer/script | `config/base/systemd/nexus-m1-probe.{service,timer}`, `config/base/probe/nexus-m1-probe.sh` |
| Rootfs build script | `scripts/build-rootfs.sh` |
| Rootfs configuration script | `scripts/configure-rootfs.sh` |
| ESP + ext4 + GPT image builder | `scripts/build-image.sh`, `scripts/make-gpt.py`, `scripts/make-rootfs-ext4.sh`, `scripts/restore-ownership.py` |
| QEMU/OVMF launcher | `scripts/run-qemu.sh` |
| Host smoke test (probe + login + recovery) | `tests/smoke/qemu_boot_test.py` |
| CI workflow | `.github/workflows/m1-image.yml` |
| Saved evidence | `docs/evidence/m1/` |

The image contains:

- Debian 13.8 (`trixie`) minimal root filesystem, glibc, systemd 257.13 and systemd-sysv.
- Debian Linux LTS kernel `6.12.117+deb13-amd64` with a generated initramfs.
- systemd-boot in a 128 MiB FAT32 EFI System Partition, with two type #1 loader entries: normal boot and `nexus-recovery.conf` (`systemd.unit=rescue.target`).
- ext4 root filesystem mounted read-write from `root=PARTUUID=6e657875-732d-4d31-8000-000000000002`.
- systemd-networkd (DHCP on `eth0`/`en*`), systemd-resolved, systemd-timesyncd, udev, journald.
- A boot probe triggered by a timer, which records kernel, storage, network, input, memory and boot evidence on the serial console.
- A serial getty login on `ttyS0` for automated smoke testing.

Kernel command line: `root=PARTUUID=6e657875-732d-4d31-8000-000000000002 rw console=tty0 console=ttyS0,115200 systemd.show_status=yes systemd.gpt_auto=0`.

`systemd.gpt_auto=0` is required in this image: with GPT auto-discovery enabled, systemd generated an `efi.automount` unit that waited on `/dev/disk/by-diskseq/1-part1`, which never appeared in the QEMU virtio environment, leaving the boot transaction incomplete. The root filesystem is explicitly selected by PARTUUID, so GPT auto-discovery is not needed.

## 2. Pinned inputs and build result

| Input | Value |
|---|---|
| Debian suite | Debian 13.8 `trixie` |
| Debian snapshot | `https://snapshot.debian.org/archive/debian/20261224T083628Z` |
| Kernel package | `linux-image-6.12.117+deb13-amd64` version `6.12.117-1` |
| systemd | `257.13-1~deb13u1` |
| systemd-boot EFI binary sha256 | `5adb30d5e8f56313a0c6a333d2b5512c167f8102e011ff028f468564f77f668d` |
| Installed packages | 149 (list in `docs/evidence/m1/package-manifest.txt`) |
| Image SHA-256 (at build time) | `265509def211c910e9cc72347ddc019fce8e35416f045007b314b166897fde30` |

The image was built by the repository scripts from a rootfs created by mmdebstrap (see section 5 for the exact sandbox environment). QEMU boot tests write to the disk image (read-write guest), so the on-disk image hash changes after a boot; the hash above is for the freshly built image recorded in `out/SHA256SUMS` and `docs/evidence/m1/SHA256SUMS`.

## 3. Verification results

Command run on the host:

```
python3 tests/smoke/qemu_boot_test.py
```

QEMU test conditions: `qemu-system-x86_64 8.2.2`, OVMF 2024.02 (`OVMF_CODE_4M.fd` / `OVMF_VARS_4M.fd`), `-machine q35,accel=tcg -cpu max`, 512 MiB guest RAM, 2 vCPU, virtio-blk disk, virtio-net user-mode networking, virtio keyboard/tablet/rng, no display, serial console captured on stdin/stdout. TCG means no hardware virtualization was used.

Result: **`PASS: all required M1 smoke checks passed`** (exit 0). Full serial log: `docs/evidence/m1/boot-serial.txt`; structured output: `docs/evidence/m1/smoke-test-output.txt`.

| Check | Result | Evidence |
|---|---|---|
| x86_64 UEFI boot via OVMF + systemd-boot | PASS | OVMF loaded, systemd-boot menu shown, kernel started, PID 1 is systemd |
| Kernel / OS | PASS | `6.12.117+deb13-amd64`, Debian GNU/Linux 13 (trixie) |
| Root filesystem | PASS | `ext4`, `rw,relatime`, `/proc/mounts` |
| Storage write/read | PASS | 4 MiB write + readback on `/var/tmp` |
| Network DHCP + gateway | PASS | `enp0s2 10.0.2.15/24`, route via `10.0.2.2`, ping OK |
| DNS + TLS | PASS | `getent hosts deb.debian.org`; HTTPS `curl` to Debian succeeded |
| Input devices | PASS | `/dev/input/event0..5`; keyboard detected in `/proc/bus/input/devices` |
| Failed systemd units | PASS | none |
| Final systemd state | PASS | `running` (checked in interactive post-boot session) |
| Interactive serial login | PASS | `root` login on `ttyS0`; `id` = `uid=0(root)` |
| Recovery path | PASS | `systemctl isolate rescue.target` reaches maintenance prompt; root password accepted; shell works; `exit` returns to the normal login prompt |
| systemd-boot recovery entry | Present | `nexus-recovery.conf` in ESP (`systemd.unit=rescue.target`); automatic UEFI menu selection was not scripted — recovery was exercised from the running system |

Command-line output from the passing run:

```
NEXUS_CHECK input_keyboard=PASS input_nodes=PASS kernel_x86_64=PASS network_dns=PASS
network_gateway=PASS network_link=PASS network_tls=PASS no_failed_units=PASS
pid1_systemd=PASS root_ext4=PASS root_rw=PASS storage_rw=PASS
NEXUS_M1_PROBE_END status=PASS fails=0
```

## 4. Measurements (measured, not estimates)

All measurements below were taken on the QEMU/OVMF TCG configuration described above. They are not hardware or KVM figures.

| Metric | Measured value | Conditions |
|---|---|---|
| Boot time (kernel) | 11.932 s | systemd-analyze, TCG, 2 vCPU |
| Boot time (userspace) | 22.400 s | includes boot probe timer and DHCP; TCG |
| Boot time (total) | **34.332 s** | systemd-analyze, TCG; not representative of KVM/physical hardware |
| Headless base idle memory (settled) | **74,860 kB (~73.1 MiB) used** | 466,784 kB MemTotal, 391,924 kB MemAvailable with 512 MiB guest RAM, after boot, probe finished |
| Headless base memory during probe | 83,456 kB (~81.5 MiB) used | `/proc/meminfo` while probe runs network tests |
| Idle CPU | **98.7% idle** (1.3% busy) | 5 s `/proc/stat` delta in guest after boot |
| Root filesystem content | 347,207,527 bytes (~331.1 MiB) | `du -sb build/rootfs` |
| ESP usage | 48,831,869 bytes (~46.6 MiB) used of 128 MiB | kernel + initrd + systemd-boot + loader entries |
| Root ext4 partition | 768 MiB (with free space) | 768 MiB partition |
| Raw disk image | **940,590,080 bytes (~897 MiB)** | GPT: 1 MiB gap + 128 MiB ESP + 768 MiB root + backup GPT |
| Compressed image size | not measured | follow-up |

Targets from the kickoff: headless base ~300 MB or less — met in this VM by a wide margin (73 MiB idle). Desktop, desktop+IDE and agent measurements belong to M2–M4 and were not measured.

## 5. Environment, workarounds and exact blockers

The session ran in an unprivileged gVisor container (Ubuntu 24.04 userspace):

- UID not 0, `sudo` unavailable (`no_new_privs`), and no apt package installation.
- No `/dev/kvm`, no loop devices, no OVMF/QEMU preinstalled.
- Unprivileged user namespaces and mount namespaces worked, but only a single UID/GID could be mapped.

Workarounds used **only for this sandbox** (none remain in the image):

1. `mmdebstrap` and `debian-archive-keyring` were fetched from the Debian mirror and run in `unshare -Ur` with `--mode=root`, `--skip=chroot/mount/{dev,proc,sys}`, `--dpkgopt=force-not-root`, a `tar --no-same-owner` wrapper, a small `LD_PRELOAD` shim (`scripts/sandbox/fakechown.c`) for chown to unmapped groups, and a temporary chown shim. These are encoded in the constrained path of `scripts/build-rootfs.sh`; `scripts/configure-rootfs.sh` removes the shims before imaging.
2. Because the unprivileged namespace cannot own files as `root:root`, package file ownership was restored from the original 149 `.deb` archives under a locally extracted `fakeroot` before `mke2fs -d` (`scripts/restore-ownership.py`). Ext4 ownership was spot-checked with `debugfs` (`/usr/bin/chage` = 0:42, `/usr/sbin/unix_chkpwd` = 0:42, `/bin/bash` = 0:0).
3. QEMU 8.2.2, OVMF 2024.02, dosfstools, mtools, seabios, ipxe, and required shared libraries were extracted from Ubuntu noble `.deb` packages into `/tmp/tools`; `LD_LIBRARY_PATH`, `QEMU_MODULE_DIR` and `QEMU_DATA_DIR` pointed at those extracted files.
4. The image was built with `scripts/build-image.sh` (with `DEBS_DIR=/tmp/m1-debs`, `FAKEROOT_BIN=/tmp/fakeroot`) and tested with `tests/smoke/qemu_boot_test.py` using the extracted QEMU/OVMF.

What was **not** run here, and how to continue elsewhere:

- `scripts/build-rootfs.sh` was not executed end-to-end as a script in this session. The rootfs it produces is the result of the equivalent mmdebstrap command described above (same suite, snapshot, package list, and sandbox flags); the script packages that invocation. To verify the script itself on a normal host or CI:
  ```
  sudo apt-get update
  sudo apt-get install -y --no-install-recommends mmdebstrap debian-archive-keyring \
      dosfstools mtools e2fsprogs qemu-system-x86 ovmf python3 fakeroot zstd gcc
  sudo env KEYRING_FILE=/usr/share/keyrings/debian-archive-keyring.gpg ./scripts/build-rootfs.sh
  sudo ./scripts/build-image.sh
  python3 tests/smoke/qemu_boot_test.py
  ```
  The CI workflow `.github/workflows/m1-image.yml` runs exactly this sequence on an Ubuntu 24.04 runner; it has not been executed on GitHub yet.
- KVM and physical hardware boot were not tested (no `/dev/kvm` in this environment).
- Automatic selection of the `nexus-recovery.conf` entry in the UEFI menu was not scripted; rescue mode was verified through `systemctl isolate rescue.target` and the recovery entry is present in the ESP.
- Compressed image size, CPU wakeups, and desktop/IDE/agent memory were not measured.

## 6. Known limitations and security notes

- The M1 test image sets root password `nexus` and enables serial console login for automated verification. This is a test configuration only; release images must lock root, use a hardened login policy, and remove the test credential.
- The M1 probe service and timer are included in the Base image as build/test instrumentation; remove them or gate them behind a test profile for production profiles.
- QEMU boot tests modify the disk image because the guest root is mounted read-write; rebuild the image or use a snapshot overlay for repeatable test runs.
- `systemd.gpt_auto=0` is required by the current layout; revisit if a fixed udev/diskseq path is validated.
- Only software TCG timing evidence exists; no hardware acceleration or physical machine claims are made.
- `tests/smoke/qemu_boot_test.py` types into the serial console character-by-character to avoid UART FIFO overrun under TCG; interactive recovery login retries the password up to three times.

## 7. Architecture decisions in this change

- **ADR-0005** replaces the Smithay compositor framework with **Sway (wlroots)** as the v1 compositor and defines Nexus Shell as a separate Wayland client using `wlr-layer-shell`/`xdg-shell` and a compositor adapter over the Sway IPC socket. `CONTEXT.md`, charter, architecture, platform, graphics, roadmap, development context, README, upstream policy, compatibility matrix and decision index were updated together; no active guidance still tells agents to build on Smithay.
- **M0/M1 architecture conflicts fixed:** Smithay vs compositor responsibility, and the M1 build path now has concrete pinned inputs, scripts, CI and a verification test instead of placeholders.
- **Sway vs alternatives:** evidence for package availability came from the Debian 13 (`trixie`) package index on 2026-12-24: `sway 1.10.1-2`, `labwc 0.8.3-1`, `wayfire 0.9.0-5`, `weston 14.0.2-1`, `gnome-shell 48.7`, `plasma-workspace 6.3.6`; Niri, Hyprland and COSMIC were not packaged in trixie.

## 8. Next bounded task

**M2 — minimal graphical desktop (Sway + Nexus Shell), per `docs/08-roadmap-and-milestones.md`**, with the first sub-goal being a QEMU/OVMF Sway session using software rendering (`WLR_RENDERER=pixman`) and a minimal layer-shell client. Before or alongside M2, run the M1 CI workflow on a normal root runner and record the result; keep `scripts/build-rootfs.sh` and CI as the source of truth for the Base image.
