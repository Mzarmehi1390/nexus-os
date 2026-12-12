# Foundation source-coverage gap register

**Status:** open engineering gate; full 684-source acquisition is now wired to the generated lock  
**Baseline:** Debian 13 (trixie), amd64 first  
**Last reviewed:** 2026-12-08  
**Scope:** reconcile the machine-resolved 684-source lock with the selected default/developer/compatibility package manifests and the mandatory Foundation BOM.

This register intentionally separates binary package names from Debian source package names. They are not interchangeable: metapackages, virtual packages and binary packages can be built from differently named source packages. Do not append a guessed source name to the lock.

## Verified baseline

- The committed TSV at upstream/locks/debian-trixie-amd64-source-lock.tsv is still a 74-source historical snapshot. The acquisition workflow generates the complete 684-source TSV at runtime from SOURCE-LOCK.json using scripts/materialize-debian-source-lock.py; do not treat the committed TSV as the complete closure.
- CI run [48039472700](https://github.com/Mzarmehi1390/nexus-os/actions/runs/48039472700) completed both acquisition and extraction jobs successfully.
- The full APT install closure resolved 1,597 binary-package records to 673 unique Debian source packages with zero unresolved records. The generated lock contains 684 sources after 11 explicit foundation source entries.
- Acquisition verification reported 2,385 local SHA-256 entries, 1,701 .dsc payload checksums, and all 684 locked source descriptors. The extraction job successfully unpacked all 684 descriptors using dpkg-source -x.
- The extraction report records 684 expected and 684 extracted descriptors. The provenance JSON contains 684 source records.
- The presence-only inventory found the exact debian/copyright path in 682 trees. Follow-up inspection of Debian Sources confirmed alternate files for the other two: libxcb 1.17.0-2 has debian/copyright.debian and top-level COPYING; libxcrypt 1:4.4.38-1 has debian/copyright.in plus COPYING.LIB and LICENSING. The two MISSING results were false negatives caused by the audit's filename assumption, not proof that license material is absent. See the [libxcb source tree](https://sources.debian.org/src/libxcb/1.17.0-2/) and [libxcrypt source tree](https://sources.debian.org/src/libxcrypt/1:4.4.38-1/). This remains a file-presence inventory, not legal clearance; all source trees still require license-expression, file-level and redistribution review.
- The source archive artifact is 5,434,885,225 bytes (about 5.43 GB; 90-day retention). Extracted source-tree parts are 12,625,354,440 bytes (about 12.63 GB across 35 parts; 30-day retention). The reports artifact is also temporary (30-day retention). No permanent source mirror or Git-vendored source tree exists yet.
- The active default desktop package list is config/package-lists/nexus-desktop.list.chroot; developer and compatibility profiles are resolved separately.
- This closure is package-source coverage for the declared APT profiles, not proof that every source project is selected for the final product, built by Nexus, integrated, or runtime-verified. A complete image SBOM and integration/runtime evidence remain outstanding.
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

The previous 74-source milestone is superseded by the successful 684-source acquisition and extraction run. The two APT resolver defects were corrected: candidate selection now fails closed, and binary-name aliases are canonicalized to the source paragraph's Package field. The latest run proves that all 684 generated source pins were acquired, checksum-verified and extracted. The extraction artifact contains 35 parts, with checksums recorded in PARTS-SHA256SUMS.

This does **not** mean all 684 projects are vendored in Git or integrated into Nexus. GitHub Actions artifacts are temporary; durable source-mirror storage and provenance retention remain open. The next gates are: improve the automated license-material inventory to recognize alternate filenames and templates, then build a human-reviewed license/redistribution inventory and SPDX/CycloneDX SBOM, resolve the remaining installer/Secure Boot/accessibility/firmware coverage gaps, then validate the complete boot-to-desktop and installation/recovery paths. Keep optional developer and compatibility packages distinct from the mandatory default image.