# Debian live-build package profiles

The initial product foundation targets Debian 13 (trixie), amd64 first. Package
profiles are split so the base desktop stays independent from optional
developer and compatibility tooling.

## Profiles

- `nexus-desktop.list.chroot`: Plasma 6 desktop, session services, common
  desktop applications, networking, audio, firmware, security and portals.
- `nexus-developer.list.chroot`: optional compilers, language toolchains,
  containers and virtualization tools.
- `nexus-compatibility.list.chroot`: optional Windows application compatibility.

The desktop profile uses Debian's `kde-plasma-desktop` metapackage instead of
assembling a partial Plasma shell by hand. Debian's metapackage dependency
closure is maintained by Debian's KDE team.

## Required repository components

The firmware profile requires Debian's `non-free-firmware` component. The
build must retain Debian's signed repository metadata and enable the components
used by the selected packages:

`main contrib non-free non-free-firmware`

Do not disable APT signature verification.

## Package validation

Run on Debian 13:

```sh
bash scripts/validate-debian-packages.sh
```

The script performs an APT simulation only. It does not install packages,
produce an ISO, or verify a booted desktop.

## Image assembly

The next stage will add a pinned live-build configuration. The intended
configuration is Debian trixie, amd64, hybrid ISO output, with the Nexus desktop
profile selected. Do not treat this package profile as a bootable image until
live-build, ISO metadata checks, checksum verification and VM boot tests pass.
