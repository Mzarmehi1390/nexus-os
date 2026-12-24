# NEXUS OS — Agent Operating Contract

> Highest-priority project contract. Read first. If another document conflicts, follow this file and fix the stale document; never blend contradictory architectures.

## Mission

Build a lightweight graphical Linux-based OS for software development and AI agents. v1 includes Nexus Desktop, the real upstream VS Code / Code - OSS workbench, Agent Manager, Agent Orchestrator and Model Center. The goal is a polished usable v1, not a new-kernel experiment or endless research project.

## Locked foundation — do not change without an accepted ADR

| Area | Selected foundation |
|---|---|
| Kernel | Upstream Linux LTS; pin an exact stable patch release per build |
| Base userspace | Debian Stable Minimal, trimmed to Nexus profiles |
| C library / ABI | glibc |
| Init / supervision | systemd |
| Boot | UEFI + systemd-boot |
| First architecture / validation | x86_64; QEMU + OVMF |
| Graphics | Wayland; Smithay (Rust) compositor foundation; XWayland optional compatibility layer |
| Drivers / rendering | Linux DRM/KMS + Mesa; hardware acceleration only on tested devices |
| Input / device discovery | libinput + systemd-udev; libxkbcommon for keyboard handling |
| Desktop IPC | D-Bus; xdg-desktop-portal for sandboxed desktop integration |
| Audio | PipeWire, optional profile |
| Networking | Linux networking + systemd-networkd |
| Filesystem | ext4 initially |
| Packages | Debian APT/dpkg + signed repositories initially |
| Nexus services | Rust |
| IDE | Upstream Code - OSS / VS Code with Electron + Chromium + Node.js retained initially; GTK 3, fontconfig, FreeType, HarfBuzz, NSS and libsecret as required by the pinned build |
| Agent isolation | cgroups v2, namespaces, seccomp-BPF, Linux capabilities and Landlock where supported |
| Build | Pinned Debian build container, pinned toolchains and source revisions |

Nexus is a Linux-based distribution/product, not a new kernel. Do not start a kernel, libc, init system, graphics driver, filesystem, network stack, package manager, browser engine, JavaScript runtime or editor from scratch.

## Engineering autonomy

The implementation agent owns code quality and chooses the best algorithms, data structures and internal design. Do not prescribe trivial coding steps, variable names or file-by-file implementation recipes in project context. Respect the locked architecture and measurable acceptance criteria.

Optimize in this order: correctness/security; measured memory and runtime efficiency; startup/responsiveness; maintainability/upstream compatibility; binary/image size. Avoid unnecessary dependencies, daemons, allocations, copies, polling and duplicate work. Load optional features on demand. Never sacrifice correctness, security, accessibility or required VS Code capabilities for a smaller benchmark.

Performance claims require repeatable measurements against a recorded baseline. No unsupported claims such as "fastest" or "minimum possible RAM".

## Scope and anti-drift rules

- v1 scope is fixed by `docs/08-roadmap-and-milestones.md`. New ideas go to a post-v1 backlog.
- No new architecture alternatives or framework comparisons unless a reproducible blocker triggers an ADR.
- Reopen an accepted decision only for a reproducible blocker, security defect, licensing issue or material regression.
- Each blocker gets at most two focused investigation/implementation iterations. Then choose a supported fallback, explicitly reduce the v1-supported feature subset, or mark the item BLOCKED. Do not research indefinitely.
- Every task maps to one milestone, has measurable acceptance criteria and ends in PASS, BLOCKED or NOT STARTED.
- No task may end only with "continue researching". It must produce an artifact, decision, test result or blocker report.
- Do not repeat completed investigations or re-plan the whole OS at every session.
- Do not add milestones beyond M5 for v1. When M5 passes, freeze features and prepare release.

## Scope protection

- Preserve real VS Code capabilities. No custom lookalike editor and no silent feature removal.
- Use the existing Linux application ecosystem wherever possible.
- Keep the base image minimal. IDE, toolchains, agents and model runtimes/weights are optional packages or profiles.
- Do not run agents or model runtimes in the background unless enabled.
- Agent permissions must be enforced by OS mechanisms, not just UI prompts.
- Do not create a compatibility layer for APIs Linux already provides.
- Keep upstream patches small and isolated.

## Mandatory start of every coding session

1. Read this file and the active milestone.
2. Inspect branch, status, recent commits, tree, CI, tests and existing implementation.
3. Identify the single deliverable and its exit criteria.
4. Reuse existing system components and upstream APIs.
5. Implement a coherent change; add tests and update docs.
6. Measure resource impact when relevant.
7. Report PASS/BLOCKED/NOT STARTED with evidence.

Do not ask the user to re-approve decisions already locked here.

## Truth and reporting

Never claim code, builds, tests, compatibility, security isolation or performance work that was not verified. Every handoff states branch/base commit, milestone, changes, exact commands and results, skipped checks, artifacts/hashes, measurements and conditions, limitations, blocker disposition, and the next bounded task.

## Current repository state

The architecture and roadmap are documented on `context/architecture-and-roadmap`. This is a documentation branch. Unless verified otherwise, do not claim a kernel image, desktop, IDE port, agent platform, CI pipeline or performance baseline exists.

## Current next task

**M1 — Build a reproducible x86_64 UEFI image from the pinned Linux LTS + Debian Stable Minimal foundation, boot it in QEMU/OVMF, and record boot, storage, network, input, recovery, image-size and idle-RAM evidence.** Do not begin desktop or IDE work before M1 passes.