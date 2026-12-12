# Nexus OS — Foundation Architecture and Integration Contract

**Status:** architecture baseline / implementation in progress  
**Target:** Debian 13 (trixie), amd64 first; arm64 is a follow-on target  
**Working branch:** `engineering/bootable-live-image`

This document records the product foundation agreed for Nexus OS. It is deliberately broader than a Debian live image with a desktop theme. Debian supplies the distribution, packaging and trusted repository foundation; the product is the integrated system assembled from mature upstream components.

## Non-negotiable engineering rules

1. Reuse mature upstream projects before writing replacements.
2. Do not equate package installation, source archive download, source extraction, vendoring, integration or runtime verification. Track them as separate states.
3. Do not call a component integrated until its exact version/provenance, dependency closure, build/package result, configuration and runtime tests are recorded.
4. Keep upstream copyright and license notices. Perform license compatibility review and generate an SPDX or CycloneDX SBOM before claiming a complete source import.
5. Keep the default system coherent and usable. Developer, compatibility, gaming and local-AI features are optional profiles where appropriate.
6. Do not modify `main`; it is intentionally preserved. Work only on the engineering branch and keep PR #1 open/draft unless explicitly directed otherwise.
7. Do not build custom kernel, compositor, init system or package manager without measured evidence that mature alternatives cannot meet a requirement.
8. Nexus-specific UX and services must integrate through supported extension points and documented interfaces, not by forking large upstream projects without necessity.

## Product foundation layers

| Layer | Mature foundation / candidates | Required Nexus integration |
|---|---|---|
| Distribution and package trust | Debian 13, APT, signed Debian repositories | Reproducible package selection, repository policy, updates and rollback policy |
| Boot and live system | GRUB, initramfs-tools, live-boot, live-config, live-build | UEFI boot, live session, install path, recovery entry and boot validation |
| Kernel and hardware | Debian Linux kernel, kernel drivers, Debian firmware packages | Hardware discovery, power, suspend/resume, graphics, input and firmware lifecycle |
| Init and system services | systemd, udev, logind, polkit, D-Bus | Service lifecycle, privilege boundaries, device policy and session coordination |
| Graphics platform | Wayland, Mesa, libinput, xwayland where needed | Graphics acceleration, input, display scaling, multi-monitor and compatibility |
| Desktop session | KDE Plasma 6 / KWin is the current primary candidate, not a finished Nexus shell | Login/session lifecycle, compositor configuration, shell integration, consistent UX |
| Desktop capabilities | Plasma Workspace, panels, KScreen, PowerDevil, Plasma NM, Plasma PA, portals | Workspaces, window behavior, display/power/network/audio controls and notifications |
| Core applications | Dolphin, Konsole, Kate, Ark, Okular, Spectacle, System Monitor, Discover | Consistent defaults, settings integration, permissions, updates and visual identity |
| Network and connectivity | NetworkManager, BlueZ | Wi-Fi, Ethernet, VPN integration, Bluetooth, captive portal behavior |
| Audio and media | PipeWire, WirePlumber, desktop audio controls | Device routing, profiles, microphone permissions and session lifecycle |
| Security and authorization | AppArmor, polkit, nftables, cryptsetup, Secure Boot support | Threat model, least privilege, encryption, firewall defaults and auditable policy |
| Applications and isolation | Flatpak, portals; OSTree is a research candidate for system deployment/rollback | Sandboxing, permissions, app lifecycle and a tested recovery/update model |
| Installer and recovery | Debian Installer and Calamares are candidates requiring evaluation | Disk partitioning, encryption, install/upgrade, recovery and rollback |
| Developer and compatibility profiles | Git, compilers, Podman, QEMU/libvirt, Wine, Proton | Optional install profiles; no unnecessary weight in the base desktop |
| Local intelligence | llama.cpp is a research candidate | Optional, local-first, licensed models; permission broker only, never unrestricted root/shell |

## Desktop decision

KDE Plasma 6 with KWin is the current primary desktop foundation candidate because it provides a mature Wayland session and a broad set of maintained desktop components. It is not the final Nexus UX and must not be treated as such. GNOME Shell/Mutter remain comparison references; COSMIC remains behind a research gate; labwc/Waybar are not the current product desktop direction.

The first objective is a complete, stable upstream desktop session. Nexus-specific shell behavior, top bar/dock composition, launcher, overview, settings experience, visual language, Persian/RTL and accessibility work follows after the baseline session is verified.

## Import and integration state vocabulary

- **Inventoried:** identified and recorded as a possible dependency.
- **Selected:** chosen for a defined product role after compatibility/license review.
- **Pinned:** exact source/package version and checksum are recorded.
- **Acquired:** source archive or binary package has been downloaded and verified.
- **Extracted:** source tree has been unpacked and validated.
- **Vendored:** source is persistently represented in the repository or a controlled source mirror with provenance.
- **Packaged:** reproducible build/package configuration exists.
- **Integrated:** wired into the system with configuration, lifecycle and permissions.
- **Verified:** build, automated tests and relevant runtime tests pass.

These states must never be conflated. No upstream source trees are vendored in Git and no submodules are present. The 684 Debian source trees have now been acquired, checksum-verified and extracted in GitHub Actions artifacts; that is an extracted state, not vendoring, packaging, integration or runtime verification. The artifacts are temporary and are not a permanent source mirror.

## Current verified state (2026-12-08)

- Debian 13 live ISO assembly exists. The current image remains an early desktop image, not the complete Nexus foundation.
- The QEMU UEFI check passed only its narrow assertion that the guest framebuffer changed beyond the initial firmware boot menu. It does **not** prove SDDM login, Plasma session startup, desktop usability, installer correctness, hardware support or recovery.
- 47 upstream projects are inventoried. KDE Plasma 6/KWin remains the primary desktop foundation candidate; it is not the final Nexus shell.
- The full APT install closures for the default, developer and compatibility profiles were resolved from signed Debian Trixie metadata: 1,597 binary-package records mapped to 673 unique source packages with zero unresolved records. The generated acquisition lock contains 684 sources after 11 explicit foundation source entries were added.
- CI run [48039472700](https://github.com/Mzarmehi1390/nexus-os/actions/runs/48039472700) acquired all 684 locked Debian source descriptors, verified 2,385 local SHA-256 entries and 1,701 .dsc payload checksums, and extracted all 684 source trees with dpkg-source -x.
- The extraction provenance contains 684 entries. The simple presence check found the exact path debian/copyright in 682 trees. Follow-up inspection of Debian Sources confirmed alternate copyright/license materials for the other two: libxcb 1.17.0-2 has debian/copyright.debian and top-level COPYING; libxcrypt 1:4.4.38-1 has debian/copyright.in plus COPYING.LIB and LICENSING. The original two MISSING results were therefore false negatives caused by checking only one filename. These files still require substantive license-expression and redistribution review.
- The source-archive artifact is about 5.43 GB and retained for 90 days; extracted source-tree parts total about 12.63 GB across 35 parts and reports are retained for 30 days. These GitHub Actions artifacts expire and are **not** a permanent source mirror or Git-vendored source tree.
- The committed TSV remains a 74-source historical snapshot. The workflow materializes the complete 684-source lock at runtime; it must not be described as a committed 684-row lock.
- A complete SPDX/CycloneDX SBOM, human-reviewed license compatibility, firmware redistribution review, Secure Boot policy, installer/recovery path, and boot-to-desktop runtime test remain outstanding.
- The current ISO is therefore a boot-progress milestone only, not a release-quality or complete product foundation.
## Required next engineering gates

1. **Foundation bill of materials:** resolve each required layer to a maintained upstream project and Debian package/source, record exact versions, checksums, license identifiers, patch status, dependencies and architecture support.
2. **Source governance:** preserve source archives or controlled upstream references with checksums; generate SPDX/CycloneDX SBOM; audit licenses and patch provenance. Do not blindly vendor all inventory entries—comparison-only and optional projects stay separate.
3. **Complete base image:** include and validate the full boot/session/hardware/network/audio/security/desktop stack, not only a desktop metapackage.
4. **Boot-to-desktop verification:** automate UEFI boot, kernel/userspace readiness, display manager, successful Plasma session, core applications and clean shutdown. Capture evidence and distinguish each gate.
5. **Install/recovery verification:** select and test the installer, encrypted installation, update strategy, recovery and rollback before declaring the base complete.
6. **Nexus UX integration:** only after gates 1–5 have a stable baseline, implement Nexus shell/interaction and service integration in focused, testable layers.

## Definition of a complete foundation

The foundation is complete only when a clean installation can boot on supported hardware/VMs, reach a working desktop session, manage common hardware and connectivity, install/update applications safely, enforce the security baseline, install to disk, recover from a failed update, and pass documented automated/runtime tests. A successful ISO build or a changed framebuffer alone is insufficient.
