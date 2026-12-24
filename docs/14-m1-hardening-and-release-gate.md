# 14 — M1 Hardening and Release Gate Report

**Milestone:** M1 — Bootable Linux base, independent validation and hardening  
**Date:** 2026-12-24  
**Branch:** `freebuff/6a54aa7f7a7c738610393750` (pushed to origin; not merged to `main`)  
**Base commit for local builds:** `d2274be` with hardening changes committed as `831fd9a`  
**CI commit tested:** `831fd9a` — GitHub Actions run [`51616801713`](https://github.com/Mzarmehi1390/nexus-os/actions/runs/51616801713) **completed successfully**  
**Status:** **M1 PASS** for the release gate on the QEMU + OVMF + TCG target, with CI green. Still not validated on KVM or physical hardware. M2 is specified in `docs/15-m2-implementation-spec.md` and is **not implemented**.

## 1. Independent verification and issues found

The committed M1 source was inspected and the build and tests were rerun from scratch. Previous PASS claims were not reused.

Findings and fixes:

| Finding | Fix |
|---|---|
| `scripts/configure-rootfs.sh` defaulted root password to `nexus`, and the smoke test defaulted to the same password | Removed all default credentials. The default profile is now **release** (root locked). The **test** profile requires `NEXUS_TEST_ROOT_PASSWORD` (≥12 characters, random salt) and release refuses that variable. CI/gate generate `openssl rand -hex 16` per run. |
| Release and test behavior was mixed in one image (test password, probe, serial getty always present) | Added explicit `NEXUS_IMAGE_PROFILE`, with values `release` or `test`. Release: root locked, serial and local getty masked, probe absent, APT update timers masked. Test: probe installed, serial getty enabled, ephemeral test credential, warning logged and recorded in metadata. |
| `scripts/build-rootfs.sh` failed end-to-end in the sandbox: `LD_PRELOAD` used a relative path, then a host path that did not exist inside the chroot | Made the preload path absolute and copied it into the rootfs at the same path for the build; `configure-rootfs.sh` removes it before imaging. After this, the script completed end-to-end. |
| No exact package version lock; `dosfstools` (host build tool) was installed in the guest | Removed `dosfstools` from the guest package list; generated `config/base/packages.lock` with exact versions for all 148 packages; `build-rootfs.sh` uses the lock and fails if a top-level package is missing from it. |
| `network_tls` was an optional check, so a TLS failure could still pass the smoke test | `network_tls` is now a required check in `tests/smoke/qemu_boot_test.py`; there is no optional skip list. |
| No release security assertions or credential-policy tests | Added `tests/security/check_release_rootfs.py`, `tests/security/check_package_lock.py`, release-boot test, negative credential-policy checks in `scripts/m1-gate.sh`. |
| Build could not be repeated cleanly; `SOURCE_DATE_EPOCH` did not reach initramfs generation; ext4 image had no fixed hash seed | `build-rootfs.sh` and `build-image.sh` now default/export `SOURCE_DATE_EPOCH` from the last commit; rootfs mtimes are normalized; `mkfs.vfat --invariant` and fixed ext4 `hash_seed` are used. Kernel, initrd and ESP now reproduce across clean builds. |
| CI used the Ubuntu `debian-archive-keyring` package, which may not match the pinned trixie snapshot | CI now downloads `debian-archive-keyring_2025.1_all.deb` from the pinned snapshot and verifies SHA-256 `9ea7778e443144ca490668737a8ab22dd3e748bb99e805e22ec055abeb3c7fac`, extracts it, and passes that keyring to `build-rootfs.sh`. |

## 2. Commands run and results

Local environment: unprivileged gVisor container (no root, no apt install, no KVM). QEMU 8.2.2, OVMF 2024.02, dosfstools/mtools/mmdebstrap/fakeroot were extracted from pinned Debian/Ubuntu packages as described in `docs/13-m1-bootable-base.md`. Rootfs used the script's constrained sandbox path; image used ownership replay from cached `.deb` archives. CI ran the normal root path on Ubuntu 24.04.

### 2.1 Rootfs build — PASS

Commands (sandbox wrappers; on a normal root host use the section 6 commands):

```
env MMDEBSTRAP_BIN=/tmp/mmdeb/usr/bin/mmdebstrap \
    KEYRING_FILE=/tmp/keyring/usr/share/keyrings/debian-archive-keyring.gpg \
    ./scripts/build-rootfs.sh
```

Observed:

- Unpinned bootstrap after edits: exit 0, 85 s, 148 installed packages.
- Locked clean rebuild (removed `build/rootfs` and `build/sandbox-tools`): exit 0, 95 s; installed package list equals `config/base/packages.lock` exactly (148 packages, diff empty).
- Clean-copy rebuild in `/tmp/nexus-repro` (source copied without `build/` or `out/`): exit 0, 86 s; lock matched; package manifest identical to the gate release manifest.
- After `SOURCE_DATE_EPOCH` was exported by `build-rootfs.sh`, the clean-copy and workspace builds produced the same initrd hash `d469f81ab48703a47d4468ec989e5eb249897dfa3dc5f1b773d7071f05faf95e` and ESP hash `fd56ce5ec65e1e39e20663c78d4822455fe5c3c0f95736f14515b9f03d20cc39`.
- Verified snapshot: Debian 13.8 `trixie` at `https://snapshot.debian.org/archive/debian/20261224T083628Z` (Release redirect returned HTTP 200). Kernel `6.12.117+deb13-amd64` (6.12.117-1), systemd `257.13-1~deb13u1`, 148 packages.
- The normal root path (`run_normal`) was not available locally (no root). CI step 6 ran it and succeeded.

### 2.2 Release image build and security checks — PASS

Command:

```
env -u NEXUS_TEST_ROOT_PASSWORD NEXUS_IMAGE_PROFILE=release \
    DEBS_DIR=/tmp/m1-debs FAKEROOT_BIN=/tmp/fakeroot \
    ./scripts/build-image.sh
python3 tests/security/check_release_rootfs.py build/rootfs build/esp-tree out/m1-build-info.txt
python3 tests/security/check_package_lock.py out/package-manifest.txt config/base/packages.lock
```

Observed:

- Release image SHA-256 (fresh, before boot): `c93c39dd37aba42358dd771a90f7d4761992be74aef29017e081f729796e19c2` (940,590,080 bytes, ~897 MiB; ESP 128 MiB, root ext4 768 MiB; rootfs content 346,907,537 bytes).
- Release metadata: `image_profile=release`, `root_account=locked`, `serial_getty=masked`, `probe=absent`.
- `RELEASE CHECK PASS`: root password `*`; no account with a usable password hash; no `sshd`/`dropbear`; no SSH host keys or `authorized_keys`; probe artifacts absent; `serial-getty@ttyS0.service` and `getty@tty1.service` masked to `/dev/null`; `apt-daily.timer` and `apt-daily-upgrade.timer` masked; `/etc/shadow` 0640, `/etc/gshadow` 0640, `/root` 0700, `/tmp` 1777, `/etc/passwd` 0644; systemd-boot `editor no`; recovery entry uses `rescue.target`; no passwordless `init=/bin/sh` or `single`; metadata release/locked/masked/absent.
- `PACKAGE LOCK CHECK PASS: 148 packages match config/base/packages.lock`.
- Credential policy negative tests PASS: release profile refuses a set `NEXUS_TEST_ROOT_PASSWORD`; test profile refuses an empty password and a short (<12 characters) password. All fail before changing files.
- Test-profile build (in the gate) fresh SHA-256: `04a6ddab9ef8c961090bc0ad1f412af8e4e670705f527270f04d0e3d0aade9`, with `image_profile=test`, `root_account=test-credential`, `serial_getty=enabled`, `probe=enabled` and an ephemeral random password. Not for distribution.
- No default/hardcoded credential remains in `scripts/`, `config/`, `tests/` or `.github/`. Historical `docs/13` and `docs/evidence/m1/` retain the old test-password description and are marked historical/superseded.

### 2.3 Release image boot — PASS

Command:

```
python3 tests/smoke/release_boot_test.py --image out/nexus-m1-amd64.img \
    --log build/test-logs/m1-release-boot-serial.log
```

Observed (QEMU 8.2.2, OVMF 2024.02, `q35`, `accel=tcg`, 512 MiB RAM, 2 vCPU, no display, serial log):

- Kernel `6.12.117+deb13-amd64` starts.
- `multi-user.target` reached: yes. `graphical.target` reached: yes.
- No `Failed to start` / `Failed with result` lines; no emergency mode; no probe marker; no login prompt and no rescue/maintenance prompt on serial.
- `RELEASE BOOT PASS`. Serial evidence: `docs/evidence/m1-hardening/release-boot-serial.txt`. QEMU boot modifies the read-write image; post-boot hash was `513ffed37b32bd923382d877205a65e6fcde8be19fc5578fc9c31d6d565e1256`.

### 2.4 Interactive test-profile smoke test — PASS

Command (inside `scripts/m1-gate.sh`; password passed only through the environment):

```
NEXUS_TEST_ROOT_PASSWORD="$(openssl rand -hex 16)" \
    python3 tests/smoke/qemu_boot_test.py --image out/test/nexus-m1-amd64.img \
    --log build/test-logs/m1-boot-serial.log
```

Observed (QEMU/OVMF TCG, same configuration):

| Check | Result |
|---|---|
| UEFI boot via OVMF + systemd-boot; kernel 6.12.117, Debian 13.8 | PASS |
| PID 1 systemd; no failed units | PASS |
| ext4 root read-write; 4 MiB storage write/read | PASS |
| DHCP `10.0.2.15/24`, gateway ping, DNS, HTTPS client (`network_tls`) | PASS |
| Input nodes and virtio keyboard | PASS |
| Probe status | `NEXUS_M1_PROBE_END status=PASS fails=0` |
| Interactive serial root login with ephemeral password | PASS |
| Final `systemctl is-system-running` | `running` |
| `rescue.target`: maintenance prompt, shell, command, exit back to login prompt | PASS |
| `PASS: all required M1 smoke checks passed` | PASS |

Measurements from this run (TCG, not KVM/hardware):

| Metric | This run | Original M1 report (`docs/13`) | Note |
|---|---|---|---|
| Boot, kernel | 10.519 s | 11.932 s | TCG variance |
| Boot, userspace | 19.618 s | 22.400 s | TCG variance |
| Boot, total | **30.138 s** | 34.332 s | `systemd-analyze`, TCG |
| Idle memory, settled | **75,324 kB (~73.6 MiB) used** (466,784 kB total, 391,460 kB available) | 74,860 kB (~73.1 MiB) | 512 MiB guest |
| Memory during probe | 88,512 kB (~86.4 MiB) | 83,456 kB (~81.5 MiB) | probe runs network tests |
| Idle CPU | **98.8% idle** over 5 s guest sample | 98.7% idle | `/proc/stat` |
| Package count | 148 | 149 | removed `dosfstools` guest package |
| Raw image size | 940,590,080 bytes (~897 MiB) | 940,590,080 bytes | unchanged partition sizes |

The results agree with the original M1 evidence within TCG variance. The original evidence did not prove release hardening, package lock, mandatory TLS, or the end-to-end `build-rootfs.sh` path; this run does.

### 2.5 Full gate and CI

- Local gate `scripts/m1-gate.sh`: exit 0 in **158 s** on the final run. It ran release build, release checks, package lock check, credential-policy negative tests, release boot, test-image build with ephemeral password, and interactive smoke test. Full log: `docs/evidence/m1-hardening/gate-run.txt`.
- GitHub Actions workflow `.github/workflows/m1-image.yml` validated with `actionlint 1.7.7` locally (`actionlint OK`).
- Pushed branch `freebuff/6a54aa7f7a7c738610393750` at commit `831fd9a`. Run [`51616801713`](https://github.com/Mzarmehi1390/nexus-os/actions/runs/51616801713), event `push`, job `build-and-boot` on `ubuntu-24.04`: **completed `success`**, started 2026-12-24T15:39:48Z, completed 15:42:55Z. All steps passed: checkout; install tools; validate scripts/tests; fetch pinned Debian archive keyring; build root filesystem (normal root path, pinned snapshot and lock); run M1 release gate (release image, checks, release boot, test boot); upload test logs and build metadata; post-checkout; complete job.
- CI artifact contents were not downloaded into this workspace; success was verified from the GitHub Actions API run and per-step job status. CI step names and conclusions were observed directly.

## 3. Security and release posture review

- **Credentials:** release root password hash is `*` (locked); all other accounts are locked (`*`/`!`). No usable password hash exists in `/etc/shadow`. No serial/local getty in release. Test profile only: root hashed with an ephemeral random password (≥12 chars, random salt, never stored in the repo); serial getty enabled; probe timer enabled.
- **No remote login:** no `openssh-server`, no `dropbear`, no `sshd` binary, no SSH host keys, no `authorized_keys`. Note: Debian `systemd` ships an empty `/etc/ssh/ssh_config.d` with a client proxy config symlink; it is not a server.
- **Services enabled in release:** `systemd-networkd`, `systemd-resolved`, `systemd-timesyncd` (multi-user wants); standard local Debian timers `dpkg-db-backup.timer`, `e2scrub_all.timer`, `fstrim.timer`, plus `e2scrub_reap.service` and `remote-fs.target`. Network-active APT timers (`apt-daily.timer`, `apt-daily-upgrade.timer`) are masked. The test-only probe service/timer exist only in the test profile. No display manager, no web server, no container runtime, no auto-update service.
- **Packages:** 148 packages (minbase + kernel + systemd + boot/initramfs + networkd/resolved/timesyncd + iproute2/iputils-ping/curl/ca-certificates + e2fsprogs/util-linux/procps). Removed `dosfstools` (build host tool). Full version list in `docs/evidence/m1-hardening/release-package-manifest.txt` and exact lock in `config/base/packages.lock`. Standard Debian SUID binaries remain (util-linux, passwd/shadow, dbus helper); they were not removed or re-permissioned.
- **Permissions/ownership:** `/etc/shadow` 0640 root:shadow, `/etc/gshadow` 0640 root:shadow, `/etc/passwd` 0644 root:root, `/root` 0700, `/tmp` 1777. On the normal root build and CI, package ownership comes from dpkg; in the unprivileged sandbox it was replayed from `.deb` archives under fakeroot and spot-checked with `debugfs`. Release checks enforce modes and (when run as root) ownership.
- **Boot config:** GPT fixed GUIDs and root PARTUUID; systemd-boot `editor no`, timeout 3; entries `nexus.conf` and `nexus-recovery.conf` (`systemd.unit=rescue.target`), no `init=/bin/sh` or `single`. Kernel command line keeps `systemd.gpt_auto=0` (needed by the virtio layout) and serial console output for logs; release getty is masked. Recovery in release needs out-of-band root/filesystem access because root is locked; rescue with authentication was tested only in the test profile (ephemeral credential).
- **Test credentials cannot enter release:** `build-image.sh` and `configure-rootfs.sh` both refuse `NEXUS_TEST_ROOT_PASSWORD` when `NEXUS_IMAGE_PROFILE=release`; the default is release; metadata records the profile; the gate checks release metadata, shadow state, masks and probe absence. No fixed password string remains in code/config/tests.

## 4. Build reproducibility

- **Pinned snapshot:** Debian 13.8 `trixie`, snapshot `https://snapshot.debian.org/archive/debian/20261224T083628Z`; Release URL resolved (HTTP 200 after redirect). Keyring pinned to `debian-archive-keyring 2025.1`, `.deb` SHA-256 `9ea7778e443144ca490668737a8ab22dd3e748bb99e805e22ec055abeb3c7fac`.
- **Exact package versions:** `config/base/packages.lock` (148 packages). `scripts/build-rootfs.sh` uses the lock, checks every top-level package in `packages.list` is present, and the installed manifest matched the lock across the workspace rebuild and clean-copy rebuild.
- **Clean workspace:** rebuilt in a copied tree without `build/` or `out/`; rootfs build and release image build succeeded; manifest identical. CI also built from a fresh checkout on a clean root runner.
- **Deterministic parts (verified):** kernel SHA-256 `14159c607ad9762133db41e479dafecde1d6a5fe715a8d65d292a3262e4b6bed`, initrd SHA-256 `d469f81ab48703a47d4468ec989e5eb249897dfa3dc5f1b773d7071f05faf95e`, systemd-boot sha256, and ESP image SHA-256 `fd56ce5ec65e1e39e20663c78d4822455fe5c3c0f95736f14515b9f03d20cc39` were identical between the clean-copy build and the final workspace build.
- **Remaining non-determinism:** the raw ext4/disk image hash differs between clean builds (`6de46964…` in the clean copy vs `c93c39dd…` in the final gate) because ext4 inode `ctime`/`atime` copy build-host metadata that `touch` cannot set and e2fsprogs does not fake for source inodes. File contents, package set, kernel, initrd and ESP match. Test-profile images also differ because the test password and salt are random by design. QEMU boot modifies the disk image read-write; recorded hashes are for fresh images only.
- **Not measured:** compressed image size, CPU wakeups, KVM/physical boot time, hardware GPU paths.

## 5. M1 release gate checklist

| Gate condition | Status | Evidence |
|---|---|---|
| Clean build succeeds | **PASS** | Sandbox clean rebuild (lock match) and clean-copy rebuild; CI step 6 succeeded on root runner |
| Image boots in QEMU/OVMF | **PASS** | Release boot test PASS; test-profile interactive boot PASS |
| All mandatory smoke tests pass | **PASS** | 12/12 checks incl. `network_tls`; login and rescue PASS |
| No fixed test credential remains in release configuration | **PASS** | Release root locked; release checks; credential-policy negative tests; no hardcoded default in code/config/tests |
| CI green, or verified external blocker documented | **PASS (green)** | Run `51616801713` completed `success`; no blocker |
| Documentation matches what was tested | **PASS** | This report, `docs/evidence/m1-hardening/`, updated status docs; `docs/13` marked historical |

**M1 status: PASS.** The release gate is complete for the QEMU/OVMF TCG target. CI is green. Unresolved limitations are listed below; none blocks the M1 gate.

## 6. Required host dependencies and exact commands

On an Ubuntu 24.04 root host (same as the CI runner):

```
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  mmdebstrap debian-archive-keyring dosfstools mtools e2fsprogs \
  qemu-system-x86 ovmf python3 fakeroot zstd gcc openssl curl

# Pinned Debian archive keyring (same as CI)
mkdir -p build/keyring
curl -fsSL -o build/keyring.deb \
  "https://snapshot.debian.org/archive/debian/20261224T083628Z/pool/main/d/debian-archive-keyring/debian-archive-keyring_2025.1_all.deb"
echo "9ea7778e443144ca490668737a8ab22dd3e748bb99e805e22ec055abeb3c7fac  build/keyring.deb" | sha256sum -c -
dpkg-deb -x build/keyring.deb build/keyring

# Build rootfs (uses config/base/packages.lock and pinned snapshot)
sudo env KEYRING_FILE="$PWD/build/keyring/usr/share/keyrings/debian-archive-keyring.gpg" \
  ./scripts/build-rootfs.sh

# Full release gate: release build + checks + release boot + test build/boot
sudo ./scripts/m1-gate.sh
```

Individual release steps (also inside the gate):

```
env -u NEXUS_TEST_ROOT_PASSWORD ./scripts/build-image.sh
python3 tests/security/check_release_rootfs.py build/rootfs build/esp-tree out/m1-build-info.txt
python3 tests/security/check_package_lock.py out/package-manifest.txt config/base/packages.lock
python3 tests/smoke/release_boot_test.py --image out/nexus-m1-amd64.img
```

The test profile must be built only with an explicit ephemeral password, for example:

```
NEXUS_IMAGE_PROFILE=test NEXUS_TEST_ROOT_PASSWORD="$(openssl rand -hex 16)" \
  OUT_DIR=out/test ./scripts/build-image.sh
NEXUS_TEST_ROOT_PASSWORD="…same value…" \
  python3 tests/smoke/qemu_boot_test.py --image out/test/nexus-m1-amd64.img
```

Do not put the test password in a file, commit it, or reuse it. In this sandbox, `mmdebstrap`/`mmdeb` came from `/tmp/mmdeb`, the keyring from `/tmp/keyring`, QEMU/OVMF/dosfstools/mtools from `/tmp/tools`, and image builds used `DEBS_DIR`/`FAKEROOT_BIN` with the sandbox path; those workarounds are not required on a normal root host.

## 7. Unresolved limitations and blocker disposition

- **No hard blocker remains for M1.** CI is green; no external blocker is claimed.
- No KVM (`/dev/kvm`) or physical hardware test; all timings are TCG software emulation.
- Full disk image hash is not bit-identical across clean builds because of ext4 inode `ctime`/`atime`; content, package lock, kernel, initrd and ESP are reproducible.
- The unprivileged sandbox could not run the normal root path locally; CI did run it and passed. The sandbox paths remain build-only helpers and are documented as such.
- Release recovery (`rescue.target`) cannot authenticate because root is locked and console gettys are masked; recovery requires out-of-band access in M1. Authenticated installer/recovery belongs to M5.
- The systemd-boot recovery menu entry was not auto-selected through the UEFI menu; rescue behavior was tested by `systemctl isolate rescue.target` in the test profile.
- QEMU tests mount root read-write and mutate the test image; rebuild or use an overlay for repeatable runs.
- Test password and probe exist only in the explicitly requested test profile; test image hashes are ephemeral.
- Not measured in M1: compressed image size, CPU wakeup counts, desktop/IDE/agent memory, GPU acceleration.

## 8. Next bounded task

**M2 — minimal graphical desktop (Sway + Nexus Shell)**, specified in [`docs/15-m2-implementation-spec.md`](15-m2-implementation-spec.md). Do not start M3 (VS Code) before M2 passes its exit gate.
