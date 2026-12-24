# 08 — Roadmap and Engineering Gates

Roadmap order is dependency-driven. Dates are intentionally not promised until the first baseline and team capacity are known.

## M0 — Repository and reproducibility
**Deliverables**
- architecture documentation,
- upstream revision policy,
- build environment documented,
- issue/PR templates,
- decision log,
- CI skeleton.

**Exit gate**
- a new contributor can reproduce the documented baseline build.

## M1 — Upstream baseline and feasibility lab
**Deliverables**
- pinned Redox revision,
- QEMU/OVMF boot image,
- serial logs,
- hardware/device inventory,
- baseline RAM and boot measurements,
- API compatibility probes.

**Exit gate**
- boot, storage, network, input, display, process, and filesystem behavior documented with test evidence.

## M2 — Nexus minimal base
**Deliverables**
- minimal package profile,
- service dependency manifest,
- boot/recovery flow,
- package manifest,
- resource measurement script.

**Exit gate**
- repeatable minimal boot with measured idle resource use and recovery path.

## M3 — Native platform API
**Deliverables**
- versioned IPC schemas,
- process/job API,
- filesystem and watcher API,
- terminal/PTY API,
- network/TLS API,
- permissions broker prototype.

**Exit gate**
- native sample app and integration tests use the APIs without direct upstream-specific calls.

## M4 — Graphics and desktop proof
**Deliverables**
- window surface prototype,
- compositor/window manager decision,
- shell prototype,
- input and text rendering,
- software rendering fallback.

**Exit gate**
- stable multi-window desktop in QEMU; performance recorded.

## M5 — IDE feasibility spike
**Deliverables**
- VS Code upstream commit pinned,
- dependency inventory,
- Node.js platform probe,
- Electron/Chromium probe,
- native module catalogue,
- extension host feasibility report.

**Exit gate**
- go/no-go decision with test evidence and cost estimate. No full IDE implementation is started before this report.

## M6 — Nexus IDE prototype
**Deliverables**
- minimal Code - OSS build,
- platform integration backend,
- editor/workbench launch,
- local extension host path,
- terminal and file access.

**Exit gate**
- defined IDE acceptance subset passes; all unsupported capabilities listed.

## M7 — Agent platform
**Deliverables**
- Agent Manager service,
- adapter contract,
- Orchestrator DAG engine,
- permission broker integration,
- Model Center provider interface.

**Exit gate**
- multiple isolated test agents execute a workflow with cancellation, limits, logs, and artifacts.

## M8 — Developer distribution
**Deliverables**
- Nexus Developer image,
- installer,
- package repositories,
- update/recovery flow,
- hardware support list,
- full test and benchmark report.

**Exit gate**
- clean install, upgrade, recovery, IDE compatibility, and security acceptance pass.

## Blocking principles

- M4 cannot claim hardware GPU acceleration without a tested driver.
- M6 cannot claim VS Code compatibility based on a screenshot or simple window launch.
- M7 cannot claim safe agent isolation unless the OS enforces the declared boundaries.
- M8 cannot be called stable while the IDE compatibility matrix has unreviewed critical failures.
