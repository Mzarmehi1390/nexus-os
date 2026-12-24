# ADR-0002: x86_64 UEFI as the First Target

- **Status:** Accepted for the first prototype.
- **Date:** 2026-12-24

## Context

Supporting several CPU architectures and firmware paths from the first commit multiplies boot, driver, compiler, graphics, and test complexity.

## Decision

The first target is x86_64 with UEFI. QEMU + OVMF is the canonical CI and developer test target. Physical hardware support is added only when a specific machine has a reproducible test record.

## Consequences

- Build scripts and artifacts target x86_64 first.
- Boot tests run in QEMU/OVMF.
- Additional architectures are deferred until the first target is stable.
- No claim is made that every x86_64 machine is supported.

## Revisit conditions

Revisit after a stable developer image exists and there is a concrete hardware or distribution requirement for another architecture.
