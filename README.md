# Nexus OS

Nexus OS is an independent, professional Linux-based desktop operating system. It retains the Linux kernel and aims to deliver a polished, macOS-inspired desktop experience with a distinctly Nexus identity.

The desktop product direction is documented in [Nexus Desktop UX Direction](docs/NEXUS_DESKTOP_UX.md). The current compositor/session prototype comparison is tracked in [ADR 0001](docs/adr/0001-desktop-platform-prototype.md).

## Desktop product target

The intended experience includes a persistent top bar/global menu, a compact dock, polished window management and workspaces, fast keyboard-first search, a coherent file manager, and unified system settings. The target is macOS-level familiarity and consistency—not a pixel-for-pixel copy of Apple's proprietary interface or assets.

**Low resource use is a first-class requirement.** The core shell and settings should use native, shared components; no Electron-based core shell; minimal resident services; near-zero idle CPU; optional visual effects; and responsive operation on modest hardware. Memory, CPU, login time, and responsiveness must be measured before calling the desktop lightweight.

Linux applications do not all export menus in a common format. Nexus will provide a global menu where applications support it and a consistent fallback for applications that do not.

## Current implementation

The first engineering milestone establishes a Debian live-image build workflow using **Debian 13 (trixie)** and `live-build`. The initial image uses XFCE as a practical, replaceable desktop baseline. XFCE is temporary scaffolding, not the final Nexus desktop.

The image targets amd64 UEFI/BIOS hybrid boot and provides:
- Linux kernel and Debian live boot
- XFCE desktop, LightDM, NetworkManager, and Thunar
- PipeWire audio stack
- Common firmware and hardware diagnostics
- Git, compiler toolchain, GDB, and basic network diagnostics
- Firefox ESR

AI is intentionally not part of the boot-critical or desktop-critical path.

## Build environment

Use a Debian 13 (trixie) amd64 host or VM. Install the build dependencies:

```sh
sudo apt update
sudo apt install --no-install-recommends live-build debootstrap xorriso \
  squashfs-tools grub-pc-bin grub-efi-amd64-bin mtools dosfstools syslinux-utils
```

Build the ISO from the repository root as a normal user:

```sh
make check-deps
make config
make build
```

Or run the guarded entrypoint directly:

```sh
bash scripts/build-iso.sh
```

The build invokes `sudo` for the privileged live-build stage. Generated files are ignored by Git. A SHA-256 checksum is written next to the resulting ISO.

## Desktop prototype and measurement

The first candidates are LXQt + labwc (lean-first) and LXQt + KWin Wayland (feature-completeness comparison). Wayfire remains an optional visual-effects candidate. No compositor or toolkit is locked in until comparable measurements and UX tests are available.

After a candidate desktop has settled at idle, run this read-only resource snapshot:

```sh
python3 scripts/desktop-benchmark.py --seconds 10 > desktop-benchmark.json
```

Compare candidates using the same VM hardware, display resolution, graphics mode, applications, and idle workload. The report includes available RAM, system-wide CPU activity during the sampling interval, and the largest resident processes. It does not measure login time or input latency; those require separate timed and interactive tests. RSS can double-count shared pages, so it must not be treated as exact total memory use.

## Testing

GitHub Actions validates shell syntax, package-list consistency, live-build configuration, builds the full ISO in an ephemeral privileged Debian trixie container, verifies the ISO volume descriptor and SHA-256 checksum, and uploads the ISO plus checksum as a short-lived workflow artifact.

A successful CI build is not equivalent to a VM boot test. VM boot testing remains a separate validation step. Package versions currently follow Debian trixie repositories, so this milestone does not claim bit-for-bit reproducible ISO output.

For a manual boot test, use a disposable VM and attach the generated ISO as a virtual CD-ROM. Do not test an early OS image on a machine containing important data.

## Development commands

| Command | Purpose |
| --- | --- |
| `make check-deps` | Check required build tools |
| `make config` | Generate Debian live-build configuration |
| `make build` | Build the bootable amd64 ISO |
| `make clean` | Remove generated build artifacts |

## Project principles

- AI is optional and never receives unrestricted system privileges.
- Normal desktop operation must not depend on network access or AI services.
- Preserve upstream Linux security and update mechanisms.
- Keep the system modular, accessible, measurable, and testable.
- Keep the working live-image path bootable while the Nexus desktop is developed.
