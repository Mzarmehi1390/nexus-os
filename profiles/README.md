# Desktop candidate profiles

Candidate package manifests live here, outside live-build's active
config/package-lists/ directory. Do not put .list.chroot files in the
active directory for experiments: live-build consumes package lists
additively, which would contaminate the default XFCE image.

A candidate manifest must be a **complete package list** for that image, not
just a list of packages to add to XFCE. The labwc profile is the first
standalone candidate. It combines the Debian Trixie labwc compositor with
Waybar, wallpaper/notification clients, portals, common utilities, and a
first-party GTK launcher backed by Nexus's trusted application catalog and
typed action broker. The launcher UI uses the existing toolkit-independent
search, category, selection, and favorites controller.

Profile overlays contain only profile-specific configuration and UI
entrypoints. The canonical Python implementation lives once under the
top-level `nexus/` source tree. The staging tool copies that source tree into
the target image, preventing checked-in deployment copies from drifting away
from the source of truth.

Its profile overlay supplies a LightDM default-session setting, a minimal
labwc keymap/menu/autostart, and a Waybar panel configuration. The staging
tool merges that overlay into the copied chroot includes and marks the labwc
autostart executable. These upstream components are scaffolding for evaluation,
not the final Nexus shell or a production desktop decision.

Prepare an isolated tree (the output must be outside this repository):

```sh
python3 scripts/prepare_desktop_profile.py \
  --profile labwc \
  --output /tmp/nexus-labwc-build
```

The tool copies the shared live-build configuration and chroot overlays,
replaces the package-list directory with exactly the selected profile
manifest, stages the canonical Nexus Python source, copies the guarded ISO
build entrypoint, and writes NEXUS_BUILD_PROFILE. It never builds the ISO
itself.

Automatic CI resolves the direct packages in each candidate manifest against
the pinned Debian Trixie repositories and runs regression tests. This is a
package-availability check, not proof that the image boots. To build ISO
artifacts, use Actions → Build configuration → Run workflow and enable
`build_iso`; both the default and labwc images are built. Complete the VM
smoke test before calling either image usable. The existing root
configuration remains the XFCE bootstrap and is not modified by profile
staging.
