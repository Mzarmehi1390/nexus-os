# Nexus OS Foundation Component Inventory

- **Status:** Initial engineering inventory; no final platform choices are made here
- **Date:** 2026-12-05
- **Related decision:** [ADR 0006 — Reuse-first foundation assembly](adr/0006-reuse-first-foundation-assembly.md)
- **Requirements:** [Product requirements](PRODUCT_REQUIREMENTS.md)

## Purpose

This document maps the required capabilities of a complete Nexus OS foundation to existing repository work, mature upstream candidates, and unresolved gaps. It is an engineering inventory, not a claim that listed components are selected, integrated, tested, or production-ready.

Status terms:
- **Prototype:** code/configuration exists, but completeness and runtime behavior are not established.
- **Bootstrap:** used to keep the current live image buildable; not a final product choice.
- **Candidate:** upstream project/package to evaluate; not selected.
- **Gap:** no complete implementation or validation evidence is recorded.
- **Decision pending:** alternatives require comparison.

## 1. Platform, boot, and installation

| Capability | Current state | Upstream direction | Gap / required evidence |
|---|---|---|---|
| Base distribution | Debian 13 Trixie, amd64, Debian live-build | Debian stable baseline; alternatives only with evidence | Define release cadence, supported architectures, repository pinning, security and upgrade policy |
| Kernel | linux-image-amd64 metapackage | Maintained Debian kernel line | Define hardware matrix, kernel fallback and update strategy; no Nexus patch series justified |
| Firmware | firmware-linux and firmware-linux-nonfree in manifests | Debian firmware and applicable CPU microcode packages | Device coverage, redistribution terms and update behavior |
| Bootloader | Syslinux and GRUB EFI configured | Debian-supported GRUB EFI/Secure Boot chain | Test BIOS/UEFI, signed chain, enrollment, fallback and failed-update recovery |
| Live environment | live-boot, live-config, systemd live config | Debian Live | Current HEAD has no recorded guest boot or physical hardware validation |
| Installer | auto/config explicitly sets --debian-installer none | Debian Installer, Calamares, or another maintained Debian-compatible installer | **Critical gap:** no installed-system path. Compare encryption, partitioning, dual boot, accessibility and recovery |
| First boot | LightDM session settings in candidate profile | Installer/display-manager onboarding | Define user creation, locale, timezone, privacy disclosure, encryption and recovery-key handling |

## 2. Graphics and desktop

| Capability | Current state | Upstream candidates | Gap / required evidence |
|---|---|---|---|
| Display/compositor | XFCE/Xorg bootstrap; isolated labwc candidate | KWin/Wayland, Mutter/GNOME, COSMIC compositor, labwc | Compare complete sessions, GPU fallback, XWayland, portals and multi-monitor |
| Complete desktop | Temporary XFCE baseline; labwc assembled from separate utilities | KDE Plasma, GNOME, COSMIC; modular stack only if integration is supportable | **Critical gap:** no final desktop selected or end-to-end candidate validated |
| Login manager | LightDM in current manifests | LightDM or another maintained Wayland-compatible manager | Session discovery, lock integration, accessibility and lifecycle |
| Shell, panel, dock, launcher | Waybar + custom GTK launcher + labwc shell prototype | Full DE shell or Nexus shell integrated with upstream APIs | Prototype only; not a complete polished desktop |
| Windows/workspaces/displays | labwc config and read-only display helper | KWin/Mutter/labwc capabilities | Hotplug, mixed DPI, scaling, focus, tiling, gestures and display recovery |
| File manager/media | Thunar, GVfs, UDisks2 | Dolphin/KIO or GNOME Files/GVfs | Compare integration, previews, network shares, removable media and permissions |
| Notifications/clipboard/screenshots | Mako, wl-clipboard, grim/slurp in labwc manifest | Desktop-native facilities or maintained Wayland clients | Portal integration, privacy, shortcuts and accessibility |
| Portals | xdg-desktop-portal, wlr and gtk backends in labwc manifest | Desktop-specific portal backend | Verify backend selection, screen sharing, file chooser and sandbox behavior |
| Accessibility/localization | Basic GTK launcher RTL/localization work | Accessibility support of selected toolkit/DE; IBus/Fcitx | Keyboard-only, screen reader, high contrast, magnification, Persian shaping/input, reduced motion |

## 3. Core services and hardware

| Capability | Current state | Upstream direction | Gap / required evidence |
|---|---|---|---|
| Init/service manager | systemd packages | systemd | Service policy, dependencies, user-session lifecycle and recovery |
| Authorization | polkitd/lxpolkit; Nexus package-service prototype | polkit and narrowly scoped privileged helpers | Audit installed policies, D-Bus activation, ownership and least privilege |
| Networking | NetworkManager and nm-applet | NetworkManager with desktop-native frontend | Wi-Fi, Ethernet, VPN, captive portal, DNS, permissions and offline behavior |
| Audio | PipeWire, pipewire-audio, WirePlumber, ALSA utilities | PipeWire/WirePlumber | Bluetooth audio, hotplug, routing, latency and suspend/resume |
| Storage/removable devices | UDisks2, GVfs | UDisks2/GVfs or desktop-native equivalent | Encrypted volumes, automount, safe removal and permissions |
| Printing | CUPS and ipp-usb | CUPS/IPP | Real network/USB printer workflows and driverless discovery |
| Bluetooth | No explicit Bluetooth stack in inspected manifests | BlueZ and desktop integration | **Gap:** choose packages/policy; test pairing and reconnect |
| Power/thermal | No complete policy documented | power-profiles-daemon, upower, thermald/tuned where justified | **Gap:** select coherent policy; test suspend, battery, thermals and lid behavior |
| Firmware updates | No end-to-end workflow | fwupd/LVFS where hardware supports it | **Gap:** device coverage, trust, authorization and rollback limitations |
| Locale/input/time | systemd-timesyncd; limited locale helper | time service plus IBus/Fcitx as supported | Persian/RTL and multilingual input across login, desktop and developer tools |

## 4. Applications, packaging, updates, and recovery

| Capability | Current state | Upstream direction | Gap / required evidence |
|---|---|---|---|
| Native package manager | APT/dpkg preview and transaction-service prototype; ADR 0002 | APT/dpkg and Debian repositories | Preview exists; production transaction, signature, interruption, rollback and concurrency guarantees need validation |
| App distribution | Debian packages and desktop-entry catalog | Debian packages; Flatpak as optional channel to evaluate | Trust, sandboxing, permissions, updates, duplicate apps and support boundaries |
| OS updater | No complete user-facing updater | APT security updates with Nexus policy/UI; evaluate image-based alternatives | **Gap:** atomicity, staged updates, notifications, reboot coordination and failure handling |
| Rollback/snapshots | No tested system rollback | Btrfs snapshots with supported boot integration, or image/OSTree-style deployment | **Critical gap:** filesystem and rollback design unselected; failed-upgrade recovery must be tested |
| Recovery/rescue | VM harness only; no complete recovery environment | Debian rescue tooling and maintained recovery media/partition | **Critical gap:** restore, reinstall, data preservation and recovery-key paths |
| Sandboxing | No system-wide sandbox policy established | Flatpak/bubblewrap, portals and systemd sandboxing | Threat model and compatibility tests |
| Backup | No product backup/restore service | BorgBackup or Restic as candidates | Restore testing, destination, encryption, UX and privacy review |

## 5. Developer platform

| Capability | Current state | Upstream direction | Gap / required evidence |
|---|---|---|---|
| Core tools | Git, build-essential, pkg-config, GDB, strace | Debian toolchain packages | Define supported profile and version policy |
| Language toolchains | No curated full profiles | Debian packages and language-native toolchains | **Gap:** Python, Rust, C/C++, Java, JS/TS and Go workflows; reproducible project environments |
| Containers | No OCI workflow established | Podman/buildah or Docker Engine; choose by rootless/security evidence | **Gap:** rootless operation, networking, storage and device access |
| IDE/editor ecosystem | Firefox ESR and vim-tiny only in base manifest | Vendor-neutral optional editor/IDE installs | **Gap:** packaging, updates, desktop integration and licensing |
| Credentials/secrets | No integrated developer credential workflow | OpenSSH agent and Secret Service/KWallet/GNOME Keyring depending on desktop | **Gap:** secure storage, session unlock, backup and exclusion from assistant context |
| Diagnostics | htop, pciutils, usbutils, iproute2 and network utilities | systemd journal tools, sysstat, smartmontools as needed | Curated diagnostic profile and privacy-aware support bundle |

## 6. Nexus Intelligence

| Capability | Current state | Upstream direction | Gap / required evidence |
|---|---|---|---|
| Action broker/catalog | Nexus Python prototypes with fixed allowlists and strict request validation | Keep typed Nexus broker; integrate portals and OS authorization | Prototype only; not a complete assistant or security certification |
| Model runtime | Minimal runtime adapter; none selected in base image | Evaluate llama.cpp, Ollama and other runtimes | **Gap:** license, resource use, sandboxing and hardware comparison |
| Models | No model bundled | Evaluate exact revisions/licenses individually; user-controlled downloads | **Gap:** provenance, redistribution and no unsupported training-origin claims |
| Lifecycle | On-demand loading is a product requirement | systemd user services or equivalent | **Gap:** stay off boot/login critical path; fully disable cleanly |
| No-AI operation | Requirement documented | Deterministic non-AI interfaces for essential functions | **Gap:** prove settings, recovery and core actions work with AI/network disabled |

## 7. Security, trust, and compliance

| Capability | Current state | Upstream direction | Gap / required evidence |
|---|---|---|---|
| Secure Boot | GRUB EFI configured; no successful Secure Boot test recorded | Debian-supported shim/GRUB signing chain | **Gap:** signed boot chain, enrollment, revocation and kernel updates |
| Disk encryption | No installer/storage policy | LUKS2 via cryptsetup integrated with installer/recovery | **Gap:** default/opt-in policy, recovery keys and threat model |
| Mandatory access control | No complete policy documented | AppArmor (Debian integration) | **Gap:** enforcing profiles and application compatibility |
| Firewall | No user-facing policy documented | nftables with supported management layer | **Gap:** safe defaults, network profiles and diagnostics |
| Application isolation | Portals in labwc candidate; no full sandbox policy | Flatpak/bubblewrap, systemd sandboxing, AppArmor | **Gap:** threat model and permission regression tests |
| Supply-chain integrity | Debian repositories and ISO checksum validation | Signed metadata, reproducible inputs, SPDX/SBOM, provenance | **Partial:** ISO checksum alone is not supply-chain assurance |
| Licensing/provenance | No complete component/license inventory found | SPDX inventory and image-level SBOM | **Gap:** required before image distribution |
| Privacy/telemetry | Local-first requirements documented | Explicit opt-in remote diagnostics; local history/model controls | **Gap:** inventory runtime network behavior and test controls |

## 8. First candidate comparison

| Candidate | What it tests | Main questions | Disposition |
|---|---|---|---|
| Debian Trixie + curated KDE Plasma/KWin | Feature-complete integrated Wayland desktop | Resource use, shell flexibility, portals, accessibility, multi-monitor and integration cost | Evaluate first |
| Debian Trixie + GNOME/Mutter | Integrated desktop/accessibility baseline | Extension dependence, shell customization, resource use, developer workflows | Evaluate first |
| Debian Trixie + COSMIC | New integrated desktop architecture | Trixie packaging, reproducibility, upstream maturity, hardware/accessibility | Research gate before build |
| Debian Trixie + labwc modular session | Lean modular compositor/session | Completeness cost, accessibility, maintenance and UX gaps | Existing prototype/control |
| Debian Trixie + XFCE | Existing fallback/bootstrap | Boot reliability and fallback maintenance, not final UX competitiveness | Retain until replacement passes |

Do not compare an almost-empty compositor session with a fully featured desktop and use RAM alone to declare a winner. Candidates must provide comparable capabilities and use the same base, repository snapshot, architecture, VM/hardware and benchmark procedure.

## 9. Priority engineering actions

1. **Installer and installed-system lifecycle:** the current build explicitly disables Debian Installer. Select and prototype an installation path including partitioning, encryption, bootloader, first boot, updates and recovery.
2. **Complete desktop comparison:** create isolated Plasma and GNOME manifests only after package availability, session startup, portal backend, display manager and license/provenance checks. Keep XFCE and labwc isolated.
3. **Update/rollback/recovery:** decide between conventional Debian updates plus tested snapshots/recovery or another deployment model. Do not promise rollback until it works.
4. **Hardware/security baseline:** define representative hardware and tests for Secure Boot, encryption, firmware, networking, audio, Bluetooth, suspend and graphics.
5. **SBOM/license inventory:** add automated image-level inventory before distributing candidate images.
6. **Developer and intelligence profiles:** make large toolchains, container engines, models and runtimes optional and lifecycle-managed instead of inflating the base image.

## 10. Explicit non-decisions

This inventory does not select KDE, GNOME, COSMIC, labwc, a kernel backports line, filesystem, installer, Flatpak, OCI engine, AI runtime or model. Each selection requires package validation, license review, reproducible candidate builds and relevant runtime evidence.

A successful package-resolution CI job only establishes that selected package names resolve in the configured repository snapshot. It does not prove a complete desktop, bootable ISO, installable system, hardware support, security or product readiness.
