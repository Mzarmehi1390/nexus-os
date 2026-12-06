# Foundation source-coverage gap register

**Status:** open engineering gate  
**Baseline:** Debian 13 (trixie), amd64 first  
**Last reviewed:** 2026-12-06  
**Scope:** reconcile the current 53-entry Debian source lock with the actual default image package set and the mandatory Foundation BOM.

This register intentionally separates binary package names from Debian source package names. They are not interchangeable: metapackages, virtual packages and binary packages can be built from differently named source packages. Do not append a guessed source name to the lock.

## Verified baseline

- `upstream/locks/debian-trixie-amd64-source-lock.tsv` contains 53 unique source package entries with exact versions and pool directories.
- The 53 source archives passed local SHA-256 verification; their extracted source trees were validated in CI.
- The active default desktop package list is `config/package-lists/nexus-desktop.list.chroot` and is mirrored by `live/config/package-lists/nexus.list.chroot`.
- The current list includes Plasma, KWin, SDDM, core KDE applications, NetworkManager, PipeWire, BlueZ, fwupd, AppArmor, nftables, cryptsetup, firmware metapackage(s), and Noto/Hack fonts.
- The source lock is a selected source collection, not yet a complete binary-to-source bill of materials. Exact source mapping for every installed binary package has not been generated.

## Required source-resolution work

Resolve the following binary package names and package families against the signed Debian Trixie binary and source indexes. Record the actual `Source:` field, exact source version, architecture, component and source checksums. A blank/absent `Source:` field must be handled according to Debian metadata semantics, not guessed.

| Binary package / package family | Why it is in scope | Current status |
|---|---|---|
| `debian-archive-keyring` | Repository trust bootstrap and keyring rotation | Not present in 53-source lock; resolve source |
| `firefox-esr` | Browser included in default image | Not present in 53-source lock; resolve source |
| `fonts-noto`, `fonts-noto-color-emoji`, `fonts-hack` | Unicode, emoji and developer font coverage | Not explicitly represented in 53-source lock; resolve source mapping |
| `firmware-linux` and selected firmware binary packages | Hardware enablement; firmware is split across source families and license areas | Source-family mapping and redistribution review outstanding |
| `shim-signed`, signed GRUB EFI packages and related Secure Boot packages | Secure Boot chain where supported | Exact package selection and source mapping outstanding |
| Accessibility packages and toolkit bridges (including Orca/AT-SPI where selected) | Assistive technology and accessibility acceptance | Package selection and source mapping outstanding |
| Installer binary package closure and installer udebs | Disk install, encryption and first-boot path | Existing `debian-installer` source entry is not proof of complete installer closure |

The list above is a resolution queue, not a declaration that all packages must be installed by default. Keep firmware, Secure Boot and accessibility selections tied to hardware, licensing, threat-model and user-experience decisions.

## Required machine-generated outputs

1. A binary package manifest from the exact live-build package lists and resolved dependency closure.
2. A binary-to-source mapping generated from signed Trixie metadata, including source version and architecture.
3. A coverage report showing which source packages are already pinned, which need to be added to the source lock, and which are intentionally excluded.
4. SPDX or CycloneDX SBOM for the resulting image, with package URLs and source relationships where available.
5. A separate firmware/license report identifying non-free firmware and redistribution conditions.

## Acceptance criteria

- No source package name is inferred from a binary package name.
- Every installed binary package is mapped to a source package or explicitly documented as an exception.
- Every added source is acquired, checksum-verified, extracted, and included in provenance output.
- The source lock, manifest, and CI expected counts are updated together and tested in one change.
- Optional developer/compatibility profiles are reported separately from the mandatory default image.
- A complete source coverage report does not imply that packages are integrated or runtime-verified; those remain separate gates.

## Current conclusion

The 53-source extraction milestone is real and reproducible, but it does not yet close Foundation BOM coverage. The next source-import expansion must be driven by the signed binary-to-source mapping of the actual default image and its mandatory runtime dependencies—not by importing every inventoried upstream project indiscriminately.
