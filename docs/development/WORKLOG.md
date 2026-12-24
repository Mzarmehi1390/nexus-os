# Development Work Log

Append one entry per meaningful development session or milestone. Do not rewrite history; add a correction entry if an earlier report was wrong.

## 2026-12-24 — Documentation baseline

- Branch: `context/architecture-and-roadmap`
- Starting repository state: empty.
- Added project charter, architecture, platform/kernel requirements, VS Code porting plan, graphics/desktop plan, agent platform plan, storage/network/security plan, build/test/release plan, roadmap, development handoff, ADRs, compatibility matrix, platform API contracts, threat model, and dependency inventory.
- No OS code was implemented.
- No Redox build was run.
- No VS Code port was attempted.
- No performance measurements were taken.
- Redox remains a proposed initial base pending a feasibility spike.
- x86_64 UEFI is accepted as the first prototype target.
- VS Code capability preservation is an accepted product requirement.

## Entry template

## 2026-12-24 — Compositor decision correction and M1 bootable Base

- Branch: `freebuff/6a54aa7f7a7c738610393750` (fast-forwarded to `context/architecture-and-roadmap` at `d18126e`).
- Goal/milestone: M0 architecture lock (compositor review) and M1 bootable Linux Base.
- Architecture decision: ADR-0005 accepts Sway (wlroots) from Debian Stable as the v1 compositor and defines Nexus Shell as a separate Wayland client (layer-shell/xdg-shell, Sway IPC behind a compositor adapter). Smithay, Niri, labwc, Wayfire, Hyprland and COSMIC were evaluated; Niri/Hyprland/COSMIC are not packaged in Debian 13 trixie, and a custom Smithay compositor would duplicate a mature stack without a documented benefit. Updated `CONTEXT.md`, README, charter, architecture, platform, graphics, roadmap, development context, upstream policy, compatibility matrix and decision index so no active document still names Smithay as the v1 compositor.
- M1 implementation: `config/base/` (package list, DHCP networkd config, boot probe service/timer/script), `scripts/build-rootfs.sh`, `scripts/configure-rootfs.sh`, `scripts/build-image.sh`, `scripts/make-gpt.py`, `scripts/make-rootfs-ext4.sh`, `scripts/restore-ownership.py`, `scripts/run-qemu.sh`, `scripts/sandbox/` (sandbox-only build helpers), `tests/smoke/qemu_boot_test.py`, `.github/workflows/m1-image.yml`.
- Pinned inputs: Debian 13.8 (`trixie`) snapshot `https://snapshot.debian.org/archive/debian/20261224T083628Z`; `linux-image-6.12.117+deb13-amd64` 6.12.117-1; systemd/systemd-boot 257.13-1~deb13u1; 149 packages; image sha256 `265509def211c910e9cc72347ddc019fce8e35416f045007b314b166897fde30` (fresh build).
- Build: rootfs built with mmdebstrap minbase + package list in an unprivileged single-ID user namespace (sandbox workarounds: `--skip=chroot/mount/{dev,proc,sys}`, `--dpkgopt=force-not-root`, `tar --no-same-owner`, temporary chown shim/preload removed before imaging); image assembled by `scripts/build-image.sh` (128 MiB FAT32 ESP + 768 MiB ext4 + deterministic GPT; ownership restored from 149 `.deb` archives under fakeroot). QEMU/OVMF/dosfstools/mtools were extracted from Ubuntu noble debs into `/tmp/tools` because the sandbox has no root, no apt install and no `/dev/kvm`.
- Tests: `python3 tests/smoke/qemu_boot_test.py` — PASS on QEMU 8.2.2 + OVMF 2024.02, `q35`, `accel=tcg`, 512 MiB RAM, 2 vCPU, virtio devices, user-mode network. Probe checks PASS: kernel x86_64, PID1 systemd, ext4 rw root, 4 MiB storage write/read, DHCP 10.0.2.15/24, gateway ping, DNS, HTTPS client, `/dev/input/event*` + virtio keyboard, no failed units, probe status PASS. Interactive serial root login PASS; final `systemctl is-system-running` = `running`; `systemctl isolate rescue.target` maintenance prompt/shell/exit PASS.
- Fixes found by testing: (1) `systemd.gpt_auto=0` on the kernel command line removes a pending `efi.automount` job waiting for `/dev/disk/by-diskseq/1-part1`; (2) the boot probe is timer-triggered because a service wanted by `multi-user.target` extended the boot transaction; the probe records systemd state during the transaction as information only and the host test checks final state; (3) `systemd_pager`/no-pager and slow serial typing in the smoke test avoid pager hangs and UART input overrun.
- Measurements (QEMU/OVMF TCG, not hardware/KVM): boot 11.932 s kernel + 22.400 s userspace = 34.332 s (`systemd-analyze`); idle headless memory ~74,860 kB (~73.1 MiB) used with 512 MiB guest after boot (probe-time 83,456 kB); idle CPU 98.7% idle over 5 s guest `/proc/stat`; rootfs content 347,207,527 bytes (~331.1 MiB); ESP content 48,831,869 bytes of 128 MiB; raw image 940,590,080 bytes (~897 MiB). Evidence in `docs/evidence/m1/` and `docs/13-m1-bootable-base.md`.
- Not run / limitations: `scripts/build-rootfs.sh` was not executed end-to-end as a script in this session (the equivalent mmdebstrap command was run manually; the image build and smoke test scripts were run directly); GitHub Actions workflow not run; no KVM or physical hardware boot; UEFI menu selection of `nexus-recovery.conf` not automated (rescue tested from running system); compressed image size not measured; root password `nexus` and serial login are M1 test-only; QEMU boot modifies the read-write test image; TCG timings are not representative of hardware.
- Next task: run the M1 CI workflow on a normal root runner and record the result; then M2 (Sway + Nexus Shell with `WLR_RENDERER=pixman`) per ADR-0005 and `docs/08-roadmap-and-milestones.md`.

### YYYY-MM-DD — Short title
- Branch:
- Base commit:
- Goal/milestone:
- Changes:
- Tests/commands:
- Results:
- Measurements:
- Known limitations:
- Risks:
- Next task:


## 2026-12-24 — Architecture decision correction

- The initial Redox candidate proposal was superseded by ADR-0004.
- Selected v1 foundation: upstream Linux LTS + Debian Stable Minimal + glibc + systemd.
- Updated core architecture, kernel prerequisites, VS Code strategy, graphics, security, build process, compatibility matrix and finite M0–M5 roadmap.
- This remains documentation-only work. No Linux image, kernel build, desktop, IDE or performance benchmark is claimed.
- Next bounded task: M1 bootable Linux base in QEMU/OVMF.
