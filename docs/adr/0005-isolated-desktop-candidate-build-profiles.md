# ADR 0005: Isolated desktop candidate build profiles

- **Status:** Proposed
- **Date:** 2026-12-02
- **Scope:** Build-time separation for desktop experiments

## Context

The current live image is a known bootstrap artifact using XFCE. Desktop experiments must not silently add multiple desktop environments to that image: doing so invalidates resource comparisons, increases the default image footprint, and makes failures harder to attribute.

Debian live-build consumes package lists from the active config tree. Keeping several candidate `.list.chroot` files in the same active `config/package-lists` directory is not a safe profile mechanism because the lists are additive inputs to one image.

The desktop candidates also have suite-specific packaging constraints. In particular, `lxqt-wayland-session` is not available in Debian 13/Trixie, while `labwc` and `kwin-wayland` are. Candidate profiles must be checked against the pinned suite rather than copied from newer Debian documentation.

## Decision

Use isolated, generated build directories for candidate images:

1. Keep the existing root `config/` and XFCE package list as the stable bootstrap build.
2. Store candidate-specific package manifests and session setup under `profiles/<profile>/`, outside the active live-build package-list directory.
3. A profile-preparation tool must create a fresh temporary build tree from the same source revision, copy the shared live-build configuration and chroot overlays, and install exactly one selected candidate package list.
4. The tool must reject unknown profile names, missing/empty manifests, duplicate package entries, and any attempt to write into the repository's active `config/package-lists` directory.
5. The generated tree must include a profile identity marker so benchmark artifacts can be tied to the exact candidate and source revision.
6. Build output and checksums remain inside the isolated tree until explicitly copied to a caller-selected output directory.
7. Candidate builds must never mutate the tracked XFCE package list or generated state in the repository root.

The first candidate profiles will only be populated after direct package availability and session-startup feasibility are verified for Debian 13/Trixie. Do not mix Debian suites to satisfy a profile.

## Validation requirements

- Unit tests prove that each generated tree contains exactly one candidate manifest and no other candidate's package list.
- Unit tests prove the base XFCE package list is byte-for-byte unchanged after preparation.
- Unit tests reject path traversal and destinations inside the repository's active build tree.
- CI validates profile metadata and manifest syntax without building every candidate ISO on every push.
- Candidate ISO builds run separately and use the same Debian suite, architecture, base package set, and build settings.
- No candidate is considered bootable until it passes the manual/automated VM smoke-test gate and its session is confirmed usable.

## Consequences

- The current XFCE live image remains reproducible while desktop work proceeds.
- Candidate builds consume additional disk space and build time, but comparisons are not contaminated by accidentally installing multiple desktop stacks.
- A candidate profile is an experiment, not a production default.
- The profile preparation mechanism does not itself prove that a candidate's display manager, compositor, session startup, or hardware support works.

## References

- [Debian live-build manual](https://live-team.pages.debian.net/live-manual/html/live-manual/index.en.html)
- [Debian Trixie labwc package](https://packages.debian.org/trixie/labwc)
- [Debian Trixie kwin-wayland package](https://packages.debian.org/trixie/kwin-wayland)
- [Debian package search for lxqt-wayland-session](https://packages.debian.org/search?keywords=lxqt-wayland-session)
- [ADR 0001: Desktop platform prototype](0001-desktop-platform-prototype.md)
- [ADR 0004: Desktop benchmark methodology](0004-desktop-benchmark-methodology.md)
