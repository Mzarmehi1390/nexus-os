# 00 — Project Charter

**Project:** Nexus OS  
**Document status:** Baseline proposal; decisions remain subject to recorded feasibility gates.  
**Target branch:** `context/architecture-and-roadmap`  
**Implementation status:** No kernel, desktop, IDE port, or agent runtime is claimed to exist yet.

## 1. Product definition

Nexus OS is an independent, lightweight, x86-64-first operating system designed around software development and AI-agent workflows.

The product has four first-class experiences:

1. **Nexus Desktop:** a graphical workspace, window management, settings, notifications, input, and display services.
2. **Nexus IDE:** a maintained fork/adaptation of the upstream VS Code source. The goal is capability preservation, not a visual imitation or a replacement editor.
3. **Nexus Agent Manager:** install, configure, start, observe, pause, stop, and remove compatible agents and their runtimes.
4. **Nexus Agent Orchestrator:** plan workflows, assign tasks, coordinate agents, manage artifacts, enforce permissions, and report results.

A Model Center installs and configures local model runtimes and remote providers. Models are optional payloads; they are not part of the minimal operating-system image.

## 2. Product invariants

These invariants apply to every implementation decision.

- **No fictional capability claims.** A feature is supported only when a reproducible test demonstrates it on a named build and target.
- **No silent IDE feature removal.** Changes to the VS Code fork must preserve upstream behavior or document an explicit compatibility exception approved through an ADR.
- **Small idle footprint.** Optional components must not run when unused. Model weights, build toolchains, language servers, and large runtimes are not included in the base image by default.
- **Measured performance.** Report cold boot, warm boot, idle RAM, peak RAM, CPU use, disk footprint, application launch, and agent concurrency with test conditions.
- **Security boundaries first.** Agents are untrusted workloads. They do not receive unrestricted host access by default.
- **Reproducible builds.** Toolchain versions, upstream commits, package hashes, and build instructions are pinned.
- **Upstream maintainability.** Keep Nexus-specific changes isolated where possible and regularly compare against upstream Redox and VS Code.
- **Incremental delivery.** Every milestone produces a bootable or testable artifact, tests, known limitations, and a rollback path.

## 3. Explicit non-goals for the first release

- A new general-purpose kernel written from scratch.
- Support for every PC, GPU, Wi-Fi chipset, printer, or peripheral.
- ARM64 and RISC-V support before x86-64 is stable.
- Running every Linux binary unchanged.
- Guaranteeing every VS Code extension works without modification.
- Bundling large AI models into the OS image.
- Shipping an unrestricted autonomous agent with root-equivalent permissions.
- Replacing Chromium or Node.js before a tested compatible alternative exists.
- Marketing claims such as "fastest OS", "zero RAM", or "all extensions supported" without evidence.

## 4. Initial target profile

- CPU architecture: x86_64.
- Boot: UEFI.
- Development and CI target: QEMU with OVMF.
- Initial graphics target: QEMU virtual display path supported by the selected upstream base.
- Initial storage: virtual block device and a documented filesystem.
- Initial network: virtual NIC supported by the upstream base.
- Physical hardware: only models listed in the hardware compatibility matrix after testing.

## 5. Definition of "lightweight"

The word lightweight is not a single binary-size number. Nexus will report at least:

| Metric | Measurement boundary |
|---|---|
| Kernel image | Kernel binary only, compressed and uncompressed |
| Base image | Bootable image with essential services |
| Idle RAM | After boot and desktop stabilization, no IDE, no models, no agents |
| Desktop RAM | Desktop plus compositor and shell, no IDE |
| IDE RAM | IDE after opening a representative workspace |
| Agent RAM | Per agent, per runtime, with model memory reported separately |
| Model storage/RAM | Model file size, mapped memory, resident memory, accelerator memory |
| Boot time | Firmware handoff to usable desktop; VM configuration recorded |

Initial goals are hypotheses, not guarantees. The first benchmark milestone records an upstream Redox baseline before setting numeric product budgets. Budgets are then set per profile and enforced in CI where reliable.

## 6. User-visible installation profiles

- **Nexus Base:** bootable system, core services, terminal, package manager, basic settings and recovery tools.
- **Nexus Desktop:** Base plus graphical shell and desktop applications.
- **Nexus Developer:** Desktop plus IDE and essential developer tooling.
- **Optional packages:** language toolchains, SDKs, language servers, model runtimes, local models, agent adapters, and additional drivers.

The default installation should not download or install local model weights.

## 7. Release language

Use these states consistently:
- **Planned:** documented, not implemented.
- **Prototype:** experimental implementation, not feature-complete.
- **Implemented:** code exists and basic tests pass.
- **Verified:** acceptance tests pass on named targets.
- **Supported:** verified and maintained across the declared release support window.
- **Blocked:** a dependency or technical issue prevents progress.

Do not use "complete", "production-ready", or "fully compatible" unless the corresponding release gate is met.
