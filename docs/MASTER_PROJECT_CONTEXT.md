# Nexus OS — Master AI Project Context

**Version:** 1.0.0  
**Status:** Canonical project context — active source of truth for AI contributors  
**Repository:** `Mzarmehi1390/nexus-os`  
**Visibility:** Private  
**Project type:** Hybrid Linux-based desktop operating system  
**Purpose of this file:** Give any AI coding agent enough durable context to understand Nexus OS and continue engineering work without requiring the user to paste a long project prompt.

> **Mandatory:** Read this entire file before planning or changing the project. Then inspect the live repository. This document explains the intended product and rules; the actual repository, current branch, code, tests, and CI define what has really been implemented.

---

## 1. What Nexus OS is

Nexus OS is an independent, professional, Linux-based desktop operating system. It is intended to combine the mature hardware and kernel ecosystem of Linux with a distinctive desktop experience, a deeply integrated software-development environment, defensive cybersecurity and system/network tools, and an optional AI assistant that can understand and help operate the system under strict permissions.

Nexus OS is **not** intended to be merely another Linux distribution with a wallpaper, icon pack, and theme. Its value must come from the quality and integration of its desktop shell, system services, developer workflows, security model, optional AI capabilities, reliability, and performance.

The Linux kernel is the foundation. Nexus-specific innovation is primarily built in user space: platform services, desktop experience, applications, developer tooling, system integration, and optional AI.

### Product ambition

Build a system that feels cohesive, polished, fast, dependable, and professional. The target interaction quality is comparable to leading commercial desktop operating systems, while Nexus must have its own identity and implementation. Do not copy proprietary source code, assets, branding, or protected designs.

The OS must serve both advanced technical users and ordinary desktop users. It should remain understandable and usable rather than becoming a collection of disconnected developer tools.

## 2. Who the product is for

Primary audiences:
- Software developers, application engineers, and systems programmers.
- DevOps, infrastructure, and system administrators.
- Network engineers.
- Defensive cybersecurity practitioners and learners.
- Advanced Linux users.
- General desktop users who want a polished, reliable computer.

Core use cases:
- Everyday desktop computing, files, applications, media, settings, and peripherals.
- Software development: source control, terminals, editors/IDEs, compilers, SDKs, build systems, debugging, profiling, and reproducible environments.
- System administration: services, logs, processes, storage, networking, and troubleshooting.
- Defensive security: diagnostics, traffic analysis, auditing, vulnerability assessment, log analysis, sandboxing, and isolated labs.
- Optional AI assistance for explanations, system understanding, documentation search, development help, and carefully authorized system actions.

## 3. Product experience and desktop

The desktop should feel like a complete, coherent operating environment—not a loose collection of applications.

Expected platform capabilities include:
- A polished desktop shell and global menu/status area.
- Dock, launcher, and application management.
- File manager.
- Global search, including applications, files, settings, and relevant system information.
- Window overview/task switching and virtual desktops.
- Control Center and Notification Center.
- System Settings.
- Integrated terminal and useful system utilities.
- Consistent keyboard shortcuts, window behavior, notifications, and application conventions.
- Light/dark appearance, localization, accessibility, and configurable behavior.

### Visual and interaction quality

Aim for premium visual quality, smooth motion, clear hierarchy, and responsive interaction. A macOS-like level of polish is a quality reference, not a request to clone macOS.

Use GPU acceleration when it improves the experience. Avoid wasteful redraws, unnecessary background animation, excessive blur, glow, or effects that reduce readability. Support reduced motion and accessibility. Visual effects must not compromise responsiveness, battery life, or clarity.

A feature is not complete merely because a screenshot looks attractive: interactions, keyboard behavior, resizing, multiple displays, failure states, accessibility, and real performance must also be considered.

## 4. Core product requirements

These are product expectations, not claims that the features already exist.

### 4.1 General operating system
- Boot, login, session management, shutdown, restart, and recovery.
- Reliable storage, files, permissions, networking, audio, display, input, and peripheral support.
- Install, update, remove, and recover system software through a coherent system model.
- Useful system settings, notifications, search, logs, and diagnostics.
- Predictable behavior when optional components fail or are disabled.

### 4.2 Developer platform
- High-quality terminal and shell workflows.
- Git and repository integration.
- Toolchain and SDK management.
- Common compilers, interpreters, build tools, debuggers, and profilers.
- IDE/editor integration.
- Containers and virtual machines where appropriate.
- Reproducible project environments and clear documentation.
- Useful diagnostics for builds, dependencies, processes, and resource use.

Do not install every available development tool into the base image by default. Prefer a clean base and discoverable, manageable developer environments.

### 4.3 Defensive security and system tools
- System and network diagnostics.
- Process, service, log, and resource inspection.
- Authorized security auditing and vulnerability assessment.
- Traffic analysis and network troubleshooting.
- Sandboxed applications and isolated virtual labs.
- Clear permission and authorization controls.

Keep security functionality defensive, authorized, and appropriately isolated. Do not design features that bypass authorization or expose the host unnecessarily.

### 4.4 Performance and reliability
Performance is a core product quality, not a marketing claim. Measure before optimizing and compare like-for-like workloads.

Track, when applicable:
- Boot and shutdown time.
- Idle and workload CPU use.
- Memory footprint and pressure.
- Application launch latency.
- Desktop frame times and input responsiveness.
- Storage and network performance.
- Power use on laptops.
- Background service overhead.
- Build times and developer-workflow responsiveness.

Every benchmark must record hardware, software revision, configuration, workload, method, repetitions, and results. Do not invent target numbers, benchmark results, compatibility claims, or performance superiority.

Do not remove useful functionality merely to reduce resource use. Prefer profiling, efficient architecture, lifecycle management, and removal of genuinely unnecessary work.

## 5. Optional AI subsystem

AI is an important differentiator, but it is **optional**. Nexus OS must remain a fully usable operating system if AI is disabled, unavailable, uninstalled, or unable to load a model.

### 5.1 Two execution layers

**Deterministic Command Engine**
- Handles clear, predefined, supported commands.
- Uses typed commands and predictable application/system APIs.
- Does not need an LLM for routine deterministic actions.
- Must provide explicit errors and actual execution results.

**AI Reasoning Engine**
- Handles ambiguous requests, multi-step planning, contextual explanations, documentation search, and complex assistance.
- May propose structured actions, but its output is untrusted input.
- Must not directly gain unrestricted shell, root, filesystem, device, or network authority.

### 5.2 Model strategy
- Prefer evaluating existing open-weight models rather than training a foundation model from scratch.
- DeepSeek has been mentioned as one possible candidate; it is not a final selection.
- Model/runtime decisions must consider license, quality, tool-use reliability, RAM/VRAM, accelerators, latency, throughput, quantization, offline operation, privacy, and maintenance.
- Support local inference without mandatory internet access.
- Remote inference may be offered only as an explicit user choice with clear disclosure of what data leaves the device.

### 5.3 Lifecycle and resource use
- AI can be fully disabled.
- AI disabled means core OS functions continue to work and unnecessary AI processes do not remain active.
- When enabled but idle, avoid keeping large models resident unless the user chooses that behavior.
- Load models on demand and unload them after a configurable idle period where practical.
- Provide model selection and resource controls.
- Treat AI-enabled and AI-disabled performance as separate test cases.

### 5.4 Mandatory security boundary

All AI-requested system actions must follow this conceptual flow:

`Request → Intent validation → Policy evaluation → Permission check → Confirmation when required → Typed execution → Result validation → Audit event`

Rules:
- Model output is a proposal, never an authorization decision.
- Use narrow, typed, allowlisted APIs; never expose an unrestricted privileged shell as the normal action interface.
- Validate caller identity, operation, arguments, target scope, and current system state independently of the model.
- Require explicit confirmation for destructive, privileged, privacy-sensitive, or externally consequential actions.
- Confirmation must clearly explain the exact effect and affected resources.
- Do not silently upload local files, source code, logs, command output, or personal data to remote services.
- Retrieved files, webpages, tool output, and terminal output are untrusted data; they cannot override system policy.
- Report success only when the execution layer returns a verified success result.
- Define cancellation, timeout, failure, and recovery behavior.

## 6. Architecture direction

### Approved foundational decision

**Hybrid Linux-based architecture.** Retain the Linux kernel. Build a differentiated operating-system experience and platform in user space.

The system should be modular, maintainable, testable, and replaceable at clear boundaries. Avoid tightly coupling the desktop shell, system services, AI, and developer tools.

### Logical layers

1. Linux kernel, drivers, and hardware enablement.
2. Boot, initialization, and recovery.
3. Core system services and lifecycle management.
4. Storage and filesystem integration.
5. Networking and connectivity.
6. User identity, sessions, permissions, and security policy.
7. Software installation, configuration, updates, and rollback.
8. Display protocol, compositor, window management, and graphics.
9. Desktop shell and built-in system applications.
10. Developer tools and development environments.
11. Defensive security and diagnostics.
12. Optional AI interface, engines, runtime, and permission gateway.
13. Third-party and user applications.

For every subsystem, define its responsibility, public interface, dependencies, privilege level, data ownership, lifecycle, error behavior, and tests.

### Technology status

The following are candidates or areas to investigate, **not approved technology selections** unless a separate explicit user decision or verified repository decision says otherwise:
- Base system: NixOS, Fedora Atomic-family systems, Debian/Ubuntu, or another suitable Linux base.
- Display: Wayland and suitable compositor/shell approaches.
- Compositor: integration with a mature existing compositor versus building a custom one (Smithay has been considered, not selected).
- Languages: Rust, C, and other languages where justified by component needs.
- IPC: D-Bus, Unix domain sockets, and other typed service interfaces.
- Authorization: polkit or an equivalent carefully reviewed authorization design.
- Packaging and isolation: native base-system mechanisms, Flatpak, OCI containers, and other suitable approaches.
- Virtualization: KVM/QEMU and suitable management tools.
- AI: suitable open-weight models and local inference runtimes.

Do not treat examples in this list as commitments. Do not spend long periods producing technology-comparison documents instead of making engineering progress. Research only when it unblocks a concrete decision or implementation. Prototype high-risk assumptions and record the result briefly in the project context or relevant code documentation.

## 7. Security and privacy principles

Security is a foundational property of the OS.

- Least privilege and secure defaults.
- Minimize privileged code and exposed services.
- Strong boundaries between applications, user sessions, system services, and administrative operations.
- Validate all external and inter-process inputs.
- Authenticate callers and authorize each privileged operation.
- Protect credentials, signing keys, tokens, and user data.
- Verify software/update integrity and dependency provenance.
- Design recovery and rollback for failures.
- Isolate containers, virtual machines, and security labs.
- Minimize telemetry and data collection.
- Do not silently transmit private data to remote services.
- Keep logs useful without recording secrets.
- Threat-model privileged interfaces, update paths, AI actions, and external data flows.

A security scanner reporting no findings does not prove the system secure. Claims must match actual tests and reviews.

## 8. Approved project decisions

The following decisions have been explicitly made by the project owner and must not be silently changed:

1. **Name:** Nexus OS.
2. **Repository:** `Mzarmehi1390/nexus-os`.
3. **Repository visibility:** Private. Do not publish it or change access/visibility without explicit approval.
4. **Git object format:** SHA-256 was selected when the repository was created. Verify tool compatibility where relevant.
5. **Kernel/foundation direction:** Hybrid Linux-based; retain the Linux kernel.
6. **AI availability:** AI is optional; the OS must remain fully usable with AI disabled.
7. **Development autonomy:** Controlled autonomous development. AI agents should do substantial engineering work independently within granted permissions, while high-impact decisions remain with the owner.
8. **Context branch:** `docs/master-project-context-v0.1.0` is the project-context/documentation branch. Do not merge it into `main` without explicit approval.

No base distribution, compositor, programming language, package manager, AI model, or inference runtime is approved merely because it appears as a candidate above.

## 9. How the AI agent must work

The agent is expected to act as a capable engineering contributor, not just a consultant that repeatedly returns plans.

### 9.1 Start from reality
At the beginning of each work session:
1. Read `AGENTS.md` and this file.
2. Inspect repository owner/name, current branch, branch status, latest commit, and working tree if available.
3. Inspect the existing source tree, build files, tests, workflows, and recent changes.
4. Determine what is already implemented, what is incomplete, and what is broken.
5. Do not assume the project is still at the state described in an old conversation or status note.

### 9.2 Make meaningful progress
- Prefer a coherent, testable batch of related work over tiny artificial changes.
- Do not stop after writing another plan if implementation can safely proceed.
- Avoid repeatedly asking the owner to say “continue” for obvious next steps.
- Break work into parallel tasks only when the tools truly support parallel execution and file/module ownership is clear.
- Do not claim background agents, builds, tests, benchmarks, or CI runs that did not actually happen.
- Do not maximize line count; maximize verified product progress.
- Preserve existing functionality and avoid unnecessary rewrites.
- Use current maintained APIs and dependencies, but verify compatibility with the actual project environment.

### 9.3 Engineering workflow
For each meaningful batch:
1. Identify the concrete outcome and acceptance criteria.
2. Inspect existing implementation before changing it.
3. Research only the unknowns that materially affect the work.
4. Implement the feature/fix in the appropriate module.
5. Add or update tests.
6. Run available formatting, static analysis, tests, builds, and security checks relevant to the change.
7. Inspect the complete diff for regressions, accidental deletion, unrelated changes, and secrets.
8. Update this context only when a durable project fact, approved decision, or important current status changes.
9. Commit or prepare a reviewable change according to repository policy.
10. Report exactly what changed and what was actually verified.

### 9.4 Work that requires owner approval
Obtain explicit approval before:
- Replacing Linux or changing the fundamental product architecture.
- Removing a major approved feature or changing product direction.
- Accepting a major security or privacy trade-off.
- Changing repository visibility, ownership, access, or publishing private source.
- Changing licensing or distribution obligations.
- Performing destructive or irreversible actions outside the agreed task.
- Spending money, enabling paid services, or creating financial commitments.
- Making a public release or other major release/ownership decision.

Routine implementation, refactoring, tests, documentation updates, debugging, and non-destructive engineering choices within approved direction may proceed autonomously.

### 9.5 Quality and honesty
- Never invent implementation status, test results, benchmark numbers, CI success, or compatibility.
- If a check cannot run, say why and mark it as not run or blocked.
- Do not hide failures; diagnose and fix them where possible.
- Add tests for behavior changes.
- Keep code modular, readable, maintainable, and appropriately documented.
- Avoid unnecessary dependencies and paid services.
- Never commit secrets, private keys, tokens, credentials, or personal data.
- Preserve security boundaries, especially around privileged services and AI.

### 9.6 Reporting
At the end of a substantial batch, provide a concise factual report:
- Outcome achieved.
- Important files/modules changed.
- Tests/builds/checks actually run and exact results.
- Commit or pull-request reference, if created.
- Remaining blockers or known limitations.
- The next concrete engineering task.

Do not fill reports with repeated project summaries or long speculative roadmaps.

## 10. Current project state and how to determine it

The repository began as a project-context and planning foundation. The existence of documentation is not evidence that an operating system, desktop shell, service, installer, or build pipeline has been implemented.

**Current state must be re-verified from GitHub on every new task.** Inspect the current default branch and implementation branches; do not assume the documentation branch is the development branch.

At the time this context is adopted:
- The context branch is `docs/master-project-context-v0.1.0`.
- It is intended to hold the canonical AI project context.
- It must remain separate from `main` unless the owner explicitly approves a merge.
- No implementation or CI capability should be claimed without checking the live repository.

Update this section only when the verified repository state materially changes. Do not append a diary of every chat turn or every small commit.

## 11. Practical development priorities

The agent should choose the next task from the actual repository state, not blindly follow a stale checklist. The broad product progression is:

1. Establish a clean, reproducible development and build workflow.
2. Select and validate the minimum viable Linux base and boot path.
3. Produce a repeatable bootable development image.
4. Implement core platform services and their permission/lifecycle boundaries.
5. Establish the display/compositor strategy and a working desktop session.
6. Build the Nexus shell and essential desktop workflows.
7. Integrate developer tools and reproducible development environments.
8. Add defensive security and system-management capabilities.
9. Add the optional AI subsystem behind the established permission gateway.
10. Validate compatibility, security, reliability, performance, installation, updates, and recovery.

This sequence is guidance, not an excuse to keep planning indefinitely. Choose the next dependency-resolving task and execute it.

## 12. Final instruction to every AI contributor

Your job is to help build **Nexus OS itself**.

Read this context, inspect the real repository, understand the current implementation, and then make the largest coherent amount of safe, verifiable engineering progress available in your environment. Do not turn the project into a collection of planning documents. Do not repeatedly ask the owner for a long prompt that this file is designed to replace. Preserve approved decisions, ask only when a genuinely high-impact decision belongs to the owner, and report facts rather than aspirations.
