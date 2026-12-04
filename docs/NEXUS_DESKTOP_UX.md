# Nexus Desktop UX Direction

**Status:** Product requirement accepted; implementation decisions remain open.

## Product target

Nexus OS should feel immediately familiar to people who use macOS: calm visual hierarchy, consistent spacing, restrained motion, predictable window behavior, a persistent top-level system menu, an application launcher/dock, coherent system settings, and polished keyboard-driven navigation.

The goal is to reproduce the *quality and interaction model* users value in macOS, not to copy Apple's proprietary assets, icons, branding, or pixel-exact screens. Nexus must have its own identity and remain independently maintainable.

## Experience requirements

- **Global menu / top bar:** a persistent, compact panel for the active app's menus and system status. Keep app menus consistent and keyboard accessible.
- **Dock:** a compact application dock with launch, running-app indicators, pinning, and an optional auto-hide mode. Avoid always-running heavyweight dock services where the shell can own this feature.
- **Windows:** consistent title bars, traffic-light-inspired but Nexus-branded window controls, snapping/tiling, predictable focus, workspace switching, and smooth but restrained transitions.
- **Launcher and search:** fast keyboard-first app search and command discovery, with local results available offline.
- **File management:** a polished native file manager with sidebar locations, tabs, search, previews where practical, and standard file operations.
- **System settings:** one coherent settings application for display, input, network, sound, power, appearance, users, and updates.
- **Visual system:** clear typography, consistent spacing, rounded geometry used sparingly, light/dark themes, accessible contrast, and a coherent icon family.
- **Input:** reliable keyboard shortcuts, trackpad gestures where hardware supports them, and sensible mouse behavior.
- **Accessibility:** keyboard navigation, screen-reader compatibility, scalable text, reduced-motion mode, and high-contrast options.

## Performance is a first-class requirement

The desktop should remain responsive on modest hardware. Prefer native, shared platform components over multiple resident helper processes or bundled web runtimes.

- No Electron-based core shell or settings suite.
- Avoid background daemons when an existing system service or shell component can provide the feature.
- Keep idle CPU use near zero and minimize resident memory.
- Use hardware acceleration when available, but provide a usable low-end fallback.
- Disable blur, heavy shadows, animated wallpapers, and expensive transparency by default; make visual effects optional.
- Honor reduced-motion settings and keep animations short and interruptible.
- Lazy-load previews, indexing, and optional services; never block login on them.
- Keep AI entirely optional and outside the boot-critical and desktop-critical paths.

## Architecture decision policy

Do not select a compositor, toolkit, shell framework, display manager, or file manager by aesthetic preference alone. Evaluate candidates with a small proof of concept on the target Debian/Linux base. Record measured idle RAM, idle CPU, cold login time, input latency, multi-monitor behavior, accessibility, Wayland support, maintainability, and licensing before choosing.

The current XFCE package set is only a temporary bootable-image baseline. It is not the final Nexus desktop decision. Keep it until a replacement shell has passed functional and resource tests; do not remove the working fallback prematurely.

## Acceptance checks for the future desktop milestone

1. A user can log in and reach the desktop without network access or AI services.
2. Dock, global menu/top bar, launcher, window management, file manager, and settings share one visual and interaction system.
3. Core navigation works with keyboard alone.
4. Light/dark and reduced-motion modes work consistently.
5. The desktop remains usable with compositing effects disabled.
6. Measure and publish idle RAM/CPU and login time on a documented reference VM and at least one modest physical device before calling the desktop lightweight.
7. No proprietary Apple assets, logos, fonts, or copied UI artwork are bundled.

## Implementation sequence

1. Establish a visual token system and interaction specification.
2. Build a minimal shell proof of concept around the chosen Linux display stack.
3. Implement the top bar, dock, launcher, and workspace/window integration.
4. Integrate the file manager and settings experience.
5. Add polish only after performance and accessibility budgets are met.
6. Keep the existing live-image path bootable throughout the transition.

## Current Labwc keyboard map

The prototype profile currently exposes these shortcuts. They are configuration-level bindings; availability can still depend on the focused surface, connected outputs, and the running session.

| Shortcut | Action |
| --- | --- |
| `Super + 1` … `Super + 4` | Switch to Workspace 1 … 4 |
| `Super + Shift + 1` … `Super + Shift + 4` | Move the active window to the matching workspace without switching |
| `Ctrl + Super + Left/Right` | Switch to the adjacent workspace, wrapping at the ends |
| `Super + Alt + Left/Right/Up/Down` | Move the active window to the output in that direction |
| `Super + Enter` | Open the terminal (`foot`) |
| `Super + D` | Open the application launcher |
| `Super + E` | Open the file manager (`thunar`) |
| `Super + Q` | Close the focused window |
| `Super + F` | Toggle fullscreen |
| `Super + M` | Toggle maximize |
| `Print` | Save a full-screen screenshot |
| `Super + Shift + S` | Select an area for a screenshot |
| `Super + Escape` | Exit the Labwc session |

These are prototype defaults, not a promise that every action works on every hardware layout. In particular, directional output movement requires a corresponding output in that direction. Keep this table synchronized with `profiles/labwc/includes.chroot/etc/skel/.config/labwc/rc.xml`; regression tests reject duplicate keyboard bindings.
## Current multi-output panel policy

The transitional Waybar profile intentionally uses one Waybar session process and lets Waybar manage bars for active outputs. Workspace controls are configured with `all-outputs: true` so workspace navigation is available on each output; the taskbar uses `all-outputs: false` to avoid mirroring every window onto every display. This is a configuration policy, not proof of correct hotplug, output ordering, or per-monitor scaling. Those behaviors remain manual acceptance checks in `docs/VM_SMOKE_TEST.md`. Per-output panel placement, independent scale-aware sizing, and display-layout editing are not yet implemented as Nexus settings.