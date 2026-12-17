# Nexus OS upstream source collection

Status: upstream inventory and source-acquisition register; reviewed 2026-12-08.
This file is a source-selection register, not a claim that upstream code has
already been vendored or that any component has passed runtime validation.

## Acquisition policy

1. Debian 13 (trixie) is the initial integration platform. For OS-critical
   components, consume Debian's signed binary and source package archives first.
   This preserves Debian's dependency graph, security updates, patches, and
   reproducible package provenance.
2. Do not copy entire upstream repositories into the Nexus tree. Large projects
   are acquired as pinned Debian source packages or as explicitly pinned
   upstream Git revisions only when a downstream patch or build requirement
   justifies it.
3. Preserve upstream licenses, copyright notices, Debian patches, source
   package metadata, and checksums. Generate an SBOM for each build.
4. A candidate is not "integrated" until its packages resolve, build/profile
   configuration is reproducible, and its runtime path is tested.
5. The main branch remains untouched. Work takes place on
   engineering/bootable-live-image.

## Current repository audit

The previous Nexus prototype was deliberately cleared. Current verified state:
- No upstream source trees, Git submodules or vendored project repositories are
  committed to the working branch.
- CI run 48039472700 acquired and extracted 684 Debian source packages. Their
  source archives and 35 extracted-tree parts exist as temporary GitHub Actions
  artifacts, not as Git content or a permanent source mirror.
- The extracted set includes KDE/Plasma, kernel, graphics, system services,
  installer, developer and compatibility source packages through the selected
  Debian Trixie package closures. This does not mean every inventory candidate
  has been independently selected, packaged, integrated or runtime-tested.
- The 47-project registry remains an inventory and selection register; source
  acquisition status must be tracked separately from integration status.

## Foundation platform

| Area | Upstream / source of truth | Planned acquisition | Decision |
|---|---|---|---|
| Distribution | Debian Project, https://www.debian.org/ | Signed Debian 13 trixie repositories and Debian source packages | Selected base platform |
| Kernel | Debian source package `linux`; upstream https://kernel.org/ and https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git | Debian kernel source package first; upstream kernel only for justified patches | Reuse, no rewrite |
| Init / service manager | https://github.com/systemd/systemd | Debian source package `systemd` | Foundation |
| Graphics stack | Mesa (https://mesa3d.org/), Wayland (https://wayland.freedesktop.org/), libinput (https://www.freedesktop.org/wiki/Software/libinput/) | Debian source packages | Foundation |
| Firmware | Debian `firmware-nonfree` source and Debian firmware packages | Debian non-free-firmware component, hardware-specific selection | Foundation, hardware validation required |
| Boot | Debian GRUB2, shim, systemd-boot packages | Debian packages; Secure Boot signatures and enrollment policy separately validated | Foundation |
| Installer | Debian Installer (d-i) and Calamares (https://calamares.io/) | Debian packages and Debian live-image integration | Evaluate both; no installer selected yet |
| Live image | Debian live-build (https://live-team.pages.debian.net/live-manual/) | Debian source/binary packages | Build tooling |

Debian 13 already publishes official GNOME, KDE Plasma, Xfce and other live
images, including install paths. This makes its packaging and live-image
assembly a concrete baseline rather than a hypothetical design.

## Desktop and macOS-inspired interaction layer

### Primary implementation candidate: KDE Plasma 6

Use the complete Plasma workspace as the first serious desktop foundation
candidate. It already supplies a compositor/window manager, shell, panels,
widgets, launcher/search, overview/workspaces, notifications, settings,
multi-monitor integration, power controls, and desktop integration. Nexus
should first assemble and evaluate these capabilities, then develop its own
visual language, workflow, defaults, and focused shell extensions.

Important upstream components (official KDE source forge is
https://invent.kde.org/; GitHub mirrors are not always the canonical
contribution location):

- `plasma-workspace` — desktop shell, panels, session and core workspace
- `plasma-desktop` — desktop interaction and configuration modules
- `kwin` — Wayland compositor and window management
- `systemsettings` — central settings application
- `dolphin` — file manager
- `konsole` — terminal
- `spectacle` — screenshots and screen capture
- `plasma-systemmonitor`, `libksysguard`, `ksystemstats` — system monitoring
- `plasma-nm`, `plasma-pa`, `bluedevil` — network, audio and Bluetooth UI
- `powerdevil`, `kscreen`, `kscreenlocker` — power, display and lock screen
- `discover` — software center / package frontend candidate
- `xdg-desktop-portal-kde` — desktop portal backend
- `breeze`, `breeze-gtk`, `breeze-icons`, `qqc2-breeze-style` — theme and
  toolkit integration references

The macOS-like dock should initially be implemented with Plasma's native panel
and task manager. Do not make Latte Dock a hard dependency; assess its current
Plasma 6 compatibility and maintenance independently. Do not copy Apple assets,
icons, fonts, or proprietary UI code.

### Comparison/reference candidates (not selected)

- GNOME Shell + Mutter: https://gitlab.gnome.org/GNOME/gnome-shell and
  https://gitlab.gnome.org/GNOME/mutter. Mature alternative and UX reference;
  Debian 13 packages GNOME 48.
- COSMIC: https://github.com/pop-os/cosmic-epoch. Strong reference for a
  cohesive Rust desktop, launcher, panel, settings, file manager and store.
  Keep behind a research/compatibility gate: it is a separate moving component
  ecosystem and its upstream README documents distribution-specific dependency
  and packaging requirements.
- Labwc / Waybar: retain only as historical prototype reference, not as the
  planned product desktop.
- XFCE: not a product direction; do not reintroduce it as the Nexus desktop.

## System services and platform capabilities

| Capability | Mature project / source | Planned integration |
|---|---|---|
| Networking | NetworkManager, https://networkmanager.dev/ | Debian packages; D-Bus clients and policy |
| Audio/video routing | PipeWire, https://pipewire.org/; WirePlumber, https://pipewire.pages.freedesktop.org/wireplumber/ | Debian packages |
| Bluetooth | BlueZ, https://www.bluez.org/ | Debian packages + Plasma Bluetooth UI |
| Firmware updates | fwupd, https://fwupd.org/ | Debian packages; device and signature validation |
| Application sandbox / bundles | Flatpak, https://flatpak.org/; OSTree, https://ostreedev.github.io/ostree/ | Debian packages; portal and permission integration |
| Privilege authorization | polkit, https://github.com/polkit-org/polkit | Debian packages; narrow service policies |
| Mandatory access control | AppArmor, https://apparmor.net/ | Debian packages and maintained profiles |
| Firewall | nftables, https://netfilter.org/projects/nftables/ | Debian packages; safe default policy |
| Disk encryption | cryptsetup/LUKS, https://gitlab.com/cryptsetup/cryptsetup | Debian packages; installer/recovery design |
| Session/display | SDDM or another display manager, selected with desktop validation | Debian packages; session lifecycle tests |
| Crash reporting | systemd-coredump and desktop-native reporting | Debian packages; privacy policy |

## User applications and developer platform

| Area | Candidate | Notes |
|---|---|---|
| File management | Dolphin | Primary KDE integration candidate |
| Terminal | Konsole | Primary KDE integration candidate |
| Screenshots | Spectacle | Primary KDE integration candidate |
| System monitor | Plasma System Monitor / KSysGuard libraries | Primary KDE integration candidate |
| Browser | Firefox ESR or Chromium from Debian | Evaluate support, security cadence and codecs |
| Office | LibreOffice | Mature productivity suite |
| Archive handling | Ark + standard archive libraries | KDE integration |
| Editor / IDE | Kate, VS Code-compatible alternatives, VSCodium where licensing permits | Developer profile; verify licenses and update source |
| Containers | Podman, Buildah, distrobox | Developer profile; rootless by default |
| Virtualization | QEMU, libvirt, virt-manager | Optional developer profile |
| Windows compatibility | Wine | Optional compatibility layer; app-specific testing |
| Games | Steam/Proton | Optional gaming profile; not a base OS dependency |
| Toolchains | GCC, LLVM/Clang, Rust, Go, Python, Git, CMake, Meson, Ninja | Optional selectable developer toolchains |

## Nexus Intelligence

- Keep AI optional for system operation and local-first in product behavior.
- Evaluate llama.cpp (https://github.com/ggml-org/llama.cpp) as a local inference
  runtime candidate, not as a required base package.
- Models are separate artifacts with their own licenses, provenance, resource
  requirements and user consent. Do not bundle a model until each is reviewed.
- No model may receive unrestricted root, shell, or arbitrary-code execution.
  All system actions must pass through a narrow, auditable permission broker.

## Excluded or deferred

- No custom kernel fork unless benchmark-backed requirements cannot be met by
  Debian's maintained kernel.
- No custom compositor before evaluating KWin and the complete Plasma session.
- No reimplementation of file manager, terminal, notifications, settings,
  networking, audio, installer, or package manager when mature components fit.
- No blind import of all GNOME and COSMIC code into the product image. They are
  comparison candidates, not simultaneous desktop dependencies.
- No reliance on a project merely because its GitHub mirror exists. Confirm the
  canonical forge, supported release series, license and Debian packaging.
- Latte Dock is not a committed dependency; native Plasma panel is the baseline
  dock/taskbar route.

## Next engineering gates

1. Build a package/source manifest for Debian 13 amd64 and arm64; resolve all
   package names and dependency closures from signed repositories.
2. Compare Plasma and GNOME complete sessions on identical hardware/VM profiles.
3. Prototype the Plasma session with Nexus branding and the macOS-inspired
   interaction requirements, using only supported extension points.
4. Validate installer, first boot, updates, rollback, recovery, Secure Boot,
   encryption, networking, audio, Bluetooth, power and multi-monitor behavior.
5. Generate license inventory and SBOM before shipping any assembled image.
6. Only after these gates, decide which upstream projects need pinned Git
   checkouts or downstream patches. Keep upstream source out of the Nexus tree
   unless there is a reproducible build reason to vendor it.
