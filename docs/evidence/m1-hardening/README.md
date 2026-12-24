# M1 Hardening and Release Gate Evidence

Date: 2026-12-24  
Base commit during builds: `d2274be` (working tree with the hardening changes committed as `831fd9a`).  
Build environment: unprivileged gVisor sandbox, Ubuntu 24.04 userspace, no root, no KVM, no apt install. Tools were extracted from pinned Debian/Ubuntu packages as described in `docs/13-m1-bootable-base.md`; the rootfs was built with `scripts/build-rootfs.sh` using its constrained sandbox path (user namespace + temporary fake-chown shim), and the image was assembled by `scripts/build-image.sh` using the unprivileged host UID with ownership restored from the cached `.deb` archives under fakeroot. The CI workflow uses the normal root path.

## Files

- `gate-run.txt` — full output of `scripts/m1-gate.sh` (final passing run, 158 s). Includes release checks, package lock check, credential-policy negative tests, release boot test, test-profile build and interactive smoke test.
- `release-boot-serial.txt` — serial console capture of the release image boot (`tests/smoke/release_boot_test.py`).
- `test-boot-serial.txt` — serial console capture of the test-profile interactive smoke run (`tests/smoke/qemu_boot_test.py`).
- `release-build-info.txt` — release image metadata (`image_profile=release`, root locked, serial getty masked, probe absent).
- `release-package-manifest.txt` — 148 installed packages for the release image.
- `release-SHA256SUMS.txt` — SHA-256 of the freshly built release image (boot tests modify the disk image read-write).
- `release-image-layout.txt` — GPT layout and offsets.
- `test-build-info.txt`, `test-SHA256SUMS.txt` — metadata and fresh hash of the test-profile image (ephemeral random password; not distributed).
- `clean-rebuild.txt` — notes from the clean-workspace rebuild test and reproducibility observations.

## Key results

- Release image fresh SHA-256: `c93c39dd37aba42358dd771a90f7d4761992be74aef29017e081f729796e19c2` (940,590,080 bytes).
- Test image fresh SHA-256: `04a6ddab9ef8c961090bc0ad1f412af8e4ecc670705f527270f04d0e3d0aade9` (ephemeral credential; do not distribute).
- Release checks: PASS. Root locked (`*`), no usable password hashes, no SSH daemon/host keys/authorized keys, probe absent, serial/local getty masked, APT update timers masked, `/etc/shadow` 0640, `/etc/gshadow` 0640, `/root` 0700, `/tmp` 1777, systemd-boot `editor no`, recovery entry uses `rescue.target`, no passwordless shell/single options, build metadata is release/root-locked/masked/absent.
- Package lock check: PASS, 148 packages match `config/base/packages.lock`.
- Credential policy: PASS. Release profile refuses `NEXUS_TEST_ROOT_PASSWORD`; test profile refuses an empty or short (<12 chars) password. No default password exists in scripts, config or tests.
- Release boot: PASS. Kernel `6.12.117+deb13-amd64`, `multi-user.target` and `graphical.target` reached; no failed units, no emergency mode, no login or rescue prompt, no probe output.
- Interactive test-profile smoke: PASS. All 12 checks PASS including `network_tls`; final systemd state `running`; serial root login (ephemeral password); `rescue.target` maintenance prompt, shell, command and exit back to login PASS.
- Measured test-profile metrics (QEMU 8.2.2, OVMF 2024.02, `q35`, `accel=tcg`, 512 MiB RAM, 2 vCPU): boot 10.519 s kernel + 19.618 s userspace = 30.138 s; settled memory 466,784 - 391,460 = 75,324 kB (~73.6 MiB) used; probe-time used 88,512 kB; idle CPU 98.8% idle over 5 s.
- Rootfs: 346,912,683 bytes (~330.8 MiB) in test state, 148 packages. Raw image 940,590,080 bytes (~897 MiB). ESP fixed content hash `fd56ce5ec65e1e39e20663c78d4822455fe5c3c0f95736f14515b9f03d20cc39`.

## CI

GitHub Actions run [`51616801713`](https://github.com/Mzarmehi1390/nexus-os/actions/runs/51616801713) at commit `831fd9a` on branch `freebuff/6a54aa7f7a7c738610393750`: **completed `success`** on `ubuntu-24.04`, job `build-and-boot`, started 2026-12-24T15:39:48Z, completed 15:42:55Z. All workflow steps passed, including the normal root `scripts/build-rootfs.sh`, `scripts/m1-gate.sh`, both QEMU boots, and artifact upload. Status was checked through the GitHub Actions API; the uploaded artifact was not downloaded locally. Details: `docs/14-m1-hardening-and-release-gate.md` section 2.5.
