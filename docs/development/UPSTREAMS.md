# Upstream Dependency and Fork Policy

## 1. Required upstreams

| Project | Purpose | URL | Status |
|---|---|---|---|
| Linux kernel | OS kernel and drivers | https://kernel.org/ | Selected; exact LTS patch to pin in M1 |
| Debian | Minimal userspace, packages and base tooling | https://www.debian.org/ | Selected; stable release/snapshot to pin |
| systemd | Init, service supervision, boot integration and udev | https://systemd.io/ | Selected; version follows pinned Debian |
| Smithay | Wayland compositor framework | https://github.com/Smithay/smithay | Selected foundation; integrate/test on target |
| Wayland | Display protocol | https://wayland.freedesktop.org/ | Selected |
| Mesa | Open graphics stack | https://mesa3d.org/ | Selected; driver support hardware-dependent |
| libinput | Input device handling | https://www.freedesktop.org/wiki/Software/libinput/ | Selected |
| PipeWire | Audio/media services | https://pipewire.org/ | Optional profile |
| VS Code / Code - OSS | IDE source | https://github.com/microsoft/vscode | Required; exact commit to pin |
| Electron | IDE desktop runtime | https://www.electronjs.org/ | Required initially; version follows VS Code |
| Node.js | IDE extension host/runtime | https://nodejs.org/ | Required; version follows VS Code |

## 2. Pinning policy

- Pin exact source commits, package versions or immutable Debian snapshots before producing release artifacts.
- Do not float kernel, Rust, Electron, Chromium, Node.js or system library versions in release builds.
- Record licenses, security advisories, build flags, source hashes and update policy.
- Prefer distribution-maintained packages where they meet the pinned compatibility requirements.
- Keep Nexus patches minimal and isolated; upstream generic fixes where practical.
- Do not add a dependency without checking target support, maintenance, license, security and measured footprint.

## 3. Historical note

Redox was evaluated as an initial candidate and superseded by ADR-0004. It is not a v1 dependency.