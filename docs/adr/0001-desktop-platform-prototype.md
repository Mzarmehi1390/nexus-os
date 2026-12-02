# ADR 0001: Desktop platform prototype

- **Status:** Proposed for measurement; no production desktop stack selected
- **Date:** 2026-12-01
- **Scope:** First graphical desktop beyond the temporary XFCE bootstrap

## Context

Nexus must combine a macOS-familiar interaction model with low idle resource use. A theme alone is insufficient: the top bar, application launcher/dock, window management, workspaces, settings, notifications, and file manager must behave as one desktop.

The top-level menu needs special care. Linux applications do not all export their menus through a common cross-toolkit interface. A global menu therefore cannot be promised for every application. Nexus should support exported application menus where available and provide a consistent in-app or app-actions fallback where they are not.

## Candidates

### A. LXQt + labwc + Nexus shell (lean-first prototype)

- LXQt is a Qt-based desktop designed for speed and lower-powered machines. Debian stable packages it as a complete desktop metapackage.
- labwc is a small wlroots-based stacking compositor. Its own project describes it as lightweight and intentionally focused; panels, launcher, wallpaper and other desktop services are supplied by clients.
- Upstream LXQt documents Wayland sessions for labwc and KWin, but package availability must be checked against the pinned Debian suite. The `lxqt-wayland-session` package is not available in Debian 13/Trixie (it appears in the newer testing/Forky package set), so the Trixie prototype must not assume that packaged session integration exists. A labwc session entry and startup integration may need to be maintained by Nexus for the experiment. See the [Debian Trixie package index](https://packages.debian.org/trixie/x11/labwc) and [Debian package search for lxqt-wayland-session](https://packages.debian.org/search?keywords=lxqt-wayland-session).
- This is the first candidate to measure for a low idle footprint. The custom Nexus shell would own the top bar, dock, launcher and coherent visual language.

### B. LXQt + KWin Wayland (feature-completeness prototype)

- `kwin-wayland` is packaged in Debian 13/Trixie. However, the absence of the packaged `lxqt-wayland-session` means a comparable LXQt-on-KWin session must be validated rather than assumed. A minimal Plasma Wayland session is a valid separate feature-completeness benchmark, but it is not an apples-to-apples LXQt comparison. See the [Debian Trixie kwin-wayland package](https://packages.debian.org/trixie/kwin-wayland).
- KWin offers a more integrated compositor feature set and is a stronger candidate where monitor management, effects, and workspace behavior outweigh the smallest possible compositor footprint.
- Measure it against labwc rather than assuming it is too heavy or sufficiently light.

### C. Wayfire + Nexus shell (visual-effects prototype)

- Wayfire is wlroots-based and explicitly targets a customizable, extensible and lightweight environment.
- Its plugin architecture makes it useful for evaluating gestures and restrained desktop effects.
- Effects must remain optional and disabled by default; this candidate is not the default until it demonstrates stability and a resource advantage over the other options.

### D. Full KDE Plasma Wayland (polish benchmark)

- Keep as a reference for integrated desktop behavior and user expectations.
- Do not assume it is the low-resource winner. Measure a minimal session and compare feature completeness, memory, CPU and login responsiveness.
- A full Plasma dependency set is not automatically adopted by this ADR.

## Proposed experiment

Build isolated prototype images or VM snapshots from the same Debian 13 base. First establish a bootable, minimal labwc session with explicit session startup integration. Then evaluate KWin in two clearly labelled modes if feasible: a minimal KWin session with equivalent LXQt user applications, and a minimal Plasma Wayland reference. Do not describe the latter as an equivalent LXQt session. Do not add a package from Debian testing/Forky to the Trixie image just to make the experiment work; any suite change requires a separate ADR. Use Wayfire only if the first candidates fail the visual interaction requirements.

Keep the XFCE live image bootable as the recovery/bootstrap session. Do not install multiple desktop stacks into the default ISO just to make comparisons.

## Measurement protocol

Use the same VM hardware profile, display resolution, graphics acceleration mode, user account, installed application set, and idle workload for each run. After login, wait for startup activity to settle, then capture at least three samples per candidate.

Record:

- Available and total system RAM after login
- Resident memory of the compositor, panel/shell, launcher, file manager and settings process
- Aggregate idle CPU over a fixed sampling interval
- Time from display-manager authentication to an interactive desktop
- Input responsiveness and animation smoothness
- Suspend/resume, lock/unlock, multi-monitor and fractional-scaling behavior
- Keyboard-only navigation and accessibility
- Application-menu behavior for Qt, GTK, and applications with no exported menu

Publish raw measurements and test conditions. Do not label the desktop "lightweight" based only on package size or compositor RSS.

## Decision gates

- Keep labwc if it meets the UX and accessibility requirements while materially reducing idle memory/CPU.
- Prefer KWin if labwc blocks essential display, power, workspace or interaction features and KWin remains within the agreed resource budget.
- Use Wayfire only where its effects/gesture support demonstrably improves the experience without violating the performance budget.
- Build the Nexus shell as a small, modular process. Avoid Electron and avoid duplicating services already provided by the compositor or systemd.
- Keep global application menus best-effort. The Nexus top bar must remain useful for applications that do not export menus.

## Debian 13/Trixie feasibility gate

Before producing candidate ISOs, validate every direct package name against the Trixie repository metadata and confirm that the selected display manager actually exposes the intended session. A package existing in a newer Debian suite is not evidence that it exists in Trixie. The first implementation task is therefore a small package/session feasibility check, not a bulk desktop installation. Keep the current XFCE image unchanged until each candidate can boot and reach a usable session.

## Not decided yet

This ADR does not lock the project into Qt Quick, GTK, a particular panel/dock implementation, a display manager, or a permanent compositor. Those decisions follow a working prototype and measured results.
