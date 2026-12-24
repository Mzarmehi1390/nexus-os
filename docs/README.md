# Nexus OS Documentation Index

Read `../CONTEXT.md` first. It is the highest-priority agent contract. The architecture baseline is Linux LTS + Debian Stable Minimal; this is not a Redox project.

## Product and architecture
1. [Project charter](00-project-charter.md) — goals, invariants, scope, profiles and measurable definition of lightweight.
2. [Architecture overview](01-architecture-overview.md) — layers, process boundaries, IPC and performance principles.
3. [Kernel and prerequisites](02-platform-and-kernel.md) — Linux LTS, Debian userspace, named upstream components and build prerequisites.
4. [VS Code preservation](03-vscode-porting-strategy.md) — upstream workbench, Electron/Chromium/Node and acceptance tests.
5. [Graphics and desktop](04-graphics-and-desktop.md) — Wayland, Sway (wlroots) compositor, Nexus Shell, rendering and accessibility.
6. [Agent platform](05-agent-platform.md) — adapters, workflows, scheduling, isolation, models and credentials.
7. [Storage/network/security](06-storage-networking-security.md) — ext4, APT/dpkg, networking, trust boundaries and updates.
8. [Build/test/release](07-build-test-release.md) — reproducibility, CI, tests and release gates.
9. [Finite v1 roadmap](08-roadmap-and-milestones.md) — M0–M5 deliverables and hard exit criteria.
10. [Development handoff](09-development-context.md) — contributor and coding-agent rules.
11. [Compatibility matrix](10-compatibility-matrix.md) — evidence-backed platform status.
12. [Platform API contracts](11-platform-api-contracts.md) — APIs provided by Nexus services.
13. [Threat model](12-security-threat-model.md) — assets, trust boundaries and mitigations.
14. [M1 bootable base report (historical)](13-m1-bootable-base.md) — original prototype image, build/test commands, QEMU/OVMF evidence, measurements and limitations.
15. [M1 hardening and release gate report](14-m1-hardening-and-release-gate.md) — independent validation, release/test profiles, credential removal, security checks, package lock, reproducibility, CI result and M1 gate status.
16. [M2 implementation specification](15-m2-implementation-spec.md) — bounded Sway + Nexus Shell specification, dependencies, work packages, acceptance tests and budgets (not implemented).

## Working documents
- [VS Code dependency inventory](ide/DEPENDENCY-INVENTORY.md)
- [Development work log](development/WORKLOG.md)
- [Upstream dependency policy](development/UPSTREAMS.md)
- [Architecture Decision Records](decisions/README.md)

## Rule
If implementation reality conflicts with a proposal, update the proposal and record evidence. Never leave contradictory architecture guidance.