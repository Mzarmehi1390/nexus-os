# Debian Trixie source-version lock

- Scope: Debian 13 (trixie), amd64.
- Input manifest: upstream/debian-source-packages.txt.
- Committed TSV: upstream/locks/debian-trixie-amd64-source-lock.tsv.
- The committed TSV is a 74-source historical snapshot. It records requested names, canonical Debian source package names, exact versions and Debian pool directories; it is not the complete dependency closure.
- CI run [48039472700](https://github.com/Mzarmehi1390/nexus-os/actions/runs/48039472700) resolved the current default, developer and compatibility APT install closures to 1,597 binary-package records and 673 unique source packages. After 11 explicit foundation source entries, the generated acquisition lock contained 684 source packages.
- The complete 684-row lock is materialized during the acquisition workflow from signed Debian Trixie metadata and passed to the extraction job as an artifact. It is not yet committed as a permanent lock file.
- All 684 source descriptors and their payload checksums were verified, and all 684 source trees were extracted in that CI run. The source archives and extracted trees are temporary GitHub Actions artifacts, not a permanent source mirror or Git-vendored source tree.
- The 684-source provenance and extraction reports are separate from license clearance, SBOM generation, package building, integration and runtime verification.


Validate locally with:

```sh
python3 scripts/validate-debian-source-lock.py
```

Refresh the lock only after generating a new source lock from signed Debian Trixie `deb-src` metadata, reviewing the diff, and updating the lock and its provenance together.
