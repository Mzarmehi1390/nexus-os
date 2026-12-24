# 09 — Development Context (Agent/Contributor Handoff)

This file is the durable handoff context for humans and coding agents. Read it before changing architecture or implementation.

## 1. Current repository state

- Repository: `Mzarmehi1390/nexus-os`
- Documentation branch: `context/architecture-and-roadmap`
- Initial repository state: empty.
- Initial commit: project README on the default branch.
- Current work: architecture and engineering baseline documentation.
- OS implementation: not started.
- Kernel fork: not created.
- VS Code fork: not created.
- Agent Manager/Orchestrator implementation: not created.
- CI/build pipeline: not implemented unless separately verified in the repository.

Never infer that a component exists because it appears in the proposed directory tree.

## 2. Product intent

Build a genuinely lightweight independent operating system for software development and AI-agent workflows. It must include a graphical desktop, a VS Code-derived IDE, Agent Manager, Agent Orchestrator, and installable AI runtimes.

The IDE is not allowed to become a feature-poor custom editor. Preserve upstream VS Code capabilities through a compatibility matrix and tested porting work.

## 3. Current architecture hypothesis

- Independent OS foundation: Redox OS is the current candidate.
- Kernel approach: reuse and maintain an upstream microkernel; do not write a new kernel in the first phase.
- Initial architecture: x86_64 UEFI, QEMU/OVMF.
- Main implementation language for Nexus native services: Rust.
- C/C++ toolchain and relibc compatibility are required for ecosystem ports.
- VS Code: Code - OSS source fork/adaptation; keep Electron/Chromium initially if required.
- Node.js local extension host is a major dependency and must be proven.
- Native desktop and agent applications must remain independent of the IDE.
- Models are optional packages and must not be included in the minimal image by default.

These are proposals until accepted through ADRs and feasibility evidence.

## 4. Required reading order

1. `docs/00-project-charter.md`
2. `docs/01-architecture-overview.md`
3. `docs/02-platform-and-kernel.md`
4. `docs/03-vscode-porting-strategy.md`
5. `docs/04-graphics-and-desktop.md`
6. `docs/05-agent-platform.md`
7. `docs/06-storage-networking-security.md`
8. `docs/07-build-test-release.md`
9. `docs/08-roadmap-and-milestones.md`
10. `docs/decisions/README.md`

## 5. Mandatory workflow before coding

1. Inspect the complete repository tree, current branch, working tree, and latest commit.
2. Read this file and the relevant subsystem specification.
3. Identify the exact milestone and acceptance criteria.
4. Inspect upstream source and pin the commit/version being changed.
5. Check existing tests, CI, build scripts, and architecture constraints.
6. Write or update an ADR if the change affects architecture, ABI, security, dependencies, or compatibility.
7. Implement a coherent vertical slice, not an arbitrary collection of unrelated edits.
8. Add tests and update documentation in the same change.
9. Run formatting, lint, unit, integration, and build checks that are available.
10. Report commands run, results, skipped checks, risks, changed files, and next milestone.

## 6. Mandatory reporting format

Every development handoff must include:
- Branch and base commit.
- Goal and milestone.
- Changes made.
- Design decisions and reasons.
- Tests executed with exact commands.
- Test results (pass/fail/not run).
- Build artifacts and hashes if produced.
- Resource measurements and test conditions if performance changed.
- Known limitations and unresolved risks.
- Next concrete task.

## 7. Rules for coding agents

- Do not rewrite architecture based on preference alone.
- Do not change upstream dependencies without pinning versions and explaining the change.
- Do not remove VS Code functionality to simplify the port.
- Do not claim a port works without running it on Nexus or a clearly labeled intermediate target.
- Do not weaken permission checks to make an agent demo pass.
- Do not place secrets in source, logs, prompts, or test fixtures.
- Do not add large model files to Git.
- Do not introduce a dependency without checking license, maintenance, target support, and footprint.
- Do not merge a failing build unless the failure is understood and explicitly accepted.
- Prefer small, reviewable commits and keep generated artifacts out of source control.

## 8. Context update rule

At the end of every milestone, update:
- current status in this file,
- roadmap milestone status,
- relevant ADRs,
- compatibility matrices,
- benchmark reports,
- known issues,
- next handoff task.

This document is the project memory; chat history is not the source of truth.
