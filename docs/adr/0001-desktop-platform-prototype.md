# ADR 0001: Desktop platform prototype

- **Status:** Proposed for measurement; no production desktop stack selected
- **Date:** 2026-12-01
- **Scope:** First graphical desktop beyond the temporary XFCE bootstrap

## Context

Nexus must combine a macOS-familiar interaction model with low idle resource use. A theme alone is insufficient: the top bar, application launcher/dock, window management, workspaces, settings, notifications, and file manager must behave as one desktop.

The top-level menu needs special care. Linux applications do not all export their menus through a common cross-toolkit interface. A global menu therefore cannot be promised for every application. Nexus should support exported application menus where available and provide a consistent in-app or app-actions fallback where they are not.

## Candidates

### A. labwc + modular Wayland clients + future Nexus shell (lean-first prototype)

- labwc is a wlroots-based stacking compositor. Its Debian package is small, and its own documentation describes a deliberately focused compositor that relies on clients for panels, wallpaper, screenshots and other desktop services.
- Debian 13/Trixie provides labwc and installs /usr/share/wayland-sessions/labwc.desktop; the session file is supplied by the package rather than maintained by Nexus.
- LightDM's session search path includes /usr/share/wayland-sessions, and Debian's Wayland guidance confirms that LightDM can start a Wayland desktop session even though LightDM itself is not a Wayland greeter. The greeter remains an X11 component in this prototype.
- The first candidate profile combines labwc with Waybar, Wofi, a wallpaper client, notifications, a terminal, portals and familiar desktop utilities. These are temporary upstream building blocks, not the finished Nexus shell. Nexus must replace/integrate them behind a coherent shell and settings/permission model before production.
- Debian Trixie does not provide lxqt-wayland-session; do not assume an LXQt Wayland session package from newer testing/Forky is available in the pinned suite.

### B. KWin Wayland (feature-completeness prototype)

- kwin-wayland is packaged in Debian 13/Trixie. A minimal KWin session with equivalent Nexus user applications must be validated separately.
- A minimal Plasma Wayland session is a valid feature-completeness benchmark, but it is not an apples-to-apples comparison with the modular labwc profile.
- Measure KWin against labwc rather than assuming it is too heavy or sufficiently light.

### C. Wayfire + Nexus shell (visual-effects prototype)

- Wayfire is wlroots-based and targets a customizable, extensible environment.
- Its plugin architecture makes it useful for evaluating gestures and restrained desktop effects.
- Effects must remain optional and disabled by default; this candidate is not the default until it demonstrates stability and a resource advantage over the other options.

### D. Full KDE Plasma Wayland (polish benchmark)

- Keep as a reference for integrated desktop behavior and user expectations.
- Do not assume it is the low-resource winner. Measure a minimal session and compare feature completeness, memory, CPU and login responsiveness.
- A full Plasma dependency set is not automatically adopted by this ADR.

## Proposed experiment

Build isolated prototype images or VM snapshots from the same Debian 13 base. The first labwc candidate manifest is now staged under profiles/labwc/; CI must resolve every direct package against Debian Trixie before the profile is considered package-feasible. Then build the candidate ISO separately and confirm that LightDM presents the labwc session and reaches a usable desktop in a VM.

Keep the XFCE live image bootable as the recovery/bootstrap session. Do not install multiple desktop stacks into the default ISO just to make comparisons. Do not add a package from Debian testing/Forky to the Trixie image; any suite change requires a separate ADR.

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

The labwc binary and its Wayland session desktop file are present in Debian Trixie. Debian's LightDM session configuration searches the Wayland session directory, and Debian's Wayland documentation says LightDM can start Wayland desktop sessions. The candidate manifest is additionally checked by CI using APT dependency resolution against Trixie's enabled archive components. These checks establish package/session discoverability only; they do not prove successful login, usable hardware acceleration, or a complete desktop. The VM smoke-test gate remains mandatory.

## Not decided yet

This ADR does not lock the project into Qt Quick, GTK, a particular panel/dock implementation, a display manager, or a permanent compositor. Those decisions follow a working prototype and measured results.
