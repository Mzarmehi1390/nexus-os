# 15 — M2 Implementation Specification: Sway Desktop and Nexus Shell

**Status:** Proposed specification only. M2 is **not implemented** by this document.  
**Base:** M1 hardening gate commit `831fd9a` (see `docs/14-m1-hardening-and-release-gate.md`).  
**Depends on:** ADR-0005 (Sway compositor), `docs/04-graphics-and-desktop.md`, `docs/08-roadmap-and-milestones.md`, M1 release gate.  
**Date:** 2026-12-24.

## 1. Goal and exit gate

Deliver a usable Wayland desktop session in a bootable Nexus image:

- Sway 1.10 (wlroots) from the pinned Debian 13.8 snapshot as the compositor.
- Nexus Shell as a separate Rust Wayland client (GTK4 + `gtk4-layer-shell`), not a Sway plugin.
- One compositor adapter process that owns all Sway IPC interaction and exposes a stable D-Bus API.
- Panel, launcher, window list, workspace switching, window actions and a Settings window.
- Keyboard, pointer and display handling through libinput, Sway, the adapter and Settings.
- XWayland and portals tested as configured, not assumed.
- Measured desktop footprint against explicit budgets.

**M2 exit gate:** QEMU/OVMF boot with DRM/KMS + `WLR_RENDERER=pixman`; panel visible; two windows controlled through the adapter; workspace switching, shortcut keys, minimize/maximize mappings, clipboard, XWayland, RTL text and Settings work; a killed Shell restarts while windows survive; all M2 test cases below pass; the release image keeps M1 hardening (root locked, no test credential, no auto-login); evidence is in `docs/evidence/m2/` and CI is green or has a verified external blocker.

**Non-goals for M2:** no custom compositor, no compositor fork, no real VS Code/Electron acceptance (M3), no Agent Manager/Orchestrator/Model Center (M4), no hardware GPU claim, no audio stack requirement, no notifications daemon requirement, no installer/updater/signing (M5). If Sway's minimize/maximize mapping fails acceptance, switch to the labwc fallback through a new ADR; do not write a compositor.

## 2. Inputs and invariants

- Start from the M1 release configuration, package lock and gate. Keep `NEXUS_IMAGE_PROFILE=release` as the default and keep the test profile separate.
- Build inputs are pinned: Debian 13.8 `trixie` snapshot `https://snapshot.debian.org/archive/debian/20261224T083628Z`, plus a new `config/desktop/packages.lock` generated from the same snapshot. New package versions must not float.
- Release desktop image: root locked (`*`), serial and local gettys masked, no test session, no auto-login, no test credentials, probe absent, APT update timers masked.
- Desktop test image: explicit `NEXUS_IMAGE_PROFILE=test` with a random ephemeral credential and a dedicated unprivileged test user `nexus` (UID 1000, no sudo). The test session may auto-start **only** in this profile. The test credential must never enter a release image.
- Software rendering default in QEMU: `WLR_RENDERER=pixman`. Hardware acceleration is not claimed.
- Build/test must work without network at image runtime. Package installs use the pinned snapshot only at build time.

## 3. Dependencies

Versions below were checked in the pinned Debian 13 `trixie` package index on 2026-12-24. M2 must record exact versions for all dependencies in `config/desktop/packages.lock` and the package manifest.

### 3.1 Guest runtime packages

| Package | Candidate version | Role |
|---|---|---|
| `sway` | 1.10.1-2 | Wayland compositor (wlroots) |
| `swaybg` | 1.2.1-1 | Solid-color background |
| `swayidle` | 1.8.0-1 | Idle handling (optional, disabled by default in test) |
| `swaylock` | 1.8.2-1 | Session lock command |
| `xwayland` | 2:24.1.6-1 | Optional X11 compatibility |
| `xdg-desktop-portal` | 1.20.3+ds-1 | Portal host |
| `xdg-desktop-portal-wlr` | 0.7.1-2 | Sway/wlroots portal backend |
| `xdg-desktop-portal-gtk` | 1.15.3-1 | GTK portal fallback |
| `dbus` | 1.16.2-2 | Session/system D-Bus |
| `dbus-user-session` | 1.16.2-2 | User D-Bus session integration |
| `libgtk-4-1` | 4.18.6+ds-2 | Shell/app toolkit runtime |
| `libgtk4-layer-shell0` | 1.0.4-2 | Layer-shell integration runtime |
| `fonts-dejavu-core` | 2.37-8 | Latin fallback font |
| `fonts-noto-core` | 20201225-2 | Unicode/Persian/Arabic fallback |
| `fonts-noto-color-emoji` | 2.051-0+deb13u1 | Emoji fallback |
| `libgl1-mesa-dri` | 25.0.7-2+deb13u1 | Mesa userspace drivers (DRM path) |
| `mesa-vulkan-drivers` | 25.0.7-2+deb13u1 | Vulkan software driver (only if used; drop if unused) |
| `libinput-tools` | 1.28.1-1+deb13u1 | Device inspection for tests |
| `wayland-utils` | 1.2.0-2 | `wayland-info` output checks |
| `wl-clipboard` | 2.2.1-2 | Clipboard test tools |
| `wtype` | 0.4-3 | Virtual keyboard input for tests |

### 3.2 Test-only tools (not in release image)

| Package | Candidate version | Role |
|---|---|---|
| `foot` | 1.21.0-2 | Wayland terminal used as a test window |
| `grim` | 1.4.0+ds-2+b1 | Screenshot capture test |
| `slurp` | 1.5.0-1 | Region select portal test |
| `x11-apps` | 7.7+11+b1 | XWayland client (`xeyes`/`xclock`) smoke test |
| `mesa-utils` | 9.0.0-2+b2 | `eglinfo`/GL info in report |
| `zenity` | 4.1.90-1 | Optional GTK test dialog; use only if needed |

### 3.3 Build-only packages (builder stage, not in final image)

Build Nexus Shell and the adapter as Debian packages (`.deb`) in a pinned Debian trixie builder stage, then install those `.deb` files into the image by SHA-256. The final image must not contain `rustc`, `cargo` or `-dev` packages.

| Package | Candidate version | Role |
|---|---|---|
| `rustc` | 1.85.1+dfsg1-1+deb13u1 | Rust compiler |
| `cargo` | 1.85.1+dfsg1-1+deb13u1 | Cargo build tool |
| `libgtk-4-dev` | 4.18.6+ds-2 | GTK4 headers |
| `libgtk4-layer-shell-dev` | 1.0.4-2 | gtk4-layer-shell headers |
| `gir1.2-gtk4layershell-1.0` | 1.0.4-2 | GI metadata (only if GIR is used) |
| `librust-gtk4-dev` | 0.9.6-2 | Rust GTK4 bindings |
| `librust-gtk4-layer-shell-dev` | 0.4.0-2 | Rust layer-shell bindings |
| `librust-glib-dev` | 0.20.9-1 | GLib bindings |
| `librust-gio-dev` | 0.20.9-1 | GIO bindings |
| `librust-zbus-dev` | 5.3.0-2 | D-Bus client/service |
| `librust-serde-dev` | 1.0.217-1 | Serialization |
| `librust-serde-json-dev` | 1.0.139-1 | JSON for Sway IPC messages |
| `librust-toml-dev` | 0.8.19-1 | Settings file |
| `librust-log-dev` | 0.4.26-1 | Logging |
| `librust-anyhow-dev` | 1.0.95-1 | Error handling |

Use Debian's crate sources under `/usr/share/cargo/registry` (`[source.debian]` directory source in `.cargo/config.toml`). Commit `Cargo.lock`. If a crate is not packaged, vendor the minimal crate under `upstream/vendor/` with license and checksum; do not fetch from the network during the image build. If the packaged crate set cannot build the chosen UI, narrow the UI scope rather than adding floating dependencies.

## 4. Architecture and file layout

```
config/desktop/
  packages.list                 # runtime + test package list (no build-only packages)
  packages.lock                 # exact versions from pinned snapshot
  sway/config                   # Sway session config
  nexus-session.env             # XDG_CURRENT_DESKTOP=sway, XDG_SESSION_DESKTOP=nexus, etc.
  systemd/                      # test-only session unit, release session helper (no auto-login)
desktop/
  compositor-adapter/           # Rust binary + library crate
  nexus-shell/                  # Rust GTK4 + gtk4-layer-shell client
  nexus-shell-supervisor/       # restart-on-failure wrapper with backoff (or shell script)
  nexus-settings/               # Settings window (GTK4, may share a crate with Shell)
packages/nexus/                 # built .deb artifacts + SHA256SUMS (gitignored binary outputs)
tests/desktop/                  # QEMU serial + adapter + input + screenshot tests
tests/performance/              # M2 resource measurement
scripts/build-m2-image.sh       # or extend build-image.sh with desktop profile
scripts/m2-gate.sh              # release checks + M2 tests + evidence upload
docs/evidence/m2/               # committed logs, screenshots, measurement JSON/table
```

### 4.1 Compositor adapter (single Sway IPC boundary)

- One process, started by the Sway session as the unprivileged user, connects to `$SWAYSOCK`.
- It is the only Nexus component that reads/writes Sway IPC JSON. Shell, Settings and tests call the adapter.
- Exposes D-Bus service `org.nexus.Compositor1` at `/org/nexus/Compositor1` on the session bus.
- Methods (minimum):
  - `ListWindows() -> a(ua{sv})` with `id`, `title`, `app_id`, `workspace`, `rect`, `focused`, `fullscreen`, `scratchpad`, `floating`, `pid`.
  - `ListWorkspaces() -> a(ua{sv})` with name, focused, visible, window count.
  - `ListOutputs() -> a(ua{sv})` with name, rect, scale, mode, focused.
  - `FocusWindow(u)`, `MoveWindow(u, i, i)`, `ResizeWindow(u, i, i)`, `CloseWindow(u)`.
  - `SetMaximized(u, b)`: `true` = Sway fullscreen; `false` = restore to tiled/floating.
  - `Minimize(u)`: move to Sway scratchpad, hidden from current workspace.
  - `RestoreWindow(u)`: show/restore from scratchpad and focus.
  - `MoveWindowToWorkspace(u, s)` and `SwitchWorkspace(s)`.
  - `SetOutputMode(s, s)` (resolution/mode name), `SetOutputScale(s, d)`, `SetKeyboardLayout(s, s)` (xkb layout string), `SetBackground(s, s)` (solid color).
  - `Lock()` runs `swaylock`; `Screenshot(s) -> s` writes a PNG path or returns bytes via a documented file path.
- Signals: `WindowAdded(u)`, `WindowRemoved(u)`, `WindowChanged(u)`, `WorkspaceChanged(s)`, `OutputChanged(s)`, `SessionReady()`.
- All methods return explicit D-Bus errors. Tests call the same D-Bus interface; they do not use `swaymsg` for window actions, except Sway introspection in adapter unit tests.
- Unit tests mock the Sway IPC socket with recorded JSON replies for `get_tree`, `get_workspaces`, `get_outputs` and subscription events.

### 4.2 Nexus Shell

- Rust binary using GTK4 and `gtk4-layer-shell`; runs as the unprivileged user; never blocks Sway startup if it crashes.
- **Panel:** one layer-shell surface anchored to the top edge (left and right), height 32 logical pixels, exclusive zone 32. Contains:
  - launcher button/status (hot corner or Super+d),
  - workspace indicator (1–5) with active highlight,
  - window buttons/list from adapter (current workspace; click focuses; middle-click closes),
  - clock from `org.freedesktop.timedate1` or local systemd-timedated, with fallback to GLib wall clock if the D-Bus service is absent.
- **Launcher overlay:** layer-shell overlay, shown on Super+d or panel click. Reads `.desktop` entries from `/usr/share/applications` and `~/.local/share/applications`; filters by UTF-8 name/comment; starts `.desktop` entries with `GLib::spawn`; closes on Escape or focus loss. Must show Debian apps (e.g. `foot`).
- **Running/window switcher:** Super+Tab or panel window list cycles focus through adapter; closing via button uses `CloseWindow`.
- **Settings window:** normal xdg-shell window (GTK4), separate process/window `nexus-settings`, opened from panel/launcher. Tabs:
  - Display: output list from adapter, mode/resolution, scale 1/2, background color.
  - Input: Sway keyboard layout selection (`us`, `ir`), pointer acceleration toggle if supported by Sway command.
  - Appearance: panel position/height? Keep bounded to panel opacity/theme? Implement only panel height/theme mode if cheap; otherwise mark not supported in UI.
  - Session: logout/lock buttons.
  - Settings persist in `~/.config/nexus/settings.toml`; `nexus-session` and Settings apply them through the adapter on start and on change. Invalid values produce a visible error, no partial apply.
- **RTL/Unicode:** GTK4/Pango with `fonts-noto-core`; Settings/launcher must render Persian/Arabic sample text correctly; no custom text renderer.
- **Crash recovery:** `nexus-session` starts Sway with `exec` of `nexus-shell-supervisor`; supervisor starts `nexus-shell`, waits for exit, restarts after 1 s, allows up to 5 restarts in 60 s, then logs and stops restarting. Sway, adapter and client windows stay alive. `nexus-settings` is launched on demand and is not supervised.

### 4.3 Session and Wayland integration

- `nexus-session` is a small executable/script that:
  - requires a real user session in release images; test profile starts it only for the `nexus` user;
  - exports `XDG_CURRENT_DESKTOP=sway`, `XDG_SESSION_DESKTOP=nexus`, `XDG_SESSION_TYPE=wayland`, `WLR_RENDERER` (set to `pixman` in QEMU/test; unset or hardware default only when a named device is validated), `MOZ_ENABLE_WAYLAND=1`, `QT_QPA_PLATFORM=wayland`;
  - starts Sway with the pinned config and a clean `XDG_RUNTIME_DIR`.
- Sway config: `xwayland enable`; `output * bg #101418 solid_color`; no bar/waybar; `exec /usr/libexec/nexus/compositor-adapter`; `exec /usr/libexec/nexus/nexus-shell-supervisor`; keybindings:
  - Super+Enter → `foot` (test/dev terminal),
  - Super+d → launcher (adapter/shell command; Shell grabs key via layer-shell keyboard mode or adapter signal),
  - Super+1..5 → switch workspace,
  - Super+Shift+1..5 → move focused window to workspace,
  - Super+Shift+q → close window,
  - Super+Left/Right → focus previous/next window,
  - Super+Shift+Space → toggle floating,
  - Super+m → minimize (scratchpad), Super+Shift+m → restore last minimized window.
- Input: libinput + udev via Sway; QEMU virtio-keyboard and virtio-tablet are the test devices. No custom input daemon.
- Portals: `xdg-desktop-portal` service starts in the user session; `xdg-desktop-portal-wlr` handles screencast/screenshot on Sway; `xdg-desktop-portal-gtk` is fallback for file chooser/other interfaces. Verify interfaces with `busctl --user` and record which backend serves screenshot. `grim` must work directly as the screenshot baseline.
- Clipboard: native Wayland selection via GTK/`wl-copy`/`wl-paste`; XWayland clipboard sync tested with an X11 client.
- XWayland: enabled in the Sway config; test with `xeyes`/`xclock`; adapter must list and control XWayland windows. If the X11 client cannot start, record as unsupported with the exact error; do not hide it.

## 5. Work packages (bounded)

| ID | Deliverable | Depends on | Done when |
|---|---|---|---|
| W1 | Desktop package lists + lock; M2 image build (`scripts/build-m2-image.sh`); test-only `nexus` user and session launcher; Sway config; release/test profile checks | M1 gate | M2-T01, M2-T02 pass locally and in CI |
| W2 | Compositor adapter crate, D-Bus API, Sway IPC subscription, unit tests | W1 | M2-T04 unit tests pass; adapter starts in session |
| W3 | Nexus Shell panel, launcher, window list, workspace indicator, shell supervisor | W2 | M2-T03..T08 pass |
| W4 | Settings window + persistence + display/keyboard/background apply | W2, W3 | M2-T09, M2-T10 pass |
| W5 | Clipboard, portals, XWayland, RTL text tests; crash recovery | W3 | M2-T11..T15 pass |
| W6 | Performance measurement script, budgets, docs/evidence, CI gate update | W1–W5 | M2-T16..T18 pass; CI green or verified blocker |

Each work package gets at most two focused fix iterations per blocking issue, per the roadmap anti-loop rule.

## 6. Test cases and acceptance criteria

All tests run on QEMU 8.2.2 + OVMF 2024.02, `q35`, `accel=tcg`, 512 MiB RAM, 2 vCPU, virtio-blk/net/keyboard/tablet/rng, user-mode network, serial console. For M2, add `-device virtio-gpu-pci` with `-display none` (DRM/KMS device `/dev/dri/card0` present; if not, record blocker and do not substitute headless backend for the acceptance test). Software rendering uses `WLR_RENDERER=pixman`. Automated tests are orchestrated by `tests/desktop/m2_qemu_test.py`; they log into the test profile as root over serial, start the `nexus` user session, and interact through D-Bus, Sway IPC adapter, `wtype`, `wl-copy`/`wl-paste`, `grim`, and QEMU QMP input events where needed. The test image uses an ephemeral random credential; no fixed password exists in the repository.

| ID | Test | Acceptance |
|---|---|---|
| M2-T01 | Build desktop release and test images from clean workspace with locked packages | Both builds exit 0; `config/desktop/packages.lock` matches installed manifest; release check passes; no test credential in release |
| M2-T02 | Boot test image; start session; verify DRM/KMS and renderer | Kernel 6.12.117 LTS; `/dev/dri/card0` exists; `WLR_RENDERER=pixman`; `sway --version` = 1.10.1; Sway socket + session D-Bus exist; `SessionReady` signal received |
| M2-T03 | Panel surface | Layer-shell panel exists at top (32 px exclusive zone); Shell test D-Bus/property reports panel geometry; `grim` screenshot saved and shows non-background pixels in the panel rectangle; panel has workspace indicator, window list area and clock |
| M2-T04 | Launcher | Super+d or panel click opens overlay; typing `foot` filters; Enter launches `foot`; adapter `ListWindows` gains a window with app_id `foot`; Escape closes launcher |
| M2-T05 | Multi-window management through adapter | Two `foot` windows listed; `FocusWindow` changes active window; `MoveWindow` and `ResizeWindow` change reported rect; `CloseWindow` removes window; adapter is the only caller of Sway IPC for these actions |
| M2-T06 | Workspaces | `MoveWindowToWorkspace` moves a window to workspace 2; `SwitchWorkspace` switches 1↔2; `ListWorkspaces` shows focused/visible flags; window list follows current workspace |
| M2-T07 | Minimize/maximize mapping | `Minimize` hides window from current workspace and marks `scratchpad=true`; `RestoreWindow` returns it focused; `SetMaximized(true)` makes window fullscreen with rect equal to output; `SetMaximized(false)` restores; record screenshots. If this mapping fails product acceptance, stop and open a labwc fallback ADR instead of patching Sway |
| M2-T08 | Keyboard shortcuts | `wtype` (or QMP key events) sends Super+Enter, Super+d, Super+1/2, Super+Shift+q, Super+m; each produces the documented adapter/window effect; no root login needed |
| M2-T09 | Pointer/display input | `libinput list-devices` shows virtio keyboard and tablet; QMP `input-send-event` moves pointer over panel/window and clicks; focus/click behavior matches; `wayland-info` reports output 1280x800 at scale 1 |
| M2-T10 | Settings and persistence | Settings sets output scale 2 and keyboard layout `ir`; adapter reports new values; restart session (or relaunch Settings) reloads saved `settings.toml`; invalid mode shows error and leaves previous mode unchanged |
| M2-T11 | Clipboard | `wl-copy` text → `wl-paste` in another native client returns same UTF-8 text; X11 clipboard exchange via XWayland client works or is recorded as unsupported with exact error |
| M2-T12 | XWayland | `xeyes`/`xclock` starts on `DISPLAY`; adapter lists its window and can focus/close it; if it fails, test fails and records logs (no silent pass) |
| M2-T13 | Portals and screenshot | Portal user services running; `grim` screenshot passes; portal screenshot/ screencast interface availability recorded from `busctl --user`; unsupported interfaces listed as limitations, not claimed |
| M2-T14 | RTL/Unicode | Settings/launcher and a test label render a Persian/Arabic + mixed-direction sample with `fonts-noto-core`; screenshot saved for visual evidence; no missing-glyph boxes for the sample |
| M2-T15 | Crash recovery | `kill -9` Shell PID; session survives, client windows stay in adapter; supervisor restarts Shell within 5 s (max 5 restarts/60 s); panel and `SessionReady` return; a second kill also recovers |
| M2-T16 | Resource measurement | Measure after 10 s idle at 1280x800, `WLR_RENDERER=pixman`: total used RAM, `MemAvailable`, PSS of Sway, Shell, adapter, portal processes, XWayland; idle CPU from `/proc/stat` for 10 s; session-ready time; Shell restart time; disk usage; frame timing from Shell test pattern. Store raw values in `docs/evidence/m2/` and compare with budgets |
| M2-T17 | Release posture | Release desktop image: root locked (`*`), serial/local getty masked, no test session/auto-login, no test credential, no probe; test profile refuses empty/short password; release refuses `NEXUS_TEST_ROOT_PASSWORD` |
| M2-T18 | Docs/evidence | `docs/16-m2-report.md` records commits, exact commands, results, measurements, limitations, unresolved items; `docs/10` matrix updated with evidence; CI workflow runs M2 gate and uploads logs/screenshots/metadata |

### 6.1 Performance budgets (M2, QEMU TCG, 1280x800, pixman)

M1 baseline for comparison (measured, see `docs/14`): idle headless memory ~72.8 MiB used; idle CPU 98.8% idle; boot ~30–32 s under TCG. Desktop, desktop+IDE and agent footprints are reported separately; do not merge them into one number.

| Metric | Target | Hard gate |
|---|---|---|
| Total idle desktop RAM (all desktop processes, 512 MiB VM) | ≤ 200 MiB used | > 260 MiB fails |
| Sway PSS | ≤ 60 MiB | report |
| Nexus Shell PSS (panel + launcher idle) | ≤ 60 MiB | > 100 MiB fails |
| Compositor adapter PSS | ≤ 15 MiB | report |
| Shell + adapter PSS | ≤ 70 MiB | > 110 MiB fails |
| Idle CPU over 10 s (desktop idle, no animation) | ≥ 98% idle | < 95% idle fails |
| Session ready (Sway start → Shell `SessionReady`) | ≤ 15 s | > 30 s fails |
| Shell restart after kill | ≤ 5 s | > 10 s fails |
| Frame pacing (Shell test pattern, 1280x800 pixman) | p95 frame interval ≤ 33 ms (≥30 Hz) | record; > 100 ms fails |
| Added raw image size vs M1 release (940,590,080 bytes) | ≤ 250 MiB | report; > 400 MiB requires review |
| Build-only Rust toolchain in final image | absent | `rustc`/`cargo` present fails |

All budgets are initial M2 targets, not measured results. If a budget fails, M2 records the measured value and either fixes it within the two-iteration limit or records a bounded waiver with rationale in the M2 report; do not silently relax the gate.

## 7. Risks and fallback

- **Sway tiling semantics for minimize/maximize:** validated by M2-T07; fallback is labwc via new ADR.
- **Nexus Shell toolkit weight or GDK/GTK layer-shell issues:** first choice is GTK4 + `gtk4-layer-shell` in Rust with Debian-packaged crates. If the packaged crate set blocks the build, narrow UI features before adding vendored crates; record the limitation.
- **Portal backend mismatch:** `xdg-desktop-portal-wlr` needs a Sway session environment. If screenshot portal automation is not reliable, keep `grim` as baseline and record portal interface status as partial; do not claim portal support beyond what `busctl --user` and a real call show.
- **QEMU virtio-gpu + pixman behavior:** if Sway cannot start on `/dev/dri/card0` under QEMU, record the exact error and try `virtio-vga`/`virtio-gpu-pci` combinations once; a headless-backend-only pass is a test-environment finding, not an acceptance pass for the DRM/KMS requirement.
- **XWayland and clipboard:** optional compatibility layer; report exact pass/fail; do not hide failures.
- **Sandbox limitations:** M1 was built and tested in an unprivileged container with extracted tools. M2 implementation should be built/tested on a root host or CI runner; if the sandbox lacks DRM/KVM or Rust build dependencies, use CI or document the blocker with exact commands.

## 8. Exit checklist

- [ ] W1–W6 complete; only bounded fixes per issue.
- [ ] M2-T01..M2-T18 pass, with logs/screenshots/measurements committed under `docs/evidence/m2/`.
- [ ] Release desktop image keeps M1 security posture; test credential is ephemeral only.
- [ ] Budgets table filled with measured values (not estimates), including failures/waivers.
- [ ] `docs/16-m2-report.md`, `docs/10`, `docs/09`, `CONTEXT.md`, `README.md`, `WORKLOG.md` updated.
- [ ] CI M2 gate green or verified external blocker documented.
- [ ] Next bounded task M3 (real VS Code) is prepared only after M2 passes.
