# Nexus OS

Nexus OS is an independent, professional Linux-based desktop operating system. It retains the Linux kernel and aims to deliver a polished, macOS-inspired desktop experience with a distinctly Nexus identity and a primary focus on software developers.

The long-term product contract is defined in [Product Requirements](docs/PRODUCT_REQUIREMENTS.md), with delivery sequencing in the [Engineering Roadmap](docs/ROADMAP.md). The desktop experience is detailed in [Nexus Desktop UX Direction](docs/NEXUS_DESKTOP_UX.md), and current compositor/session candidates are tracked in [ADR 0001](docs/adr/0001-desktop-platform-prototype.md). Build isolation for those experiments is specified in [ADR 0005](docs/adr/0005-isolated-desktop-candidate-build-profiles.md).

## Product direction

Nexus combines four first-class goals:
- A carefully optimized Linux foundation with maintainable kernel updates.
- A cohesive, polished desktop with a Nexus identity and macOS-level interaction quality.
- A developer-first workstation with curated toolchains, project isolation, containers, debugging, and diagnostics.
- Nexus Intelligence: a local-first assistant, enabled by default but fully disableable, which can converse and perform explicitly authorized system actions.

Low resource use is a requirement across all components. AI models are loaded on demand, not kept resident by default; core OS operation never depends on AI or network access. No model, compositor, toolkit, or kernel patch is selected without evidence and testing.

## Current implementation

The first engineering milestone establishes a Debian live-image build workflow using **Debian 13 (trixie)** and `live-build`. The initial image uses XFCE as a practical, replaceable desktop baseline. XFCE is temporary scaffolding, not the final Nexus desktop.

The image targets amd64 UEFI/BIOS hybrid boot and provides:
- Linux kernel and Debian live boot
- XFCE desktop, LightDM, NetworkManager, and Thunar
- PipeWire audio stack
- Common firmware and hardware diagnostics
- Git, compiler toolchain, GDB, and basic network diagnostics
- Firefox ESR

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

The first candidates are LXQt + labwc (lean-first) and a KWin Wayland feature-completeness comparison. Wayfire remains an optional visual-effects candidate. Debian 13/Trixie does not currently package the upstream `lxqt-wayland-session` integration, so session startup must be proven for each candidate rather than inferred from upstream support. Candidate images will use isolated build trees; the default XFCE image must not accumulate multiple desktop stacks. No compositor or toolkit is locked in until comparable measurements and UX tests are available. Candidate staging is implemented by `scripts/prepare_desktop_profile.py`; see [`profiles/README.md`](profiles/README.md). It requires a complete, Trixie-validated manifest and writes to a new directory outside the repository. Candidate manifests remain intentionally unpopulated until the package/session feasibility gate passes.

After a candidate desktop has settled at idle, run this read-only resource snapshot:

```sh
python3 scripts/desktop-benchmark.py --seconds 10 > desktop-benchmark.json
```

Compare candidates using the same VM hardware, display resolution, graphics mode, applications, and idle workload. The repeatable protocol, sampling rules, and non-resource validation gates are defined in [ADR 0004](docs/adr/0004-desktop-benchmark-methodology.md). The report includes available RAM, system-wide CPU activity during the sampling interval, and the largest processes by proportional set size (PSS), alongside RSS. PSS apportions shared pages across processes; RSS counts those pages in each process. PSS is read from `/proc/<pid>/smaps_rollup` where permitted, with RSS-only fallback. It does not measure login time or input latency; those require separate timed and interactive tests.

## Debian package preview boundary

Nexus uses Debian APT/dpkg as its package-management foundation. The current
package service supports **read-only install/remove previews only**; it does
not apply package changes. Preview execution is intended to run as the logged-in
user without privilege escalation. CI includes an integration check that runs
an APT simulation as an ordinary, non-root account.

Real package mutations are deferred to a separately reviewed privileged
service and a narrow authorization model. The desktop UI must not run root
commands or pass arbitrary commands to a privileged service. See
[ADR 0002](docs/adr/0002-debian-package-transaction-architecture.md) and
[ADR 0003](docs/adr/0003-package-service-privilege-boundaries.md).

## Launcher core

The launcher is split into a toolkit-independent service and controller:
- Search and category filters can be combined.
- Favorites are persisted per user with restrictive file permissions.
- Keyboard navigation supports Up/Down, Home, End, and Enter.
- Enter returns a trusted desktop ID only; the UI must pass it to the action broker. The controller never executes a process.
- The GUI toolkit remains undecided pending memory, startup, accessibility, and interaction measurements.

## VM boot smoke test

Install QEMU and its graphical frontend (`qemu-system-x86 qemu-system-gui xorriso`), then boot an ISO interactively:

```sh
make vm-test ISO=live-image-amd64.hybrid.iso
```

For UEFI, use `scripts/test-iso-vm.sh --uefi image.iso` after installing OVMF. The VM has no virtual hard disk. Follow the [VM smoke-test checklist](docs/VM_SMOKE_TEST.md) and record actual results. This is a manual harness, not an automated boot assertion.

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

- AI is enabled by default in the intended installed product, but is fully disableable and must not be required for normal operation.
- AI never receives unrestricted system privileges; supported actions go through a validated, permission-checked API.
- Local models are loaded on demand; no large model is bundled in the base ISO.
- Preserve upstream Linux security and update mechanisms.
- Keep the system modular, accessible, measurable, and testable.
- Keep the working live-image path bootable while the Nexus desktop is developed.
