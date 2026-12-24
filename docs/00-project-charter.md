# 00 — Project Charter

**Project:** Nexus OS  
**Architecture:** Linux-based lightweight operating system/distribution  
**Status:** Architecture baseline plus M1 PASS on the QEMU/OVMF (TCG) release gate with green CI; see `docs/14-m1-hardening-and-release-gate.md`. Desktop, IDE, agents and release engineering are not implemented yet; M2 is specified in `docs/15-m2-implementation-spec.md`.

## Product definition
Nexus OS is a lightweight graphical OS for software development and AI-agent workflows. v1 includes Nexus Desktop and Settings, the real upstream VS Code / Code - OSS workbench, Agent Manager, Agent Orchestrator and Model Center.

## Locked technology foundation
- Upstream Linux LTS kernel, exact patch release pinned per build.
- Debian Stable Minimal userspace, glibc and systemd.
- UEFI + systemd-boot; x86_64 first; QEMU + OVMF for validation.
- Wayland; Sway (wlroots) v1 compositor with Nexus Shell as a separate Wayland client (ADR-0005); Linux DRM/KMS + Mesa.
- libinput, systemd-udev, D-Bus; PipeWire optional.
- Linux networking + systemd-networkd; ext4 initially.
- APT/dpkg and signed repositories initially.
- Rust for Nexus-native services.
- Upstream Code - OSS / VS Code with Electron, Chromium and Node.js retained initially.
- Agent isolation with cgroups v2, namespaces, seccomp-BPF, Linux capabilities and Landlock where supported.

The complete contract is in `CONTEXT.md`. These choices are locked unless an accepted ADR documents a reproducible blocker. Do not start foundational components from scratch.

## Product invariants
- Preserve real VS Code functionality; no lookalike editor.
- Keep the base system small; developer tools, IDE, agents and model runtimes are optional profiles.
- Optional services are off until needed.
- Security boundaries are OS-enforced, not cosmetic UI.
- Performance is measured against a reproducible baseline.
- Upstream versions, toolchains and package manifests are pinned.
- Each milestone has finite deliverables and pass/fail exit gates.
- No unbounded research loops or repeated architecture debates.

## v1 non-goals
New kernel, libc, init system, filesystem, network stack, graphics driver, browser engine, JavaScript runtime, package manager or editor; every hardware device or extension; ARM64/RISC-V before x86_64 v1; large models in the base image; unrestricted autonomous agents; replacing Electron/Chromium/Node before a tested equivalent exists.

## Profiles
- **Nexus Base:** boot, core services, terminal, package/update/recovery tools.
- **Nexus Desktop:** Base + Wayland desktop and settings.
- **Nexus Developer:** Desktop + VS Code and developer tools.
- **Optional packages:** SDKs, language servers, agent adapters, model runtimes and model weights.

## Definition of lightweight
Report image size, boot time, idle RAM, desktop RAM, IDE RAM, per-agent RAM/CPU, model memory and disk footprint separately. Compare against a pinned Debian-minimal baseline on the same VM/hardware. Set numeric budgets after M1 baseline; enforce them thereafter.

## Release states
Planned, Prototype, Implemented, Verified, Supported, Blocked. Never use "complete", "stable" or "fully compatible" without the corresponding release gate.