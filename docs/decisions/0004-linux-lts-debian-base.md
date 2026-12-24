# ADR-0004: Linux LTS and Debian Minimal as Nexus v1 Foundation

- **Status:** Accepted
- **Date:** 2026-12-24
- **Supersedes:** ADR-0001 (Redox candidate)

> **Note (2026-12-24):** the compositor element of this ADR (Smithay compositor foundation) is superseded by [ADR-0005](0005-compositor-foundation.md), which selects Sway (wlroots) with Nexus Shell as a separate Wayland client. All other decisions in this ADR remain in force.

## Context
Nexus v1 must be a lightweight graphical developer OS that runs the actual upstream VS Code / Code - OSS desktop, including Electron, Chromium, Node.js, local extension host, native modules, terminal, Git and developer tools. It also needs mature hardware drivers, graphics, networking, package management and OS-enforced process isolation.

A microkernel foundation is attractive for a small privileged core, but Redox documents relibc as almost POSIX-compliant and explicitly does not target full POSIX/Linux compatibility. That makes the desktop IDE stack and broad developer ecosystem a major compatibility project. Nexus must not spend an unbounded period rebuilding basic OS compatibility.

## Options
1. New kernel and userspace from scratch — rejected; duplicates mature kernel, driver and ecosystem work.
2. Redox — rejected for v1; meaningful microkernel foundation, but Linux/POSIX compatibility gaps create unacceptable risk for the required Electron/Chromium/Node stack.
3. Linux LTS + Debian Stable Minimal — selected; broad hardware, ABI, security, package and application ecosystem.
4. Other Linux distributions/build systems — deferred; Debian Minimal is the single v1 base to avoid parallel integration paths.

## Decision
Use upstream Linux LTS (exact patch pinned), Debian Stable Minimal, glibc, systemd, systemd-boot, x86_64 UEFI, ext4 initially, APT/dpkg with signed repositories, Wayland with Smithay compositor foundation, DRM/KMS + Mesa, libinput, systemd-udev, D-Bus, optional PipeWire, systemd-networkd, Rust for Nexus-native services, upstream Code - OSS / VS Code with Electron/Chromium/Node retained initially, and cgroups v2/namespaces/seccomp-BPF/capabilities/Landlock where supported for agent isolation.

No new kernel, libc, init, filesystem, network stack, graphics driver, browser engine, JavaScript runtime, package manager or editor will be created for v1.

## Consequences
**Benefits:** strongest practical compatibility path for real VS Code and developer tooling; mature drivers/security primitives; reduced foundational engineering; Nexus effort focuses on desktop and agent product.

**Trade-offs:** Nexus is a Linux-based OS/distribution, not an independent kernel; Linux ecosystem size requires minimal profiles and on-demand services; Smithay integration and custom desktop still require engineering; VS Code/model workloads remain memory-intensive and must be measured without deleting required features.

## Revisit conditions
Reopen only for a reproducible blocker preventing a v1 acceptance criterion, critical security defect, licensing issue or material regression. Any alternative must pass the same VS Code, hardware, security and performance tests. Speculative preference is not sufficient.