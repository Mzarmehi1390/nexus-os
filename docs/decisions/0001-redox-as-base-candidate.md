# ADR-0001: Redox as Initial OS Base Candidate

- **Status:** Superseded by [ADR-0004](0004-linux-lts-debian-base.md).
- **Date:** 2026-12-24

## Historical context
Redox was initially considered because it is an independent Rust microkernel OS with user-space services and an existing driver, filesystem and build ecosystem.

## Superseding decision
Redox is not the selected Nexus v1 foundation. The v1 requirement to run the real VS Code desktop stack and broad developer tooling makes Linux ABI, drivers and application ecosystem the more practical foundation. See ADR-0004.

This ADR is retained only as decision history. It must not be used as current implementation guidance.