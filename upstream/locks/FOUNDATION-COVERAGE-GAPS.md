# Foundation source-coverage gap register

**Status:** open engineering gate; full 684-source acquisition is now wired to the generated lock  
**Baseline:** Debian 13 (trixie), amd64 first  
**Last reviewed:** 2026-12-06  
**Scope:** reconcile the machine-resolved 684-source lock with the selected default/developer/compatibility package manifests and the mandatory Foundation BOM.

This register intentionally separates binary package names from Debian source package names. They are not interchangeable: metapackages, virtual packages and binary packages can be built from differently named source packages. Do not append a guessed source name to the lock.

## Verified baseline

- The committed TSV remains a 74-source historical snapshot. The acquisition workflow now regenerates the complete TSV from `SOURCE-LOCK.json` at runtime using `scripts/materialize-debian-source-lock.py`, so acquisition and verification consume the same generated lock rather than the stale snapshot.
- All 74 locked source descriptors were acquired from signed Debian Trixie metadata, archive checks passed, and CI extracted all 74 source trees with `dpkg-source -x`. The extraction report records 74 expected and 74 extracted descriptors. The provenance JSON contains 74 entries, and all 74 source trees contain `debian/copyright` files. This is a presence audit only, not a complete license-expression or redistribution-rights review.
- The active default desktop package list is `config/package-lists/nexus-desktop.list.chroot` and is mirrored by `live/config/package-lists/nexus.list.chroot`.
- The current list includes Plasma, KWin, SDDM, core KDE applications, NetworkManager, PipeWire, BlueZ, fwupd, AppArmor, nftables, cryptsetup, firmware metapackage(s), and Noto/Hack fonts.
- CI generated `BINARY-SOURCE-MAP.json` for 56 direct package-list entries across default (31), developer (23) and compatibility (2) profiles: 0 unresolved and 56 exact source-version matches, covering 49 unique source packages.
- This is direct package-list coverage, not the full transitive installed-package closure. A complete image SBOM and dependency-closure map remain outstanding.
- The first successful extraction run split the compressed source-tree archive into 18 parts, but its workflow uploaded only parts 000–003. The workflow has now been corrected to upload the complete `part-*` set as one artifact; a fresh run must confirm that every part is retained and checksums match.

## Required source-resolution work

Resolve the following remaining binary package names and package families against the signed Debian Trixie binary and source indexes. Record the actual `Source:` field, exact source version, architecture, component and source checksums. A blank/absent `Source:` field must be handled according to Debian metadata semantics, not guessed.

| Binary package / package family | Why it is in scope | Current status |
|---|---|---|
| `debian-archive-keyring` | Repository trust bootstrap and keyring rotation | Not present in 53-source lock; resolve source |
| `firefox-esr` | Browser included in default image | Source/version now pinned in expanded lock; archive acquisition pending |
| `fonts-noto`, `fonts-noto-color-emoji`, `fonts-hack` | Unicode, emoji and developer font coverage | Source/version now pinned in expanded lock; archive acquisition pending |
| `firmware-linux` and selected firmware binary packages | Hardware enablement; firmware is split across source families and license areas | `firmware-nonfree` source is pinned; exact selected firmware closure and redistribution review outstanding |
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

The original 53-source extraction milestone is real and reproducible. The expanded 74-source set has been acquired, checksum-verified and extracted in CI; provenance records all 74, with a copyright-file presence check for each. The full APT install closure is now mapped: 1,597 binary package records resolve to 673 exact source package versions with zero unresolved entries; the generated source lock includes 684 sources after adding 11 explicit foundation entries. The committed TSV remains a 74-source historical snapshot, but the acquisition workflow now regenerates a complete 684-source TSV from the machine-resolved lock at runtime, verifies downloaded archives against that generated manifest, carries it into the extraction job, and derives the extraction count from it. The first end-to-end attempt failed during `apt-get source`: APT received a binary package/version pair for `libftdi1` although the corresponding source package is `libftdi`. The first candidate-selection correction did not take effect: its regular expression was double-escaped, so it never matched `Candidate:` and silently fell back to the first metadata paragraph. The resolver now uses the correct expression and fails closed if the candidate is missing or absent from `apt-cache show`, instead of falling back. This fix is committed as `8455651`, but the next acquisition exposed a second, distinct issue: `apt-cache showsrc` can resolve a binary-name alias to a differently named source package. The lock retained the lookup alias (`libftdi1`) instead of the canonical source paragraph's `Package` value (`libftdi`), so `apt-get source` was still passed the alias. The resolver now records the canonical `Package` field from the resolved source paragraph and fails if that field is absent; this correction is committed as `0278c36` and awaits a fresh acquisition run; the additional 610 sources are not yet verified as acquired or extracted. The complete extracted-tree artifact for the 74-source run was uploaded in all 18 parts in a subsequent successful run. Complete image SBOM, full license/firmware redistribution review, Secure Boot and accessibility selections remain open. The next acceptance gate is a successful end-to-end acquisition and extraction run proving all 684 generated source pins were downloaded, checksum-verified and extracted.
