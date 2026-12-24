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

## Documentation

The detailed architecture, development context, decision records, subsystem specifications, compatibility requirements, roadmap, and contribution rules are maintained on the `context/architecture-and-roadmap` branch.

Start here:
- `docs/00-project-charter.md`
- `docs/01-architecture-overview.md`
- `docs/02-platform-and-kernel.md`
- `docs/03-vscode-porting-strategy.md`
- `docs/04-graphics-and-desktop.md`
- `docs/05-agent-platform.md`
- `docs/06-storage-networking-security.md`
- `docs/07-build-test-release.md`
- `docs/08-roadmap-and-milestones.md`
- `docs/09-development-context.md`
- `docs/decisions/README.md`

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
