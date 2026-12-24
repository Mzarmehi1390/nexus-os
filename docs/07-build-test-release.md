# 07 — Build, Test, CI, and Release Engineering

## 1. Build environment
Use a pinned Debian build container matching the target Debian Stable release. Build from pinned Linux LTS source/package revision and pinned Debian snapshots. Use upstream documented build processes; do not invent a replacement OS build system before the standard package/image tooling is proven.

Record host/container version, kernel source revision, Debian snapshot, GCC/binutils/Clang/LLVM versions, Rust toolchain, package manifest, build flags, environment, source hashes and generated image hash.

Required tools include Git/source verification, GCC/G++ and binutils, Clang/LLVM where required, pinned Rust stable, Python 3, CMake/Ninja/Meson/Make/pkg-config as required, QEMU/OVMF, image/partition tooling and signing utilities.

M1 build/test commands, host dependencies, release gate steps and CI details are documented in `docs/14-m1-hardening-and-release-gate.md` section 6. The scripts currently present (`scripts/build-rootfs.sh`, `scripts/build-image.sh`, `scripts/m1-gate.sh`) are the source of truth for the Base image build. M2 test/build design is in `docs/15-m2-implementation-spec.md`.

## 2. Repository layout policy
Keep Nexus integration, configs, tests and patches separate from upstream sources. Pin upstream dependencies as packages, submodules or reproducible source references. Do not vendor large upstream trees without a documented reason.

Target layout (M1 currently provides `config/base/`, `scripts/`, `tests/smoke/`, `tests/security/` and `.github/workflows/`; other paths are planned for M2+):
```
config/{base,desktop,developer}/
packages/nexus/
services/{nexus-core,agent-manager,orchestrator}/
desktop/
ide/vscode-patches/
upstream/manifest.lock
tests/{smoke,compatibility,security,performance}/
scripts/
.github/workflows/
```

## 3. Test layers
**Static:** formatting, lint, dependency/license audit, unsafe Rust review, secret scan, shell lint and config validation.

**Unit:** IPC codecs, permission policy, scheduler state, package/profile metadata, DAG validation, model registry and resource accounting.

**Integration:** systemd services, IPC, filesystem, network/TLS, process execution, PTY, Wayland clients, package install/update/rollback.

**System:** UEFI boot in QEMU, recovery, desktop, IDE, extension host, Git, terminal, agent workflow and optional model-runtime smoke test.

**Performance:** image size, cold/warm boot, idle RAM, desktop/IDE RAM, CPU wakeups, frame pacing, workspace indexing, agent concurrency and model memory/inference.

Every benchmark records hardware/VM, commit, build profile, test data, warm/cold state and repetitions.

## 4. CI stages
1. Validate docs and repository structure.
2. Run formatting and static checks.
3. Build changed Rust services and packages.
4. Run unit tests.
5. Build minimal image from pinned inputs.
6. Boot image in QEMU/OVMF.
7. Run guest smoke tests.
8. Run compatibility/security tests for changed subsystems.
9. Publish artifacts only for successful pinned builds.

Do not download multi-gigabyte model weights in ordinary CI. Use deterministic small fixtures or separately gated integration jobs.

## 5. Release channels
Nightly (developer artifacts); Alpha (boot/core experiments); Beta (v1 feature-complete scope and upgrade tests); Stable (all gates, signed artifacts, recovery procedure and hardware matrix).

## 6. Release checklist
Pinned sources; reproducible build; license notices; image hash; package manifest; signature verification; clean install; upgrade; rollback/recovery; security review; known limitations; hardware matrix; benchmark report.