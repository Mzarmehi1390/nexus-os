# ADR 0006: Reuse-first OS foundation assembly

- **Status:** Accepted engineering strategy; platform selections remain open
- **Date:** 2026-12-05
- **Scope:** Product foundation, upstream component reuse, and candidate selection before Nexus-specific differentiation

## Context

Nexus is intended to become a complete, competitive desktop operating system, not a cosmetic respin of a Linux distribution. Building a kernel, graphics stack, desktop environment, system services, developer toolchains, and local AI runtime from scratch would duplicate years of mature upstream engineering and create an unreasonable maintenance burden.

The current repository is an early bootstrap: Debian live-build, an XFCE temporary image, and an isolated labwc candidate. These are useful build and evaluation assets, but they are not the product foundation and must not be described as a completed desktop OS.

The engineering sequence must therefore prioritize assembling a complete foundation from maintained upstream projects, validating the assembled system, and then adding Nexus-owned integration and product differentiation.

## Decision

Adopt a **reuse-first, foundation-first** development strategy.

1. Prefer maintained, mature upstream components over new implementations when they satisfy product, security, licensing, accessibility, and maintenance requirements.
2. Assemble and validate a coherent end-to-end OS foundation before spending substantial effort on Nexus-only visual polish or replacing working upstream functionality.
3. Keep the kernel on a maintained upstream distribution line. Do not fork or patch it without a demonstrated hardware, security, or performance requirement and reproducible evidence.
4. Treat the desktop environment as one part of the foundation, not as the whole OS. Evaluate the base distribution, kernel, firmware, graphics/display stack, desktop/session, system services, package/update/recovery path, installer, hardware support, developer environment, and optional intelligence runtime as one product.
5. Build Nexus-owned integration where it creates real product value: consistent settings and policy, permission boundaries, lifecycle coordination, update/recovery integration, coherent UX, and supported APIs. Do not rewrite upstream components merely to make them carry a Nexus name.
6. Preserve upstream licenses, copyright notices, source provenance, trademarks, and required attribution. Maintain a component inventory and SBOM as the assembled foundation grows.
7. Keep optional intelligence outside the boot, login, and essential system-operation critical path. Essential OS functions must work with models and network access disabled.
8. Keep the current XFCE bootstrap available until a replacement foundation has passed the same or stronger boot, recovery, and hardware gates.

## Current baseline and evidence

The repository currently targets Debian 13 (Trixie), amd64, and the Debian live-build toolchain. This is a working bootstrap choice, not yet a final product-platform decision.

The Debian 13 release notes identify GNOME 48, KDE Plasma 6.3, LXQt 2.1, and Xfce 4.20 among the shipped desktop environments. Debian's current package archive exposes Plasma 6.3.6 components in Trixie. The Trixie amd64 kernel metapackage currently resolves to the maintained 6.12 series; Trixie Backports exposes a newer 7.3 series, which must be evaluated separately rather than silently mixed into the stable baseline.

References:
- [Debian 13 release announcement](https://www.debian.org/News/2025/20250809)
- [Debian 13 release notes: Plasma 6](https://www.debian.org/releases/trixie/release-notes.en.html)
- [Debian Trixie Plasma packages](https://packages.debian.org/trixie/kde/)
- [Debian Trixie amd64 kernel package](https://packages.debian.org/trixie/linux-image-amd64)

These package and release facts establish that candidates exist in the suite; they do not establish that a candidate meets Nexus UX, performance, hardware, accessibility, or reliability requirements.

## Candidate evaluation scope

Evaluate complete, isolated candidate builds against the same Debian base and hardware profile where practical.

### Platform and lifecycle
- Debian stable versus any alternative base: release cadence, security support, package freshness, hardware enablement, installer, repository trust, and upgrade/rollback strategy.
- Kernel and firmware policy: supported hardware, signed packages, graphics, Wi-Fi, suspend/resume, power management, and update/fallback behavior.
- Graphics and display: Wayland-first behavior, XWayland compatibility, GPU acceleration and fallback, portals, multi-monitor, fractional scaling, HDR where supported, and accessibility.

### Desktop candidates
- **KDE Plasma/KWin:** full-featured integrated desktop benchmark; evaluate a deliberately curated package set, not an assumed full-suite install.
- **GNOME/Mutter:** integrated desktop and accessibility benchmark; assess extension dependence and the amount of shell behavior that would require replacement.
- **COSMIC:** evaluate only after confirming supported packaging, release/maintenance maturity, licensing, hardware behavior, and a reproducible build path for the chosen base.
- **labwc + modular clients:** retain as a lean compositing/shell prototype and fallback experiment; do not mistake a compositor plus panel/launcher utilities for a complete product desktop.
- Other candidates may be added when evidence shows a meaningful advantage.

No desktop winner is selected by this ADR. The previous labwc prototype remains an experiment; KDE Plasma is a feature-completeness benchmark, not a predetermined choice.

### Complete product foundation
For each viable stack, inventory and test:
- Base OS, bootloader, init/service manager, kernel, firmware, graphics, audio, networking, Bluetooth, printing, storage, power, and device management.
- Login/session, shell, window management, panel/dock, launcher, notifications, clipboard, portals, file manager, settings, accessibility, input methods, localization, and multi-display behavior.
- Application packaging, repository policy, package transactions, updates, signatures, rollback, snapshots, rescue, reinstall, and recovery.
- Developer essentials and optional language/toolchain/container profiles without bloating the minimal base.
- Optional local intelligence runtime, model licensing/provenance, hardware fit, permissions, resource lifecycle, and a fully functional no-AI mode.

## Selection method

Do not choose by screenshots, popularity, package count, or compositor memory alone. Record evidence for every candidate across:

| Dimension | Required evidence |
|---|---|
| Product completeness | Working login-to-shutdown journey and coverage of required desktop/system workflows |
| Maintenance | Active upstream, release cadence, security response, Debian integration, upgrade path |
| Compatibility | GPU, Wi-Fi, audio, Bluetooth, suspend, multi-monitor, portals, XWayland, common applications |
| UX and accessibility | Keyboard-only operation, screen-reader support, scaling, RTL/input methods, reduced motion |
| Performance | Same-hardware idle RAM/PSS, CPU/wakeups, boot/login, launch/input latency, frame pacing, battery/thermal |
| Security | Privilege boundaries, sandboxing, signed updates, attack-surface review, recovery |
| Licensing/provenance | SPDX/license inventory, notices, trademark constraints, source reproducibility, SBOM |
| Integration cost | Amount of custom glue, duplicated services, long-term maintenance and divergence from upstream |
| Developer experience | Git/SSH, toolchains, containers, reproducible project environments, diagnostics |

Publish test conditions and raw measurements. Use repeated runs and compare equivalent installed capabilities; do not compare a bare compositor against a complete desktop and call the result decisive.

## Execution sequence

1. **Inventory:** map every required OS capability to an upstream component, current repository implementation, or explicit gap.
2. **Shortlist:** research candidate projects, package availability, maintenance, licenses, and integration constraints. Reject unsupported or unmaintained dependencies early.
3. **Isolated assembly:** create separate reproducible candidate profiles from the same base. Never contaminate the stable bootstrap package list with experiments.
4. **End-to-end validation:** build images and test boot, install/live session, login, networking, graphics, input, audio, power, applications, update, rollback, and recovery.
5. **Foundation decision:** record the selected complete stack and rejected alternatives in an ADR with measured evidence and known limitations.
6. **Nexus integration:** add the Nexus shell/identity, unified settings and policies, system integration, and optional intelligence in replaceable layers.
7. **Product hardening:** establish supported hardware, security audits, upgrade lifecycle, accessibility, localization, and repeatable performance baselines.

## Release gates

A candidate is not the Nexus foundation until it:
- Builds reproducibly from documented sources and pinned repositories.
- Boots and reaches a usable desktop in a VM and on representative physical hardware.
- Completes core hardware, accessibility, developer-workflow, and application-compatibility tests.
- Has a supportable signed update, rollback, and recovery story.
- Has a reviewed license/provenance inventory and no unexplained proprietary or unmaintained dependency.
- Meets published performance budgets based on repeatable measurements.
- Retains a functional fallback/recovery path.

CI package resolution or configuration validation alone is never sufficient evidence of a usable OS.

## Consequences

- The project may temporarily spend more effort on comparative prototypes and system assembly than on new Nexus-only features.
- The current XFCE and labwc work remains useful as bootstrap and candidate infrastructure, but neither is promoted to final product status by assumption.
- Some upstream components may initially remain visually recognizable. Nexus differentiation follows after the complete foundation works; branding must not falsify upstream origin or remove legal notices.
- Foundation choices remain revisable when new hardware, maintenance, licensing, or benchmark evidence warrants it.
