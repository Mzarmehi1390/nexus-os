# Nexus OS

**Nexus OS is a lightweight Linux-based graphical operating system for software development and AI agents.**

It combines a custom desktop, the real upstream VS Code / Code - OSS workbench, Agent Manager, Agent Orchestrator and optional model runtimes.

## Project status

**Status: M1 is PASS on the QEMU/OVMF (TCG) release gate; GitHub Actions CI is green.** The headless Base image (Debian 13.8 + Linux 6.12 LTS + systemd + systemd-boot + ext4) builds from the pinned snapshot and package lock, boots in QEMU/OVMF, and has a release profile with root locked and no test credential. The explicit test profile uses an ephemeral random password only. Desktop, real VS Code, Agent Manager/Orchestrator, Model Center, KVM and physical hardware support are **not implemented or verified yet**. See the [M1 hardening and release gate report](docs/14-m1-hardening-and-release-gate.md) for current evidence, limitations and exact commands, and the [M2 specification](docs/15-m2-implementation-spec.md) (not implemented). The [original M1 prototype report](docs/13-m1-bootable-base.md) is historical.

## Start here
- [Agent operating contract](CONTEXT.md)
- [Documentation index](docs/README.md)
- [Project charter](docs/00-project-charter.md)
- [Architecture overview](docs/01-architecture-overview.md)
- [Kernel and prerequisites](docs/02-platform-and-kernel.md)
- [VS Code preservation](docs/03-vscode-porting-strategy.md)
- [Graphics and desktop](docs/04-graphics-and-desktop.md)
- [Agent platform](docs/05-agent-platform.md)
- [Storage, networking and security](docs/06-storage-networking-security.md)
- [Build, test and release](docs/07-build-test-release.md)
- [Finite v1 roadmap](docs/08-roadmap-and-milestones.md)
- [Development handoff](docs/09-development-context.md)
- [Compatibility matrix](docs/10-compatibility-matrix.md)
- [Platform API contracts](docs/11-platform-api-contracts.md)
- [Security threat model](docs/12-security-threat-model.md)
- [M1 bootable base report (historical)](docs/13-m1-bootable-base.md)
- [M1 hardening and release gate report](docs/14-m1-hardening-and-release-gate.md)
- [M2 implementation specification](docs/15-m2-implementation-spec.md)
- [Architecture decisions](docs/decisions/README.md)

## Locked foundation
Linux LTS + Debian Stable Minimal + glibc + systemd + UEFI/systemd-boot + x86_64 + Wayland/Sway (wlroots) + DRM/KMS/Mesa + libinput + D-Bus + ext4 + APT/dpkg. Nexus-native services use Rust. The IDE retains upstream Code - OSS/VS Code, Electron, Chromium and Node.js. Agent isolation uses Linux cgroups v2, namespaces, seccomp-BPF, capabilities and Landlock where supported.

## Engineering principles
1. Reuse mature upstream components; do not rebuild foundational OS infrastructure.
2. Keep the base image minimal and optional workloads demand-loaded.
3. Preserve VS Code capabilities; do not silently replace or remove features.
4. Optimize based on repeatable memory, CPU, boot and responsiveness measurements.
5. Keep agent permissions default-deny and OS-enforced.
6. Follow the finite M0–M5 v1 roadmap; new ideas go to post-v1.
7. Never claim support or performance without test evidence.

## Initial target
x86_64 UEFI in QEMU/OVMF, followed by a small explicitly tested hardware list.