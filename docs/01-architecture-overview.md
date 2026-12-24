# 01 — System Architecture

**Status:** Selected baseline. See ADR-0004 and `CONTEXT.md`.

## 1. Architecture decision
Build Nexus on the **upstream Linux LTS kernel with Debian Stable Minimal userspace**. Nexus is not a new-kernel project. This is the selected foundation because v1 requires the real VS Code desktop stack (Electron, Chromium, Node.js, native modules, terminal, Git and developer tools), mature hardware drivers and OS-enforced process isolation. A microkernel with incomplete Linux/POSIX compatibility would create a large compatibility project before Nexus-specific product work.

## 2. Locked stack
| Layer | Foundation |
|---|---|
| Firmware / boot | UEFI, systemd-boot |
| Kernel | Upstream Linux LTS, pinned patch release |
| Base userspace | Debian Stable Minimal |
| C runtime | glibc |
| Init / supervision | systemd |
| Package foundation | APT/dpkg, signed repositories |
| Filesystem | ext4 initially |
| Graphics protocol | Wayland |
| Compositor | Sway (wlroots) v1 compositor; Nexus Shell as a separate Wayland client (ADR-0005) |
| Drivers / rendering | Linux DRM/KMS, Mesa |
| Input / devices | libinput, systemd-udev |
| Desktop IPC | D-Bus |
| Audio | PipeWire optional |
| Networking | Linux networking, systemd-networkd |
| Nexus services | Rust |
| IDE | Code - OSS / VS Code upstream + Electron/Chromium/Node |
| Agent isolation | cgroups v2, namespaces, seccomp-BPF, capabilities, Landlock where supported |

No foundational subsystem may be rewritten from scratch.

## 3. Logical layers
**A — Linux foundation:** boot, kernel, drivers, memory/process management, filesystems, networking, namespaces, cgroups and security primitives.

**B — Debian base services:** glibc, systemd, udev, package management, D-Bus, networking and required utilities. Trim unneeded packages/services; do not replace them with home-grown equivalents.

**C — Nexus platform services:** Rust services for platform APIs, permission broker, package/profile integration, process/job management, agent lifecycle, workflow execution, model providers and diagnostics.

**D — Desktop and applications:** Wayland compositor, Nexus Shell, Settings, Terminal, Agent Manager, Orchestrator, Model Center and VS Code.

**E — Optional workloads:** language servers, compilers, SDKs, extension processes, agent adapters, model runtimes and model weights. Install and start only on demand.

## 4. Process and privilege boundaries
| Component | Privilege |
|---|---|
| Linux kernel | Kernel |
| Essential system services | Dedicated system identities/capabilities |
| Nexus Shell | Logged-in user |
| IDE main process | User session |
| VS Code extension host | Workspace-scoped process |
| Agent worker | Dedicated restricted process/sandbox |
| Orchestrator | User service; no implicit root |
| Model runtime | User service with explicitly granted accelerator access |

Use kernel-enforced isolation. UI permission prompts alone are not a security boundary.

## 5. Agent isolation baseline
Use cgroups v2 for resource accounting/limits, namespaces for process/mount/network isolation, seccomp-BPF for syscall filtering, Linux capabilities for privilege reduction and Landlock where it provides an additional filesystem boundary. Validate enforcement with negative tests. Do not claim strong isolation unless configuration and tests prove it.

## 6. Performance principles
Keep boot profile minimal; disable unnecessary services; start user services on demand; do not preload models or language servers; use event-driven IPC and bounded queues; avoid duplicate indexing and polling; measure boot, idle RAM, desktop/IDE footprint, CPU wakeups, storage and responsiveness. Optimize measured bottlenecks, not intuition.

## 7. Architecture acceptance
Reproducible UEFI boot in QEMU/OVMF; minimal Base and Desktop profiles; functioning Wayland session and recovery; package/update mechanism; verified platform APIs and agent isolation; upstream VS Code workbench with local Node extension host and declared v1 features; benchmark report and finite v1 scope completed.