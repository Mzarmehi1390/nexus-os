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

## Scope and limitations

This script launches QEMU interactively. It does not automatically assert that the desktop has booted. CI currently builds and integrity-checks the ISO, but does not claim a VM boot test. An automated test must capture boot evidence and assert a guest-ready signal rather than treating a running QEMU process as proof of successful boot.
