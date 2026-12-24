# 04 — Graphics, Windowing, and Desktop

## 1. Goal

Build a low-overhead native Nexus desktop for the shell, settings, Agent Manager, Orchestrator, and Model Center. Do not make the entire desktop depend on the IDE's Chromium process.

## 2. Reuse before rewrite

First inspect Redox's existing display server/windowing stack (Orbital and related client libraries) and current graphics drivers. Record exact capabilities and limitations.

A custom compositor is justified only if:
- the existing stack cannot meet a documented requirement,
- a prototype demonstrates the gap,
- the replacement has a realistic driver plan,
- the team can maintain the implementation.

Do not write a GPU driver from scratch as an early milestone.

## 3. Rendering model

Preferred design:
- one compositor/display service,
- per-window client surfaces,
- explicit surface ownership,
- damage tracking,
- frame scheduling,
- vsync where supported,
- software fallback,
- GPU acceleration only when a supported driver/API exists.

The first version must remain usable without GPU acceleration in QEMU. Hardware acceleration is enabled only on tested hardware.

## 4. Desktop components

### Nexus Shell
- session entry point,
- app launcher,
- task/window switcher,
- system status,
- notifications,
- workspace navigation.

### Window manager
- create, focus, move, resize, minimize, maximize, close,
- keyboard shortcuts,
- focus policy,
- window lifecycle,
- crash isolation.

### Settings
- display and scaling,
- keyboard and pointer,
- network,
- sound when supported,
- user/session settings,
- packages and updates,
- permissions and agent policy.

### Native applications
- Agent Manager,
- Orchestrator,
- Model Center,
- Terminal,
- system monitor,
- file manager.

The IDE is a separate heavyweight application and must not be required for the shell to start.

## 5. UI toolkit evaluation

Evaluate existing Rust GUI/toolkit options for the actual target OS before selecting one. A toolkit is accepted only after a proof-of-concept demonstrates:
- text input and IME strategy,
- font shaping and fallback,
- accessibility hooks,
- clipboard,
- multi-window behavior,
- GPU/software rendering,
- event loop integration,
- package size and memory,
- maintenance activity and license compatibility.

Do not select a toolkit based solely on screenshots or performance claims from another OS.

## 6. Text and accessibility

A developer OS must handle:
- Unicode and UTF-8,
- bidirectional text,
- font fallback,
- code ligatures as an optional feature,
- high-DPI scaling,
- keyboard-only navigation,
- screen-reader integration plan,
- reduced motion and contrast settings.

Persian/Arabic shaping and bidirectional text must be included in the test corpus, not postponed as cosmetic work.

## 7. Graphics acceptance tests

- boot to a usable desktop in QEMU,
- open/move/resize/close multiple windows,
- recover the shell after an application crash,
- render long code lines and large text buffers,
- test high-DPI and scaling,
- test software rendering fallback,
- measure frame pacing and CPU use,
- test clipboard and keyboard input,
- test right-to-left and mixed-direction text,
- test at least one supported physical GPU before claiming hardware acceleration.
