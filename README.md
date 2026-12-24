# Nexus OS

**Nexus OS is a lightweight Linux-based graphical operating system for software development and AI agents.**

It combines a custom desktop, the real upstream VS Code / Code - OSS workbench, Agent Manager, Agent Orchestrator and optional model runtimes.

## Project status

**Status: architecture and documentation baseline.** This repository branch does not yet prove that a bootable Nexus image, desktop, IDE port, agent platform, CI pipeline or performance baseline exists. Check the milestone reports before assuming implementation status.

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
- [Architecture decisions](docs/decisions/README.md)

## Locked foundation
Linux LTS + Debian Stable Minimal + glibc + systemd + UEFI/systemd-boot + x86_64 + Wayland/Smithay + DRM/KMS/Mesa + libinput + D-Bus + ext4 + APT/dpkg. Nexus-native services use Rust. The IDE retains upstream Code - OSS/VS Code, Electron, Chromium and Node.js. Agent isolation uses Linux cgroups v2, namespaces, seccomp-BPF, capabilities and Landlock where supported.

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