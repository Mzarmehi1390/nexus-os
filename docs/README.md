# Nexus OS Documentation Index

This directory is the project’s technical source of truth. Read in order.

## Product and architecture
1. [Project charter](00-project-charter.md) — goals, invariants, scope, profiles, and measurable definition of lightweight.
2. [Architecture overview](01-architecture-overview.md) — layers, process boundaries, IPC, boot, dependencies, and risks.
3. [Platform and kernel](02-platform-and-kernel.md) — Redox candidate, kernel responsibilities, required OS APIs, compatibility, and performance budgets.
4. [VS Code porting](03-vscode-porting-strategy.md) — upstream preservation, Electron/Chromium/Node dependencies, extension hosts, and acceptance tests.
5. [Graphics and desktop](04-graphics-and-desktop.md) — compositor, shell, rendering, toolkit evaluation, accessibility, and tests.
6. [Agent platform](05-agent-platform.md) — adapters, workflows, scheduling, isolation, models, and credentials.
7. [Storage/network/security](06-storage-networking-security.md) — packages, filesystem, network, threat boundaries, and updates.
8. [Build/test/release](07-build-test-release.md) — reproducibility, CI, test layers, and release gates.
9. [Roadmap](08-roadmap-and-milestones.md) — dependency-ordered milestones and exit criteria.
10. [Development context](09-development-context.md) — contributor and coding-agent handoff rules.
11. [Compatibility matrix](10-compatibility-matrix.md) — evidence-backed platform capability status.
12. [Platform API contracts](11-platform-api-contracts.md) — API semantics that Nexus services must provide.
13. [Threat model](12-security-threat-model.md) — assets, trust boundaries, threats, and mitigations.

## Working documents
- [VS Code dependency inventory](ide/DEPENDENCY-INVENTORY.md)
- [Development work log](development/WORKLOG.md)
- [Upstream dependency policy](development/UPSTREAMS.md)
- [Architecture Decision Records](decisions/README.md)

## Rule

If implementation reality conflicts with a proposal, update the proposal and record the evidence. Never leave outdated architecture documents that imply unimplemented features are working.
