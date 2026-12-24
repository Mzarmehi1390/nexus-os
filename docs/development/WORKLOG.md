# Development Work Log

Append one entry per meaningful development session or milestone. Do not rewrite history; add a correction entry if an earlier report was wrong.

## 2026-12-24 — M1 hardening and release gate (PASS, CI green); M2 specification

- Branch: `freebuff/6a54aa7f7a7c738610393750` (pushed to origin); base commit `d2274be`; hardening commit `831fd9a`. `main` was not changed.
- Goal/milestone: independently verify M1, remove fixed test credentials and release risks, validate CI, fix reproducibility issues, decide M1 release gate, write bounded M2 specification (no M2 implementation).
- Independent verification: inspected committed scripts; ran `scripts/build-rootfs.sh` end-to-end (fixed two sandbox preload bugs: relative path and missing same-path copy inside chroot), clean rootfs rebuild with lock, `scripts/build-image.sh`, release checks, release boot, test-image build, interactive smoke test, and full `scripts/m1-gate.sh`. Previous PASS claims were not reused.
- Security/release changes: default `NEXUS_IMAGE_PROFILE=release` with root locked (`*`), serial/local getty masked, probe absent, APT update timers masked; `test` profile requires explicit `NEXUS_TEST_ROOT_PASSWORD` (≥12 characters, random salt) and release refuses it; removed every default `nexus` password from scripts/config/tests; added `tests/security/check_release_rootfs.py`, `check_package_lock.py`, release boot test, credential-policy negative tests in `scripts/m1-gate.sh`; removed `dosfstools` from guest packages; added 148-package exact lock `config/base/packages.lock`; made `network_tls` mandatory.
- Reproducibility: pinned snapshot `20261224T083628Z`; pinned keyring `debian-archive-keyring 2025.1` deb sha256 `9ea7778e443144ca490668737a8ab22dd3e748bb99e805e22ec055abeb3c7fac` (CI fetches and verifies it); `SOURCE_DATE_EPOCH` now reaches rootfs/initramfs and image builds; mtimes normalized; `mkfs.vfat --invariant`; fixed ext4 hash seed. Clean-copy rebuild produced identical package manifest, kernel sha256 `14159c60…`, initrd sha256 `d469f81a…`, ESP sha256 `fd56ce5e…`. Raw image hash still varies (`6de46964…` vs `c93c39dd…`) because ext4 inode ctime/atime copy build-host metadata.
- Results (local, unprivileged sandbox, QEMU/OVMF TCG): release checks PASS; package lock PASS; credential policy PASS; release boot PASS (multi-user + graphical targets, no failed units, no login/rescue prompt, no probe); test smoke PASS 12/12 incl. TLS; final state `running`; rescue PASS. Release fresh sha256 `c93c39dd37aba42358dd771a90f7d4761992be74aef29017e081f729796e19c2` (940,590,080 bytes); test image ephemeral fresh sha256 `04a6ddab9ef8c961090bc0ad1f412af8e4e670705f527270f04d0e3d0aade9`. Measurements (TCG): boot 10.519 s kernel + 19.618 s userspace = 30.138 s; idle memory 75,324 kB (~73.6 MiB) used; probe-time used 88,512 kB; idle CPU 98.8% idle over 5 s. Rootfs 346,912,683 bytes; 148 packages.
- CI: workflow validated with actionlint 1.7.7; branch pushed; GitHub Actions run `51616801713` at `831fd9a` completed **success** on `ubuntu-24.04` (started 2026-12-24T15:39:48Z, completed 15:42:55Z); all steps passed including normal root `build-rootfs.sh`, `m1-gate.sh`, both QEMU boots and artifact upload. Logs artifact was not downloaded into this workspace; run/step status checked through GitHub API.
- Evidence: `docs/14-m1-hardening-and-release-gate.md`, `docs/evidence/m1-hardening/` (gate log, release/test serial logs, build infos, manifests, hashes, clean-rebuild notes). `docs/13` and `docs/evidence/m1/` marked historical; old hardcoded test password must not be used.
- Known limitations: no KVM or physical hardware test (TCG timings only); ext4 inode timestamps prevent bit-identical raw image hashes; release rescue requires out-of-band access; recovery boot entry not auto-selected via UEFI menu; QEMU tests modify disk image read-write; compressed image size, CPU wakeups, KVM/physical timings not measured. No hard blocker for M1; CI is green.
- M2 specification: `docs/15-m2-implementation-spec.md` (Sway 1.10.1, Nexus Shell GTK4 + gtk4-layer-shell in Rust, D-Bus compositor adapter, panel/launcher/window/workspace/settings, input/display, portals, clipboard, XWayland, crash recovery, 18 test cases and performance budgets). M2 is not implemented.
- Next bounded task: implement M2 per `docs/15-m2-implementation-spec.md`; do not start M3 before M2 passes.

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
