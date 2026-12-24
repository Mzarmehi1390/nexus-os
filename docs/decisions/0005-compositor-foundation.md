# ADR-0005: Sway (wlroots) as the v1 Compositor Foundation

- **Status:** Accepted
- **Date:** 2026-12-24
- **Supersedes:** the "Smithay compositor foundation" direction in the previous version of `CONTEXT.md` and `docs/04-graphics-and-desktop.md`
- **Does not change:** Wayland as the display protocol, DRM/KMS + Mesa as the graphics stack, libinput for input, D-Bus/xdg-desktop-portal for desktop IPC and XWayland as optional compatibility layer (all from ADR-0004)

## Context

The earlier architecture named Smithay (a Rust library for building Wayland compositors) as the compositor foundation. That is not a complete compositor. Choosing it would make M2 include building a compositor: xdg-shell, layer-shell, DRM/KMS backend, render scheduling, XWayland integration, screen capture, input methods, idle/session-lock, output management and crash recovery. That work duplicates mature upstream projects and competes with Nexus product work (Nexus Shell, IDE integration and agent platform).

This review asked whether v1 should use a mature existing compositor and build the Nexus Shell as a client on top of it. Niri was one candidate; it was not assumed to be the best one.

Product requirements from `docs/04-graphics-and-desktop.md`:
- Lightweight Wayland session with software-rendering fallback; hardware acceleration only on tested GPUs.
- A separate Nexus Shell (launcher, status, notifications, workspace/window navigation, settings) that does not depend on VS Code or Chromium.
- Window actions: focus, move, resize, minimize, maximize/fullscreen, close, keyboard shortcuts.
- Real Electron/Chromium (VS Code) clients on Wayland, XWayland for unported legacy apps.
- Clipboard, portals, high-DPI, RTL/Unicode text, accessibility planning and crash isolation.
- Debian Stable packages wherever possible (ADR-0004), with low maintenance cost for a small team.

## Options considered

| Option | What it is | Findings for v1 | Result |
|---|---|---|---|
| Custom Smithay compositor | Build a new compositor on the Smithay framework | Smithay is a toolkit, not a desktop. Nexus would own the full Wayland protocol surface, rendering backend, XWayland and a11y integration. Highest schedule and maintenance risk; no measured benefit over existing compositors. | Rejected for v1 |
| Niri | Existing Rust compositor built on Smithay; scrollable tiling; IPC | Attractive Rust/Smithay stack, but not packaged in Debian 13 (trixie) at review time, so it would be built/vendored from source with a fast-moving dependency tree. Its scrollable-tiling model has no traditional minimize and a different workspace model than the documented window requirements. | Not selected for v1 |
| Sway 1.10 | Mature wlroots-based tiling compositor; MIT; i3-compatible JSON IPC | Packaged in Debian 13 (`sway 1.10.1-2`). Layer-shell support for panels, xdg-shell for apps, XWayland support, portals via `xdg-desktop-portal-wlr`/`xdg-desktop-portal-gtk`, active upstream, small footprint. IPC gives the Shell explicit control and observation of windows/workspaces. Tiling model needs explicit mapping for "minimize" (scratchpad/hide) and "maximize" (fullscreen/tabbed/stacked). | **Selected** |
| labwc 0.8 | Lightweight wlroots stacking compositor, Openbox-like | Packaged in Debian 13 (`labwc 0.8.3-1`); closest match to traditional stacking window controls. Smaller upstream and IPC surface than Sway. Kept as the documented fallback if M2 proves the Sway window-model mapping unacceptable. | Not selected for v1; fallback |
| Wayfire 0.9 | wlroots compositor with plugin architecture | Packaged in Debian 13 (`wayfire 0.9.0-5`). Plugin model adds configuration/API surface; less commonly used as a base for custom developer shells. | Not selected |
| Hyprland | wlroots-era dynamic tiling compositor, C++ | Not packaged in Debian 13 at review time; fast-moving dependencies and rendering stack; higher integration risk for a stable base. | Not selected |
| COSMIC compositor | Rust compositor of the COSMIC desktop | Not packaged in Debian 13 at review time; tied to its own desktop stack. | Not selected |
| GNOME Shell / KDE Plasma | Full mature desktop stacks | Complete portals, IME and accessibility, but large dependency sets and their own shell/session model. They do not provide the lightweight custom Nexus Shell surface and conflict with the base footprint goals. | Not selected for v1 |
| Weston | Reference compositor | Mature reference implementation, but minimal desktop/window-management and panel integration; not a shell foundation. | Not selected |

Package availability was checked against the Debian 13 (trixie) `main` package index on 2026-12-24. Versions are examples from that index, not a pin; M1 pins exact versions in the build manifest.

## Decision

1. **Use Sway (wlroots) from the pinned Debian Stable repository as the v1 Wayland compositor.** Nexus does not implement its own compositor in v1. Do not add Smithay as a Nexus dependency.
2. **Nexus Shell is a separate Wayland client**, not a compositor plugin:
   - Panels/bars/launcher overlays use `wlr-layer-shell`.
   - Normal windows use `xdg-shell`.
   - Window/workspace control and events go through the documented Sway IPC socket through a single Nexus **compositor adapter** module. Shell code does not call Sway IPC directly outside that adapter.
   - Settings, notifications, portals and clipboard use D-Bus/`xdg-desktop-portal` where standard interfaces exist.
3. **Window-management mapping for M2 validation:**
   - focus, move, resize, close, fullscreen and keyboard shortcuts are native Sway operations.
   - maximize is expressed as fullscreen or tabbed/stacked layout through the adapter.
   - minimize is expressed as moving a window to the Sway scratchpad (hidden, restorable). If M2 acceptance shows this mapping does not satisfy the product requirement, switch to the labwc fallback through a new ADR; do not build a compositor.
4. **Rendering policy:** default to Mesa/DRM/KMS on tested hardware. Provide the documented software path via Sway's Pixman renderer (`WLR_RENDERER=pixman`) for VMs and unsupported GPUs. Hardware acceleration is not claimed until a named device passes tests.
5. **XWayland** comes from the Debian `xwayland` package when needed. It stays optional and is not required for native Wayland clients.
6. **Accessibility, IME and portals** must be validated against the actual Sway + portal configuration in M2. This ADR does not claim those capabilities yet.
7. **Compositor adapter boundary:** define a small Nexus-internal contract (window list/actions, workspace list/actions, output list, session lock/idle, screenshot request) so the compositor can be replaced without changing Shell code.

## Consequences

**Benefits**
- M2 can focus on Nexus Shell, session, settings and integration instead of implementing a compositor.
- Sway, wlroots, XWayland and portals are already maintained, tested and packaged in Debian Stable.
- Explicit IPC-based window control fits an automated shell and allows scripted system tests.
- Rust remains the language for Nexus-native services and the Shell; Sway stays an upstream binary.

**Trade-offs and risks**
- Sway's tiling model is not a traditional stacking desktop; minimize/focus semantics are a mapping, not identical to X11/GNOME/KDE. M2 must test and accept this mapping.
- Nexus depends on Sway's IPC stability across upstream versions; the adapter isolates this dependency.
- Sway's screen-capture, accessibility and IME behavior depends on portal/session components; M2 must validate them and record limitations.
- Sway is MIT-licensed C with wlroots; Nexus patches (if any) must stay small and isolated per `docs/development/UPSTREAMS.md`.

**Documentation changes**
All active guidance that named Smithay as the v1 compositor (project contract, charter, architecture, platform, graphics, roadmap, development context, README, upstream list, compatibility matrix and decision index) is updated in this change to prevent contradictory instructions.

## Evidence required

The bounded M2 implementation specification (dependencies, adapter API, Shell surfaces, work packages, tests and budgets) is `docs/15-m2-implementation-spec.md`.

M2 must record:
- QEMU/OVMF session boot with software rendering (`WLR_RENDERER=pixman`) and Sway version from the pinned build.
- Nexus Shell layer-shell panel and at least two app windows: focus, move, resize, close, fullscreen/maximize mapping, scratchpad/minimize mapping, workspace switching and keyboard shortcuts, driven through the compositor adapter.
- Electron/Chromium client launch on Wayland and XWayland fallback smoke test.
- Clipboard, xdg-desktop-portal screen capture (or explicit unsupported status), RTL/Persian shaping, high-DPI and AT-SPI accessibility checks with results.
- Compositor + Shell idle memory and crash-recovery test.

## Revisit conditions

Reopen this decision only for a reproducible blocker in a M2 acceptance criterion, a security defect, a licensing issue or a material regression. A blocked shell feature may switch to the documented labwc fallback by a new ADR; speculative preference for a different compositor is not a reason to reopen.
