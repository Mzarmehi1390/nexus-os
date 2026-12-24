# Development Work Log

Append one entry per meaningful development session or milestone. Do not rewrite history; add a correction entry if an earlier report was wrong.

## 2026-12-24 — Documentation baseline

- Branch: `context/architecture-and-roadmap`
- Starting repository state: empty.
- Added project charter, architecture, platform/kernel requirements, VS Code porting plan, graphics/desktop plan, agent platform plan, storage/network/security plan, build/test/release plan, roadmap, development handoff, ADRs, compatibility matrix, platform API contracts, threat model, and dependency inventory.
- No OS code was implemented.
- No Redox build was run.
- No VS Code port was attempted.
- No performance measurements were taken.
- Redox remains a proposed initial base pending a feasibility spike.
- x86_64 UEFI is accepted as the first prototype target.
- VS Code capability preservation is an accepted product requirement.

## Entry template

### YYYY-MM-DD — Short title
- Branch:
- Base commit:
- Goal/milestone:
- Changes:
- Tests/commands:
- Results:
- Measurements:
- Known limitations:
- Risks:
- Next task:


## 2026-12-24 — Architecture decision correction

- The initial Redox candidate proposal was superseded by ADR-0004.
- Selected v1 foundation: upstream Linux LTS + Debian Stable Minimal + glibc + systemd.
- Updated core architecture, kernel prerequisites, VS Code strategy, graphics, security, build process, compatibility matrix and finite M0–M5 roadmap.
- This remains documentation-only work. No Linux image, kernel build, desktop, IDE or performance benchmark is claimed.
- Next bounded task: M1 bootable Linux base in QEMU/OVMF.
