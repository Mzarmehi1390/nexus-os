# ADR-0001: Redox as the Initial OS Base Candidate

- **Status:** Proposed — requires feasibility evidence.
- **Date:** 2026-12-24

## Context

Nexus needs an independent, lightweight OS foundation with a microkernel architecture, user-space services, a Rust-friendly development environment, and an existing boot/filesystem/driver ecosystem.

Writing a kernel, scheduler, filesystem, network stack, graphics stack, and hardware drivers from scratch would consume substantial effort before Nexus-specific value is delivered.

## Options

1. Build a new microkernel and all services from scratch.
2. Fork Redox OS.
3. Build on seL4 and assemble the user-space OS.
4. Use a Linux kernel with a minimal user space.

## Decision

Select Redox as the **initial candidate**, not as an unconditional final commitment.

Reasons:
- independent microkernel OS,
- Rust implementation,
- existing user-space drivers/services,
- filesystem, display stack, C library, package/build ecosystem,
- QEMU path suitable for early reproducibility.

## Consequences

Positive:
- avoids starting from a blank kernel,
- provides a real OS to boot and measure,
- allows Nexus effort to focus on platform integration and product-specific services.

Negative/risks:
- not fully POSIX/Linux compatible,
- hardware support varies,
- driver stack and graphics maturity must be checked,
- Chromium/Electron and Node.js support is unproven,
- maintaining a fork creates upstream merge cost.

## Required evidence

Before accepting this ADR:
- build and boot a pinned upstream revision in QEMU/OVMF,
- document storage/network/display/input support,
- compile and run libc/thread/mmap/socket/process probes,
- assess dynamic linking and native modules,
- produce a Chromium/Electron/Node feasibility report,
- compare actual resource measurements against the Nexus goals.

## Revisit conditions

Revisit if a critical IDE dependency cannot be supported with a maintainable amount of work, or if Redox lacks a required security/graphics/storage capability. Alternatives must be compared using the same acceptance tests.
