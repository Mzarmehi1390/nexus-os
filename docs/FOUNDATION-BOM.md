# Nexus OS Foundation Bill of Materials (BOM)

**Status:** selected architecture baseline; the full declared APT profile closure has been resolved to 684 Debian Trixie source pins and acquired/extracted in CI. The generated full lock and source artifacts are temporary; the committed TSV is only a 74-source historical snapshot. Full SBOM and human-reviewed license decisions remain pending.  
**Scope:** mandatory default foundation. Optional profiles and comparison projects are excluded.

This BOM turns the architecture contract into explicit implementation layers. “Selected” means selected as the preferred foundation technology; it does not mean vendored, packaged by Nexus, integrated or runtime-verified.

| Layer | Selected foundation | Debian source package(s) / package family | Integration gate |
|---|---|---|---|
| Distribution | Debian 13 Trixie, APT, signed repositories | apt, debian-archive-keyring, base-files | Repository trust, upgrades, pinning and clean install |
| Image build | live-build | live-build | Reproducible ISO and manifest |
| Live boot | GRUB, initramfs-tools, live-boot, live-config | grub2, initramfs-tools, live-boot, live-config | UEFI + BIOS policy, kernel/initramfs and live root |
| Kernel | Debian Linux kernel | linux | Boot, supported hardware, suspend/resume and module coverage |
| Firmware | Debian firmware packages | firmware-nonfree source families / binary firmware packages | Firmware inventory and redistribution/license review |
| Init/device/session bus | systemd, udev, logind, D-Bus | systemd, dbus | Service ordering, device lifecycle, session and shutdown |
| Authorization | polkit | policykit-1 | Least-privilege actions and desktop authorization prompts |
| Graphics | Wayland, Mesa, libinput, Xwayland compatibility | wayland, mesa, libinput, xwayland | Accelerated rendering, input, scaling and compatibility |
| Display manager | SDDM | sddm | Reliable login, session selection and autologin policy |
| Desktop shell/session | KDE Plasma 6 | plasma-workspace, plasma-desktop, plasma-activities, plasma-nm, plasma-pa | Login to usable Wayland session and session lifecycle |
| Compositor/window manager | KWin | kwin | Window rules, effects, workspaces, multi-monitor and stability |
| Settings/display/power | System Settings, KScreen, PowerDevil | systemsettings, kscreen, powerdevil | Hardware-backed settings and persistence |
| Desktop applications | Dolphin, Konsole, Kate, Ark, Okular, Spectacle, System Monitor, Discover | dolphin, konsole, kate, ark, okular, kde-spectacle, plasma-systemmonitor, plasma-discover | Launch, file operations, app installation and portal behavior |
| Networking | NetworkManager + Plasma NM | network-manager, plasma-nm | Wi-Fi/Ethernet/VPN, reconnect and captive portal |
| Audio | PipeWire + WirePlumber + Plasma audio controls | pipewire, wireplumber, plasma-pa | Playback, microphone, device switching and permissions |
| Bluetooth | BlueZ | bluez | Discovery, pairing, reconnect and audio integration |
| Firmware lifecycle | fwupd | fwupd | Device support, metadata trust and safe update UX |
| App sandbox | Flatpak + desktop portals | flatpak, xdg-desktop-portal, xdg-desktop-portal-kde | Permission prompts, file chooser and lifecycle |
| Security | AppArmor, nftables, cryptsetup, Secure Boot support | apparmor, nftables, cryptsetup, shim-signed/grub-efi packages as applicable | Enforced profiles, firewall policy, encrypted install and verified boot |
| Installer | Debian Installer is the initial preferred evaluation; Calamares remains alternative | debian-installer and required installer components | Disk layouts, encryption, EFI, install completion and first boot |
| Recovery/update | APT transaction recovery initially; OSTree is not selected for base deployment yet | apt, dpkg; ostree remains research-only | Interrupted upgrade recovery, snapshots/rollback strategy and documented limits |
| Fonts/accessibility | Noto fonts, emoji fonts, Qt/GTK accessibility stack | fonts-noto, fonts-noto-color-emoji and accessibility dependencies | Persian/RTL, Unicode coverage, scaling and assistive technologies |

## Profiles kept outside the mandatory base

- **Developer:** Git, compilers/toolchains, Podman/Buildah, QEMU/libvirt.
- **Windows compatibility:** Wine; Proton is delivered with the relevant Steam ecosystem rather than treated as a core OS dependency.
- **Local intelligence:** llama.cpp and separately licensed model files; optional and demand-loaded.
- **Office/browser:** Firefox ESR and LibreOffice are user-facing application choices, but not system foundation dependencies.

## Comparison/research only

- GNOME Shell and Mutter: comparison only, not co-installed into the default shell.
- COSMIC: research gate.
- labwc/Waybar: deferred reference, not current product desktop.
- OSTree: research gate for a future image-based update/rollback design; do not imply rollback exists today.
- Calamares: alternative installer candidate; avoid shipping two competing installers.

## Version and provenance resolution requirements

For every selected source package, the source lock must record:
1. Debian source package name and exact version including Debian revision.
2. Signed repository suite/component and retrieval timestamp.
3. Source descriptor, upstream tarball and Debian tarball SHA-256 checksums.
4. Debian packaging patch series and source format.
5. Declared license/copyright data and a human-reviewed compatibility result.
6. Build dependencies, target architectures and binary packages produced.
7. SBOM identifiers and mapping from installed binary package to source package.

No exact versions or checksums are asserted in this document. Those must be generated from the signed Debian Trixie source indexes, not guessed.

## Source-acquisition evidence (2026-12-08)

CI run [48039472700](https://github.com/Mzarmehi1390/nexus-os/actions/runs/48039472700) resolved 1,597 binary-package records to 673 unique source packages (zero unresolved) and generated a 684-source lock after 11 explicit foundation entries. All 684 descriptors were downloaded, checksum-verified and extracted. This is acquisition/extraction evidence only; it does not mark any BOM row as built, integrated or runtime-verified. The generated full lock and source trees remain temporary CI artifacts rather than vendored sources.

## Current gaps against this BOM

The current live package list has a useful Plasma desktop subset, but the complete live-boot source chain, explicit accessibility/RTL validation, installer/recovery path, and end-to-end session validation are not yet established. The QEMU check currently proves only progress beyond the UEFI menu. A BOM row is not considered complete until its integration gate has evidence.
