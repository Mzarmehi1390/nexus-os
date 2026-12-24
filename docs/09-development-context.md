# 09 — Development Handoff and Agent Rules

## Source of truth
1. `CONTEXT.md` is the highest-priority contract.
2. `docs/00-project-charter.md` defines product scope.
3. `docs/01-architecture-overview.md` and `docs/02-platform-and-kernel.md` define architecture.
4. `docs/08-roadmap-and-milestones.md` defines the finite v1 plan.
5. Subsystem docs define acceptance details.

If documents conflict, follow `CONTEXT.md`, fix the stale document in the same task and do not invent a hybrid architecture.

## Locked technology decisions
Linux LTS + Debian Stable Minimal + glibc + systemd + UEFI/systemd-boot + x86_64 + Wayland + Sway (wlroots) + DRM/KMS + Mesa + libinput + systemd-udev + D-Bus + ext4 + APT/dpkg. Nexus-native services use Rust. IDE is upstream Code - OSS/VS Code with Electron/Chromium/Node.js retained. Agent isolation uses cgroups v2, namespaces, seccomp-BPF, capabilities and Landlock where supported.

Do not propose Redox, a new microkernel, new libc, custom init, custom filesystem, custom network stack, custom browser engine or custom editor as v1 foundations.

## Current state
M1 headless Base image code exists (`scripts/`, `config/base/`, `tests/smoke/`, `.github/workflows/m1-image.yml`). A Debian 13.8 trixie + Linux 6.12.117 LTS + systemd-boot + ext4 x86_64 UEFI image was built and boot-verified in QEMU/OVMF (TCG). See `docs/13-m1-bootable-base.md` and `docs/evidence/m1/` for commands, results, measurements and limitations. Automated tests: `tests/smoke/qemu_boot_test.py` (passed in the recorded session). Not yet verified: GitHub Actions run, KVM/OVMF acceleration, physical hardware. Not implemented: desktop/M2, real VS Code/M3, agent platform/M4, release engineering/M5. Always re-verify from the current tree before claiming status.

## Session procedure
Read `CONTEXT.md` and active milestone; inspect branch/status/history/tree/CI/tests; work on one milestone deliverable; reuse upstream projects and existing code; let the implementation agent choose efficient algorithms and internal code structure; add tests and update docs; measure resource changes when relevant; end with PASS/BLOCKED/NOT STARTED and evidence.

## Anti-drift
No speculative architecture exploration, repeated full-project replanning, unapproved v1 scope expansion or task whose only output is "more research". Maximum two focused attempts for a blocker; then choose a supported fallback or mark it blocked/out of v1. No milestones beyond M5 for v1. Do not remove required VS Code features or weaken security to make a demo pass.

## Mandatory handoff report
Branch/base commit; milestone; changed files; exact tests/commands and results; build artifact hashes; measured RAM/CPU/boot/image size and conditions; limitations; blocker disposition; next task and exit criterion.

## Context maintenance
After each milestone, update this file, `CONTEXT.md`, roadmap status, compatibility matrix, relevant ADRs, known issues and benchmark report. Chat history is not the source of truth.