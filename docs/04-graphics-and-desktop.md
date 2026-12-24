# 04 — Graphics, Windowing, and Desktop

## Goal
Provide a low-overhead native Nexus desktop for Shell, Settings, Agent Manager, Orchestrator and Model Center. The desktop must not depend on the VS Code Chromium process.

## Locked graphics foundation
- Linux DRM/KMS for kernel graphics interfaces.
- Mesa for OpenGL/Vulkan userspace drivers where hardware supports them.
- Wayland as the display protocol.
- Smithay (Rust) as the compositor framework/foundation.
- libinput for input.
- systemd-udev for device discovery.
- D-Bus for desktop service communication.
- Software rendering fallback for virtual machines or unsupported GPUs.

Use these existing projects. Do not write a GPU driver, display server protocol or compositor stack from zero. Smithay is a framework; Nexus still needs a bounded compositor integration and shell, validated on the selected Linux target.

## Rendering requirements
Use a single compositor/display service, per-window client surfaces, explicit surface ownership, damage tracking, frame scheduling and vsync when supported. Enable hardware acceleration only on tested hardware; retain a usable software fallback.

## Desktop components
**Nexus Shell:** session entry, app launcher, task/window switcher, status, notifications and workspace navigation.

**Window management:** focus, move, resize, minimize, maximize, close, keyboard shortcuts and crash isolation.

**Settings:** display/scaling, keyboard/pointer, network, audio when supported, session, packages/updates, permissions and agent policy.

**Native applications:** Agent Manager, Orchestrator, Model Center, Terminal, system monitor and file manager.

The IDE is a separate heavyweight application and must not be required for the shell to start.

## Text and accessibility
Support Unicode/UTF-8, bidirectional text, font fallback, high-DPI scaling, keyboard-only navigation, screen-reader integration planning, reduced motion and contrast settings. Persian/Arabic shaping and mixed-direction code/text are required test cases.

## Acceptance
Boot a usable desktop in QEMU; open/move/resize/close multiple windows; recover after app crash; render long code lines and large text buffers; test scaling, software rendering, clipboard, keyboard, RTL text and frame pacing. Do not claim hardware acceleration before a named physical GPU passes tests.