# Upstream source acquisition

## Policy

For components already maintained and integrated by Debian, acquire Debian
source packages rather than creating independent Git clones. A Debian source
package carries the upstream source archive, Debian packaging, patch series,
and source checksums in its `.dsc` metadata. This keeps the integration aligned
with the exact binary packages used by the OS.

The source package names are listed in `debian-source-packages.txt`.

## Enable signed source repositories

On a Debian 13 machine, configure the same Debian suites and components for
binary and source packages. For deb822 sources, include `deb-src` in the
`Types:` field, for example:

```
Types: deb deb-src
URIs: https://deb.debian.org/debian
Suites: trixie trixie-updates
Components: main contrib non-free non-free-firmware
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg
```

Configure the matching security source suite separately, using Debian's
official security archive and the same signed keyring. Never add an unsigned
repository or turn off APT authentication.

## Download

```sh
bash scripts/fetch-debian-sources.sh
```

Archives are written to `.cache/debian-sources/`, which is intentionally not
committed to Git. The script checks source metadata before downloading and
writes SHA-256 hashes for the downloaded files. The Debian `.dsc` files also
contain the source package's declared checksums.

## Latest full-closure acquisition (2026-12-08)

The successful end-to-end run is [48039472700](https://github.com/Mzarmehi1390/nexus-os/actions/runs/48039472700).

- Scope: 684 exact Debian Trixie source-package pins generated from the default, developer and compatibility APT install closures, plus explicit foundation entries.
- Resolution: 1,597 binary-package records mapped to 673 unique source packages with zero unresolved records; the generated lock contains 684 sources after 11 explicit entries.
- Integrity: 2,385 local SHA-256 entries and 1,701 .dsc payload checksums verified; all 684 locked source descriptors matched.
- Extraction: all 684 descriptors were extracted with dpkg-source -x.
- Artifacts: source archives 5,434,885,225 bytes (90-day retention); extracted source trees 12,625,354,440 bytes in 35 parts (30-day retention); provenance/integrity reports (30-day retention).
- Presence audit: 682 trees contain the exact debian/copyright path. Debian Sources confirms alternate copyright/license files for the other two: libxcb has debian/copyright.debian and COPYING; libxcrypt has debian/copyright.in, COPYING.LIB and LICENSING. The original MISSING results were filename-assumption false negatives. This is only a file-presence check, not a license clearance.
- The committed 74-row TSV is historical; the complete 684-row lock is generated during CI and is carried into extraction as an artifact.

Artifacts are temporary and expire. Until a durable mirror or controlled storage is implemented, this is verified CI acquisition/extraction, not permanent vendoring.

## What this does not claim

A successful download is not the same as integrating or building a component.
Each source must still be reviewed for license, Debian patch series, security
support, build dependencies and compatibility. Build only the source packages
that need downstream changes; otherwise prefer Debian's signed binary packages.

Exact source versions and checksums are resolved from the configured signed
Debian archive at acquisition time. A later reproducible-release milestone must
record the selected archive snapshot, source versions, .dsc checksums and SBOM.
