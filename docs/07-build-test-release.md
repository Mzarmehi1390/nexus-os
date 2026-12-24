# 07 — Build, Test, CI, and Release Engineering

## 1. Build host

The upstream Redox build system is the initial build path. Use the host/container environment documented by the pinned upstream revision. Do not invent a separate build system until the upstream one is understood.

Record:
- host OS and version,
- container engine/version,
- compiler and linker versions,
- Rust toolchain,
- Redox upstream commit,
- submodule revisions,
- package recipe revisions,
- build environment variables,
- generated image hash.

Build scripts must fail on missing dependencies rather than silently using host tools.

## 2. Repository layout policy

The repository is for Nexus-specific integration, configuration, documentation, tests, and patches. Large upstream source trees should be pinned as submodules or reproducible source dependencies unless the project has a documented reason to vendor them.

Proposed future layout:
```
.
├── README.md
├── docs/
│   ├── decisions/
│   ├── ide/
│   ├── platform/
│   └── development/
├── upstream/
│   └── redox.lock
├── config/
│   ├── base/
│   ├── desktop/
│   └── developer/
├── packages/
│   └── nexus/
├── services/
│   ├── nexus-core/
│   ├── agent-manager/
│   └── orchestrator/
├── ide/
│   └── vscode-patches/
├── tests/
│   ├── smoke/
│   ├── compatibility/
│   ├── security/
│   └── performance/
├── scripts/
└── .github/workflows/
```

This is a target layout, not a statement that these directories already exist.

## 3. Test layers

### Static checks
- formatting,
- linting,
- dependency/license audit,
- unsafe Rust review,
- secret scanning,
- shell script lint,
- configuration validation.

### Unit tests
- IPC protocol codecs,
- permission policy,
- scheduler state transitions,
- package metadata,
- workflow DAG validation,
- model registry,
- resource accounting.

### Integration tests
- service startup/shutdown,
- IPC reconnect,
- filesystem operations,
- network/TLS,
- process execution,
- terminal/PTY,
- graphics client,
- package install/update/rollback.

### System tests
- UEFI boot in QEMU,
- recovery mode,
- desktop launch,
- IDE launch,
- extension host,
- Git,
- terminal,
- agent workflow,
- model runtime smoke test.

### Performance tests
- idle RAM,
- cold/warm boot,
- service startup,
- desktop frame pacing,
- IDE startup and workspace load,
- file search/indexing,
- agent concurrency,
- model memory and inference throughput.

Every performance report records machine/VM configuration, commit, build profile, test data, warm/cold state, and repetitions.

## 4. CI stages

1. Validate docs and repository structure.
2. Run formatting and static checks.
3. Build changed Rust crates/services.
4. Run unit tests.
5. Build the minimal image.
6. Boot image in QEMU/OVMF.
7. Run smoke tests through serial/guest test harness.
8. Run compatibility tests for changed subsystems.
9. Publish artifacts only for successful, pinned builds.

Do not make CI depend on downloading multi-gigabyte model weights. Model tests use small deterministic fixtures or a separately gated integration job.

## 5. Release channels

- **Nightly:** developer artifacts, no stability promise.
- **Alpha:** boot and core service experiments.
- **Beta:** feature-complete target scope, known issue list, upgrade tests.
- **Stable:** all release gates met, signed artifacts, recovery procedure, published hardware matrix.

## 6. Release checklist

- source revision pinned,
- build reproducible,
- license notices included,
- image hash generated,
- package manifest generated,
- signature verification tested,
- clean install tested,
- upgrade tested,
- rollback/recovery tested,
- security review completed,
- known limitations published,
- hardware compatibility matrix updated,
- benchmark report attached.
