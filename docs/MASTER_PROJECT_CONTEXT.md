# Nexus OS — Project Context

Nexus OS is an independent, professional desktop operating system built on the Linux kernel. This file is the single source of truth for understanding the product. Read it to understand what we are building; use the repository itself to discover how far implementation has progressed.

## Product vision

Build a complete, polished, dependable desktop OS—not simply a themed Linux distribution. Nexus should combine the compatibility and maturity of Linux with its own coherent desktop experience, strong developer environment, defensive system/security tools, and optional AI assistance.

The product should work for both everyday computer users and technical users. It should feel cohesive, responsive, easy to understand, and suitable for real daily use.

## What the product should provide

- A complete desktop environment with a shell, dock/launcher, window management, virtual desktops, file manager, search, settings, notifications, terminal, and essential system utilities.
- Reliable everyday computing: applications, files, networking, audio, displays, peripherals, user accounts, updates, installation, and recovery.
- A strong development environment for programming, Git, toolchains, builds, debugging, profiling, containers, and virtual machines.
- Defensive security and system-administration capabilities for diagnostics, monitoring, auditing, network analysis, sandboxing, and isolated labs.
- A distinctive, premium visual identity with smooth interactions and careful motion. macOS-level polish is a quality reference, not a request to copy its branding, assets, or proprietary implementation.
- Strong performance, stability, privacy, accessibility, and maintainability. These qualities must be demonstrated through real implementation and testing, not assumed or advertised without evidence.

## AI is optional

Nexus may include an integrated assistant for understanding the system, answering questions, helping with development, and carrying out approved tasks. AI must remain optional: the operating system must be fully usable when AI is disabled or unavailable.

Prefer existing suitable open-weight models over training a foundation model from scratch. Support local/offline use where practical; remote services must be optional and transparent. AI must never receive unrestricted system or administrator access. System actions require independent permission checks, and sensitive or destructive actions require explicit user confirmation.

## Foundational decisions

- Product name: **Nexus OS**.
- Repository: `Mzarmehi1390/nexus-os` (private).
- Foundation: **hybrid Linux-based OS**, retaining the Linux kernel and building the Nexus experience and platform around it.
- AI: optional, permission-controlled, and never required for normal OS operation.
- Development: autonomous progress is welcome within the approved product direction; do not change fundamental product decisions, publish the private repository, change its access, or take irreversible/high-impact actions without the owner's approval.

No specific Linux distribution, desktop compositor, programming language, package manager, UI toolkit, AI model, or inference runtime has been selected merely by being discussed. Choose technologies based on what best serves the product and the actual repository.

## Product quality

Build a real operating system incrementally. Prioritize working software over plans and paperwork. Preserve useful functionality, keep the system modular, and avoid unnecessary complexity. Measure performance on stated hardware and workloads. Treat security, reliability, usability, and maintainability as core requirements—not later polish.

## How to use this context

This file explains the product, not the current implementation. The live repository is the source of truth for code, architecture already implemented, build status, tests, and remaining work. Inspect it and continue from its actual state. Do not invent progress or turn this file into a running diary. Update this context only when the product vision or an owner-approved foundational decision changes.
