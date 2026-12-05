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

## What this does not claim

A successful download is not the same as integrating or building a component.
Each source must still be reviewed for license, Debian patch series, security
support, build dependencies and compatibility. Build only the source packages
that need downstream changes; otherwise prefer Debian's signed binary packages.

Exact source versions and checksums are resolved from the configured signed
Debian archive at acquisition time. A later reproducible-release milestone must
record the selected archive snapshot, source versions, .dsc checksums and SBOM.
