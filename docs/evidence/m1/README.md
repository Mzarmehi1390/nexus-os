# M1 Evidence Bundle (historical prototype)

> **Historical:** this bundle records the original M1 prototype. It used a fixed test password (`nexus`), included the probe in the only profile, and did not use a package lock. The current M1 evidence is `docs/evidence/m1-hardening/`; test images now use an ephemeral random credential and release images lock root. Do not reuse the old test password.

Collected: 2026-12-24  
Environment: unprivileged gVisor sandbox, QEMU 8.2.2, OVMF 2024.02, `q35`, `accel=tcg`, 512 MiB RAM, 2 vCPU, virtio disk/net/keyboard/tablet/rng, user-mode networking, serial console captured over stdio.

Files:

- `boot-serial.txt` — full serial console capture of the passing `tests/smoke/qemu_boot_test.py` run.
- `smoke-test-output.txt` — structured test output (`PASS: all required M1 smoke checks passed`).
- `build-info.txt` — pinned build inputs, kernel/systemd versions, image sizes and hashes.
- `package-manifest.txt` — all 149 installed Debian packages with versions.
- `image-layout.txt` — GPT layout, ESP/root offsets and root PARTUUID.
- `SHA256SUMS` — SHA-256 of `out/nexus-m1-amd64.img` at build time.

Notes:

- The guest mounts the root filesystem read-write, so booting the image changes its on-disk SHA-256. `SHA256SUMS` refers to the freshly built image; rebuild with `scripts/build-image.sh` to reproduce it.
- Timings are TCG software emulation and are not representative of KVM or physical hardware.
- The test root password is `nexus` (M1 test image only).

Reproduce on a normal root host:

```
sudo apt-get install -y --no-install-recommends mmdebstrap debian-archive-keyring \
    dosfstools mtools e2fsprogs qemu-system-x86 ovmf python3 fakeroot zstd gcc
sudo env KEYRING_FILE=/usr/share/keyrings/debian-archive-keyring.gpg ./scripts/build-rootfs.sh
sudo ./scripts/build-image.sh
python3 tests/smoke/qemu_boot_test.py
```
