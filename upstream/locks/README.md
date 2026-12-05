# Debian Trixie source-version lock

- Scope: Debian 13 (trixie), amd64.
- Input manifest: `upstream/debian-source-packages.txt`.
- Lock: `upstream/locks/debian-trixie-amd64-source-lock.tsv`.
- The rows record the requested source name, resolved Debian source package name, exact version, and Debian pool directory.
- The lock was transcribed from the successful CI source-version-lock artifact for run [47499532416](https://github.com/Mzarmehi1390/nexus-os/actions/runs/47499532416). That artifact contained 53 entries.
- This is a metadata lock, not a source mirror: it does not mean source trees are vendored or built.
- It does not assert license compatibility, source archive checksums, build dependencies, or source-to-binary relationships. Those require separate evidence.

Validate locally with:

```sh
python3 scripts/validate-debian-source-lock.py
```

Refresh the lock only after generating a new source lock from signed Debian Trixie `deb-src` metadata, reviewing the diff, and updating the lock and its provenance together.
