# 02 — Kernel, Base OS, and Required Prerequisites

## 1. Selected kernel and base
**Kernel:** upstream Linux LTS. **Userspace:** Debian Stable Minimal. **C library:** glibc. **Init/service manager:** systemd.

Pin exact kernel patch, Debian release/snapshot, firmware packages and toolchain versions per reproducible build. Do not use floating `latest` dependencies in release builds.

Nexus v1 requires the real Electron/Chromium/Node.js VS Code desktop and broad developer tooling. Linux offers the strongest existing driver, ABI, security, package and application ecosystem for this requirement. Redox is no longer the selected base; see ADR-0004.

## 2. Required existing components — reuse, do not recreate
| Need | Use |
|---|---|
| Kernel, drivers, processes, memory, networking | Linux LTS |
| Base userspace and package recipes | Debian Stable Minimal |
| C runtime | glibc |
| Init and service supervision | systemd |
| UEFI boot manager | systemd-boot |
| Graphics protocol | Wayland; XWayland optional compatibility layer |
| Compositor | Sway (wlroots); Nexus Shell runs as a separate Wayland client (ADR-0005) |
| Kernel graphics interfaces | DRM/KMS |
| Open graphics stack | Mesa |
| Input devices | libinput + libxkbcommon |
| Device discovery | systemd-udev |
| Local desktop IPC | D-Bus + xdg-desktop-portal |
| Audio | PipeWire, optional profile |
| Network configuration | systemd-networkd |
| Filesystem | ext4 initially |
| Package installation/signatures | APT/dpkg and signed repositories |
| IDE | Upstream Code - OSS / VS Code |
| IDE desktop runtime | Electron + Chromium + Node.js; GTK 3, fontconfig, FreeType, HarfBuzz, NSS and libsecret as required by pinned upstream build |
| Agent resource limits | cgroups v2 |
| Agent isolation | namespaces, seccomp-BPF, Linux capabilities, Landlock where supported |

## 3. Build prerequisites
Use a pinned Debian build container matching the target release. Required tools: Git and source verification; GCC/G++ and binutils; Clang/LLVM where upstream requires; pinned Rust stable toolchain; Python 3; CMake, Ninja, Meson, Make and pkg-config as required; mmdebstrap to create a reproducible minimal Debian root filesystem; QEMU + OVMF; systemd-boot/UKI tooling (including ukify); image/partition tooling and signing utilities; reproducible package and artifact manifests.

Prefer Debian source packages and upstream documented build processes. Never build from arbitrary unpinned host environments.

## 4. Initial target
x86_64 only; UEFI; QEMU + OVMF for CI; virtual storage/network/display first; named physical hardware only after direct testing.

## 5. Required capabilities
Configure and validate Linux APIs used by Nexus: process spawn/signals/job control/resource limits; dynamic linking/pthreads/mmap; filesystem operations and inotify/fanotify as appropriate; PTY; TCP/UDP/DNS/TLS; Wayland surfaces/input/clipboard/fonts/accessibility; GPU rendering and software fallback; secure secret storage; cgroups/namespaces/seccomp/capabilities/Landlock.

Do not create a Nexus compatibility layer for APIs Linux/glibc already supplies correctly. Add a narrow adapter only for a documented Nexus-specific API.

## 6. Filesystem and packages
Use ext4 initially. Use APT/dpkg and signed repositories initially. Nexus may add profile metadata and a curated package catalogue but must not replace the package manager in v1. Keep OS, user workspaces, packages, logs, caches and model data separated. Model weights and large toolchains are not part of Base.

## 7. Acceptance
Pinned kernel and Debian base build; UEFI image boots in QEMU/OVMF; storage/network/input/graphics validated; systemd service lifecycle and recovery validated; Wayland desktop starts; package install/update/rollback tested; VS Code runtime dependencies verified; agent isolation tested with positive and negative cases.