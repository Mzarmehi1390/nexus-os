# Desktop candidate profiles

Candidate package manifests live here, outside live-build's active
`config/package-lists/` directory. Do not put `.list.chroot` files in the
active directory for experiments: live-build consumes package lists
additively, which would contaminate the default XFCE image.

A candidate manifest must be a **complete package list** for that image, not
just a list of packages to add to XFCE. Populate a profile only after checking
all package names against Debian 13/Trixie and documenting how the display
manager discovers and starts the intended session.

Prepare an isolated tree (the output must be outside this repository):

```sh
python3 scripts/prepare_desktop_profile.py \
  --profile labwc \
  --output /tmp/nexus-labwc-build
```

The tool copies the shared live-build configuration and chroot overlays,
replaces the package-list directory with exactly the selected profile
manifest, copies the guarded ISO build entrypoint, and writes
`NEXUS_BUILD_PROFILE`. It never builds the ISO itself.

Profile directories are intentionally not populated with candidate package
manifests yet. The Debian Trixie package/session feasibility gate in ADR 0001
must pass first. The existing root configuration remains the XFCE bootstrap.
