# 04 — Graphics, Windowing, and Desktop

## Goal
Provide a low-overhead native Nexus desktop for Shell, Settings, Agent Manager, Orchestrator and Model Center. The desktop must not depend on the VS Code Chromium process.

## Locked graphics foundation
- Linux DRM/KMS for kernel graphics interfaces.
- Mesa for OpenGL/Vulkan userspace drivers where hardware supports them.
- Wayland as the display protocol.
- Sway (wlroots) from pinned Debian Stable as the v1 compositor. Nexus builds its desktop on top of it rather than writing a compositor (ADR-0005).
- libinput for input.
- systemd-udev for device discovery.
- D-Bus for desktop service communication; xdg-desktop-portal for sandboxed desktop integration.
- XWayland (Debian `xwayland` package) as an optional compatibility layer for unported clients.
- Software rendering fallback for virtual machines or unsupported GPUs.

Use these existing projects. Do not write a GPU driver, display server protocol or compositor in v1.

## Compositor integration boundary
Nexus does not fork or replace Sway in v1. All compositor interaction goes through one Nexus-internal **compositor adapter**:

- **Wayland clients:** Nexus Shell panels, launcher and overlays use `wlr-layer-shell`; normal applications use `xdg-shell`. Shell windows never depend on Sway-specific private surfaces.
- **Control plane:** the adapter speaks the documented Sway IPC socket for window/workspace queries and actions, subscriptions and session control. Shell code does not call Sway IPC directly outside the adapter.
- **Standard desktop services:** desktop portals, clipboard, notifications (where a standard route exists), session locking and idle handling use D-Bus/`xdg-desktop-portal` with the Sway-compatible portal backend (`xdg-desktop-portal-wlr` where supported, plus `xdg-desktop-portal-gtk` fallback).
- **Replaceability:** the adapter API (window list/actions, workspace list/actions, output list, session lock/idle, screenshot request) must not leak Sway IPC details to callers, so the compositor can change through an ADR.

## Rendering requirements
Use one compositor/display service, per-window client surfaces, damage tracking and frame scheduling provided by Sway/wlroots. Enable hardware acceleration only on tested hardware; retain a usable software fallback via Sway's Pixman renderer (`WLR_RENDERER=pixman`). Validate both paths in M2; do not claim a hardware-accelerated path before a named physical GPU passes tests.

## Window management
Sway 1.10 provides focus, move, resize, fullscreen, close, keyboard shortcuts, workspaces, tabbed/stacked layouts and floating windows. Nexus maps the documented window actions through the compositor adapter:

- focus, move, resize, close, fullscreen: native Sway operations;
- maximize: fullscreen or tabbed/stacked layout as defined by the adapter;
- minimize: move to the Sway scratchpad (hidden, restorable), validated in M2.

Tiling is the default layout; a traditional stacking-mode desktop is not a v1 requirement. If M2 shows the minimize/maximize mapping is not acceptable for the product, the documented fallback is labwc (stacking, wlroots) through a new ADR; Nexus still does not build a compositor.

## Desktop components
**Nexus Shell:** session entry, app launcher, task/window switcher, status, notifications and workspace navigation. It is a separate Wayland client and must not require VS Code/Electron.

**Settings:** display/scaling, keyboard/pointer, network, audio when supported, session, packages/updates, permissions and agent policy.

**Native applications:** Agent Manager, Orchestrator, Model Center, Terminal, system monitor and file manager.

The IDE is a separate heavyweight application and must not be required for the shell to start.

## Text and accessibility
Support Unicode/UTF-8, bidirectional text, font fallback, high-DPI scaling, keyboard-only navigation, reduced motion and contrast settings. Persian/Arabic shaping and mixed-direction code/text are required test cases. Screen-reader/AT-SPI behavior depends on the Sway session, portal and toolkit stack; M2 must validate it and record the supported subset. Do not claim accessibility support until it is tested.

## Acceptance
Boot a usable Sway session in QEMU/OVMF with software rendering; start the Nexus Shell panel; open, focus, move, resize and close multiple windows through the compositor adapter; validate the maximize and scratchpad/minimize mappings; switch workspaces and use keyboard shortcuts; recover after an app crash; test scaling, software rendering, clipboard, keyboard, RTL text and frame pacing; measure compositor + shell idle memory. Do not claim hardware acceleration before a named physical GPU passes tests.
