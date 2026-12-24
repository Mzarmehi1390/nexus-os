# Nexus OS

**Nexus OS is an independent, lightweight, AI-native operating system project.**

The project aims to combine:
- A minimal operating-system foundation.
- A native graphical desktop and developer workspace.
- A VS Code-derived IDE that preserves the capabilities of the upstream product.
- A native Agent Manager and Agent Orchestrator.
- Installable local and remote AI model runtimes.

## Project status

**Status: Architecture and feasibility research. No production OS implementation is claimed yet.**

The repository was empty at project initialization. The first development milestone is to establish verifiable architecture decisions, feasibility spikes, acceptance criteria, and a reproducible build process before implementing major subsystems.

## Start here

- [Coding-agent and contributor context](CONTEXT.md)
- [Complete documentation index](docs/README.md)
- [Project charter](docs/00-project-charter.md)
- [Architecture overview](docs/01-architecture-overview.md)
- [Platform and kernel](docs/02-platform-and-kernel.md)
- [VS Code porting strategy](docs/03-vscode-porting-strategy.md)
- [Graphics and desktop](docs/04-graphics-and-desktop.md)
- [Agent platform](docs/05-agent-platform.md)
- [Storage, networking, and security](docs/06-storage-networking-security.md)
- [Build, test, and release](docs/07-build-test-release.md)
- [Roadmap and milestones](docs/08-roadmap-and-milestones.md)
- [Development handoff](docs/09-development-context.md)
- [Compatibility matrix](docs/10-compatibility-matrix.md)
- [Platform API contracts](docs/11-platform-api-contracts.md)
- [Security threat model](docs/12-security-threat-model.md)
- [Architecture Decision Records](docs/decisions/README.md)

## Non-negotiable engineering principles

1. Measure resource use; do not make unsupported "tiny" or "fastest" claims.
2. Preserve VS Code capabilities through explicit compatibility tests; do not silently drop features.
3. Keep the idle OS small by making optional components demand-loaded and independently packaged.
4. Prefer proven, reusable components over rewriting mature subsystems without measurable benefit.
5. Keep kernel responsibilities minimal; place drivers and services in isolated user-space processes where practical.
6. Every milestone must have a runnable artifact, tests, benchmarks, and documented limitations.
7. Do not claim hardware, API, extension, or model support until it has been tested on the stated target.

## Initial target

The first target is x86_64 UEFI in QEMU/OVMF, followed by a small, explicitly listed set of physical machines. Additional architectures are out of scope until the first target is stable.
