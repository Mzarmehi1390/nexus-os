# NEXUS OS — Agent Context

> Read this file before making any change. The detailed source of truth is in `docs/`.

## Project state (2026-12-24)

- Repository was empty at initialization.
- Current documentation branch: `context/architecture-and-roadmap`.
- This branch contains the initial architecture, requirements, ADRs, compatibility matrix, development workflow, and roadmap.
- **No operating-system implementation is claimed.**
- No Redox fork is checked in.
- No VS Code fork or port is checked in.
- No Nexus desktop, Agent Manager, Orchestrator, or Model Center implementation is checked in.
- No build, boot, compatibility, or performance test has yet been run by this project.

## Product objective

Build a genuinely lightweight, independent, x86-64-first OS for software development and AI agents. It must provide a graphical desktop, a VS Code-derived IDE, a native Agent Manager, a native Agent Orchestrator, and optional installable model runtimes.

The IDE must preserve upstream VS Code capabilities. Do not replace it with a smaller editor or remove features just to make the port easier. Keep Electron/Chromium/Node.js initially if necessary; optimize or replace components only after compatibility tests prove equivalent behavior.

## Architecture hypothesis

- OS base candidate: Redox OS, subject to feasibility gates.
- Kernel: reuse an upstream microkernel; do not write a new kernel for the first release.
- First target: x86_64 UEFI, QEMU + OVMF.
- Nexus native services: Rust-first.
- C/C++ and relibc compatibility: required for ecosystem ports.
- IDE: Code - OSS / upstream VS Code source fork with a Nexus platform backend.
- Local Node.js extension host: required desktop capability to prove.
- Models and language toolchains: optional packages, not part of the minimal image.
- Security: default-deny agent permissions, workspace-scoped capabilities, resource limits.

## Mandatory reading

1. `docs/00-project-charter.md`
2. `docs/01-architecture-overview.md`
3. `docs/02-platform-and-kernel.md`
4. `docs/03-vscode-porting-strategy.md`
5. `docs/04-graphics-and-desktop.md`
6. `docs/05-agent-platform.md`
7. `docs/06-storage-networking-security.md`
8. `docs/07-build-test-release.md`
9. `docs/08-roadmap-and-milestones.md`
10. `docs/09-development-context.md`
11. `docs/10-compatibility-matrix.md`
12. `docs/11-platform-api-contracts.md`
13. `docs/12-security-threat-model.md`
14. `docs/decisions/README.md`

## Before implementation

- Inspect repository, branch, status, history, tests, and CI.
- Identify milestone and acceptance criteria.
- Pin all upstream commits.
- Prove Redox boot and basic devices in QEMU before creating a large fork.
- Probe process, pthread, mmap, dynamic linking, sockets, TLS, file watchers, PTY, Node.js, Electron, and Chromium before promising IDE support.
- Record every architecture-changing decision in an ADR.
- Do not claim compatibility without a test on the target.
- Keep model files, secrets, and generated binaries out of Git.

## Required completion report

State branch/base commit, milestone, changed files, exact tests/commands and results, skipped checks, artifacts/hashes, measurements, limitations, risks, and next task.

## Current next task

**M1 — Upstream baseline and feasibility lab.** Pin the current Redox revision, reproduce its documented build, boot x86_64 UEFI in QEMU/OVMF, capture logs and baseline resource use, and fill the compatibility matrix. Do not start a full IDE port before the Node.js/Electron/Chromium feasibility report exists.
