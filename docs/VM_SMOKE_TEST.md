# Live ISO VM Smoke Test

A successful image build and checksum do **not** prove that the image boots into a usable desktop. This is the manual boot-validation procedure.

## Host requirements

On Debian 13:

```sh
sudo apt install qemu-system-x86 qemu-system-gui xorriso
```

For UEFI testing, install an OVMF firmware package. KVM is optional; without access to `/dev/kvm`, QEMU uses software emulation and may be slow.

## Run

From the repository root, using the actual ISO path:

```sh
scripts/test-iso-vm.sh live-image-amd64.hybrid.iso
```

Optional settings:

```sh
scripts/test-iso-vm.sh --memory-mib 4096 --cpus 2 image.iso
scripts/test-iso-vm.sh --uefi image.iso
```

If an adjacent `.sha256` file exists, it is checked before launch. The VM has no virtual hard disk and will not install to or modify the host. Close the QEMU window to end the test.

## Manual acceptance checklist

Record the result, QEMU version, host CPU/RAM, firmware mode, and ISO checksum.

- [ ] Firmware/bootloader appears and the live kernel starts.
- [ ] Live system reaches a graphical login/session without a boot loop.
- [ ] Keyboard and pointer input work.
- [ ] Display resolution is usable and the desktop is not corrupted.
- [ ] Terminal opens and basic commands execute.
- [ ] Network interface is detected; connectivity works when available.
- [ ] Audio device is detected (output depends on host setup).
- [ ] System shuts down or restarts cleanly.
- [ ] No release-blocking errors appear in the session.

Prioritize a BIOS/SeaBIOS pass first, then repeat with `--uefi`. Do not mark the VM boot milestone complete until the checklist has been performed and results recorded.

## labwc candidate checks

When testing the isolated `nexus-os-labwc-candidate-amd64` artifact, use
the same checklist above and additionally verify:

- [ ] LightDM presents the expected login screen.
- [ ] The selected user session is **labwc (Wayland)**, not an Xfce session.
- [ ] In a terminal, run `printf 'XDG_SESSION_TYPE=%s\\nXDG_CURRENT_DESKTOP=%s\\n' "$XDG_SESSION_TYPE" "$XDG_CURRENT_DESKTOP"`; confirm the session type is `wayland` and the desktop identifies Labwc.
- [ ] The session starts without immediately returning to LightDM.
- [ ] Waybar appears and remains responsive.
- [ ] The Nexus launcher item opens the first-party GTK launcher when clicked.
- [ ] Battery status is shown on battery-equipped hardware and does not break the panel on desktop/VM hardware without a battery.
- [ ] Super+D opens the first-party launcher with application search, categories, and favorites.
- [ ] The configured terminal shortcut opens `foot`.
- [ ] `Super+E` opens the Thunar file manager.
- [ ] `Print` saves a full-screen PNG under `~/Pictures/Screenshots/`.
- [ ] `Super+Shift+S` starts region selection and saves a PNG.
- [ ] `Super+F` toggles fullscreen and `Super+M` toggles maximize.
- [ ] `Alt+left-click` moves a window and `Alt+right-click` resizes it.
- [ ] The labwc window menu and basic window actions work.
- [ ] The root menu contains working Applications, File Manager, Web Browser, and Terminal entries.
- [ ] Mako notification daemon starts and displays a test notification.
- [ ] NetworkManager applet starts when a network device is available.
- [ ] Screen capture tools `grim` and `slurp` are present; validate capture
      interactively without treating package presence as proof of portal support.
- [ ] After a portal request, `busctl --user status org.freedesktop.portal.Desktop` shows the portal service; verify a real application file chooser or screen-sharing request reaches the expected GTK/WLR backend.
- [ ] Log out and back in once to check session restart behavior.
- [ ] Open Persian/Arabic-script text in a GTK app and browser; verify glyph coverage and right-to-left text ordering (font presence alone is not proof of correct shaping or layout).

Capture evidence for failures with the QEMU firmware mode, ISO SHA-256,
LightDM/session logs, and the relevant user journal. The candidate uses upstream labwc/Waybar components with a first-party GTK
launcher integrated with Nexus's trusted application catalog and action broker.
It remains an evaluation profile, not yet the finished Nexus desktop.

## Scope and limitations

This script launches QEMU interactively. It does not automatically assert that the desktop has booted. Automatic CI runs regression and profile/package validation. To conserve runner minutes, ISO builds are manual: open Actions → Build configuration → Run workflow and enable `build_iso`. The workflow builds both the default and labwc candidate images; it still does not claim a VM boot test. An automated test must capture boot evidence and assert a guest-ready signal rather than treating a running QEMU process as proof of successful boot.

## Nexus Shell command entry point

- Run `python3 /usr/lib/nexus-shell/nexus-shell.py display-info`; confirm JSON reports output connector names, enabled state, current mode, position, transform, and scale where available. Confirm monitor make/model/serial fields are not exposed. This is read-only diagnostics; it does not change resolution, scale, or layout.

- Run `python3 /usr/lib/nexus-shell/nexus-shell.py session-info`; confirm it prints valid JSON and identifies the active Wayland session without exposing user-specific paths.
- Press Super+D and click the Nexus panel launcher; both must open the same first-party GTK application list through the Nexus Shell entry point. Search by name, switch categories, toggle favorites, navigate with arrow keys and Page Up/Down (when the app list has focus), and launch Firefox, Thunar, foot, htop, NetworkManager connection editor, and the audio mixer from the trusted catalog. Verify that unknown IDs cannot be launched.
- Confirm the launcher reports a clear error if GTK or the trusted application catalog is unavailable, rather than silently failing.

### Multi-monitor candidate checks

Perform these checks with two displays connected and with their arrangement changed in the desktop display settings:

- [ ] Waybar appears on each active output without duplicate panels on one output.
- [ ] Workspace navigation remains usable from each output; verify the active workspace indicator follows the compositor state.
- [ ] The taskbar on each output shows only the windows intended for that output.
- [ ] Move a normal window between outputs with `Super+Alt+Left/Right/Up/Down` where a neighboring output exists; verify the destination visually.
- [ ] Repeat after changing the display arrangement so the directional mapping is checked against the new layout.
- [ ] Disconnect or disable one output and confirm the remaining desktop stays usable; do not treat a shortcut toward a missing output as a successful move.
- [ ] Reconnect the output and confirm panels and workspace controls recover without restarting the session.

Record output layout, resolution, scale factor, and which checks passed. These are manual runtime checks: XML/JSON regression tests do not establish compositor behavior or hotplug reliability.