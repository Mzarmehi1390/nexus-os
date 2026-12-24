# 10 — Platform and Application Compatibility Matrix

**Status:** Initial inventory. Unknown means Nexus has not yet tested the exact capability; it does not mean the upstream Linux feature is absent.

## Status definitions
- **Unknown:** no Nexus test evidence.
- **Investigating:** bounded source/API investigation.
- **Prototype:** limited proof only.
- **Partial:** some behavior works; limitations listed.
- **Verified:** defined tests pass on a named Nexus build/target.
- **Blocked:** a known blocker prevents progress.
- **Not planned:** outside v1.

Every status change needs a test result, upstream issue/commit or reproducible investigation note.

## 1. Linux base and hardware
| Capability | Selected foundation | Nexus status | Evidence |
|---|---|---|---|
| x86_64 / UEFI | Linux LTS + systemd-boot | Verified (QEMU/OVMF TCG) | M1 smoke test 2026-12-24; OVMF + systemd-boot menu; kernel + systemd; `docs/evidence/m1/boot-serial.txt` |
| Storage | Linux block layer + ext4 | Verified (QEMU/OVMF TCG) | M1 smoke: ext4 rw root, 4 MiB write/read, rescue.target |
| Network | Linux networking + systemd-networkd | Verified (QEMU/OVMF TCG, user-mode) | M1 smoke: DHCP 10.0.2.15/24, gateway ping, DNS, HTTPS client |
| Input | Linux input + libinput | Prototype (QEMU/OVMF TCG) | M1 smoke: `/dev/input/event*` and virtio keyboard detected; libinput/desktop input not tested until M2 |
| Graphics | DRM/KMS + Mesa + Wayland (Sway) | Unknown | compositor and rendering |
| NVMe/SATA | Upstream Linux drivers | Unknown | named device tests |
| Intel/AMD GPU | Upstream driver + Mesa | Unknown | named GPU, acceleration/stability |
| Wi-Fi | Upstream driver/firmware | Unknown | named chipset tests |
| Audio | PipeWire + upstream drivers | Unknown | playback/capture |

## 2. Platform APIs
| Capability | Consumer | Nexus status | Test |
|---|---|---|---|
| process spawn/wait/signals | IDE, agents | Unknown | lifecycle/exit |
| glibc, pthreads, dynamic linking | Node/native modules | Unknown | runtime tests |
| mmap/mprotect/event polling | Chromium/Node | Unknown | API tests |
| filesystem watcher | IDE/tooling | Unknown | create/rename/delete/overflow |
| PTY | IDE terminal | Unknown | resize/signals/Unicode |
| TCP/UDP/DNS/TLS | IDE/providers | Partial | M1 smoke: DHCP, DNS lookup, HTTPS client to deb.debian.org; full socket/certificate suite pending |
| Wayland clipboard/notifications | Desktop/IDE | Unknown | cross-app tests |
| secret storage | IDE/providers | Unknown | access-control tests |
| cgroups v2/namespaces/seccomp | agents | Unknown | resource and negative tests |

## 3. IDE compatibility
| Component | v1 goal | Nexus status | Evidence |
|---|---|---|---|
| Code - OSS workbench | Preserve | Unknown | launch and UI tests |
| Chromium renderer | Preserve | Unknown | renderer/graphics test |
| Electron main process | Preserve | Unknown | lifecycle test |
| Node.js runtime | Required | Unknown | Node test suite |
| Local extension host | Required | Unknown | activation/API tests |
| Native Node modules | Declared set | Unknown | per-module build/test |
| Terminal / Git / debugging | Required | Unknown | end-to-end tests |
| Language servers | Declared set | Unknown | LSP tests |
| Marketplace | Separate review | Unknown | legal/API review |

## 4. Agent and model
| Capability | Goal | Nexus status | Evidence |
|---|---|---|---|
| adapter lifecycle | Required | Unknown | start/stop/cancel |
| workflow DAG | Required | Unknown | ordering/cycle tests |
| workspace isolation | Required | Unknown | negative access tests |
| resource limits | Required | Unknown | CPU/RAM/time enforcement |
| local model runtime | Optional | Unknown | runtime smoke test |
| remote provider | Optional | Unknown | TLS/auth/streaming |
| GPU inference | Hardware-dependent | Unknown | runtime/driver benchmark |

## 5. Updating this matrix

Record Nexus commit, upstream commit, VM/hardware configuration, test/log link, limitations, date and reviewer. Never use a global "Linux supported" or "VS Code supported" label when only one subcomponent has passed.

### M1 update (2026-12-24)

- Build: Debian 13.8 trixie snapshot `20261224T083628Z`, Linux `6.12.117+deb13-amd64`, systemd `257.13-1~deb13u1`, image sha256 `265509def211c910e9cc72347ddc019fce8e35416f045007b314b166897fde30` (fresh build).
- Environment: QEMU 8.2.2, OVMF 2024.02, `q35`, `accel=tcg`, 512 MiB RAM, 2 vCPU, virtio devices, user-mode network; no KVM or physical hardware.
- Tests: `tests/smoke/qemu_boot_test.py` PASS; probe, interactive serial login and `rescue.target` recovery verified. Evidence: `docs/evidence/m1/`. Limitations: see `docs/13-m1-bootable-base.md` (test root password, TCG timings, read-write test boots, recovery menu selection not automated, CI not yet run on GitHub).