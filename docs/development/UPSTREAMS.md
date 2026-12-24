# Upstream Dependency and Fork Policy

## 1. Required upstreams

| Project | Purpose | URL | Status |
|---|---|---|---|
| Linux kernel | OS kernel and drivers | https://kernel.org/ | Selected; exact LTS patch to pin in M1 |
| Debian | Minimal userspace, packages and base tooling | https://www.debian.org/ | Selected; stable release/snapshot to pin |
| systemd | Init, service supervision, boot integration and udev | https://systemd.io/ | Selected; version follows pinned Debian |
| Sway | Wayland compositor for v1 | https://swaywm.org/ | Selected (ADR-0005); version follows pinned Debian Stable package |
| wlroots | Compositor library used by Sway | https://gitlab.freedesktop.org/wlroots/wlroots | Transitive dependency of Sway; no direct Nexus patches in v1 |
| Wayland | Display protocol | https://wayland.freedesktop.org/ | Selected |
| Mesa | Open graphics stack | https://mesa3d.org/ | Selected; driver support hardware-dependent |
| libinput | Input device handling | https://www.freedesktop.org/wiki/Software/libinput/ | Selected |
| PipeWire | Audio/media services | https://pipewire.org/ | Optional profile |
| VS Code / Code - OSS | IDE source | https://github.com/microsoft/vscode | Required; exact commit to pin |
| Electron | IDE desktop runtime | https://www.electronjs.org/ | Required initially; version follows VS Code |
| Node.js | IDE extension host/runtime | https://nodejs.org/ | Required; version follows VS Code |

## 2. Pinning policy

- Pin exact source commits, package versions or immutable Debian snapshots before producing release artifacts.
- Do not float kernel, Rust, Electron, Chromium, Node.js or system library versions in release builds.
- Record licenses, security advisories, build flags, source hashes and update policy.
- Prefer distribution-maintained packages where they meet the pinned compatibility requirements.
- Keep Nexus patches minimal and isolated; upstream generic fixes where practical.
- Do not add a dependency without checking target support, maintenance, license, security and measured footprint.

## 3. M1 pinned inputs

M1 pins these inputs in `scripts/build-rootfs.sh`, `scripts/build-image.sh` and the generated `out/m1-build-info.txt`:

| Input | Pinned value | Purpose |
|---|---|---|
| Debian suite | Debian 13.8 (`trixie`) | Base userspace |
| Debian snapshot | `https://snapshot.debian.org/archive/debian/20261224T083628Z` | Reproducible APT source |
| Kernel | `linux-image-6.12.117+deb13-amd64` (6.12.117-1) | Upstream Debian Linux LTS kernel package |
| systemd | 257.13-1~deb13u1 | Init, udev, networkd, resolved, timesyncd |
| systemd-boot | 257.13-1~deb13u1 (`systemd-bootx64.efi` sha256 recorded) | UEFI boot manager |
| Bootloader layout | systemd-boot type #1 entries in a 128 MiB FAT32 ESP, fixed GPT GUIDs | Reproducible disk layout |
| Package set | `config/base/packages.list` + `config/base/packages.lock` (148 exact package versions; full list in manifest) | Minimal Base profile; lock verified against installed manifest |
| Archive keyring | `debian-archive-keyring 2025.1` `.deb` sha256 `9ea7778e443144ca490668737a8ab22dd3e748bb99e805e22ec055abeb3c7fac` | Pinned keyring fetched and verified by CI |

Licenses: Debian base packages are covered by their individual Debian copyright files (predominantly GPL/LGPL/BSD/MIT); systemd is LGPL-2.1-or-later; Linux kernel is GPL-2.0-only; systemd-boot is LGPL-2.1-or-later. The full package manifest is published with each image.

## 4. Historical note

Redox was evaluated as an initial candidate and superseded by ADR-0004. It is not a v1 dependency.

Smithay, Niri, labwc, Wayfire, Hyprland and COSMIC were evaluated for the v1 compositor role and not selected (ADR-0005). Sway (wlroots) is the selected compositor; labwc is the documented fallback if M2 proves the Sway window-model mapping unacceptable.