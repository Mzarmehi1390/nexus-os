# Nexus OS Engineering Roadmap

**Status:** Living roadmap  
**Related requirements:** [Product Requirements](PRODUCT_REQUIREMENTS.md)

This roadmap sequences delivery around working, testable software. Dates are intentionally omitted until the scope and hardware test environment are better understood.


## Foundation assembly phase — active strategic priority

**Goal:** Assemble a complete, supportable OS foundation from mature upstream components before treating Nexus-specific shell work as the primary product milestone.

This phase is broader than choosing a desktop environment. It evaluates the base distribution, kernel and firmware, graphics/display stack, desktop/session, system services, hardware integration, application and developer platform, package/update/recovery path, security model, and optional intelligence runtime as one coherent system.

- [x] Adopt the reuse-first, foundation-first engineering strategy in [ADR 0006](adr/0006-reuse-first-foundation-assembly.md).
- [x] Create the initial [foundation component inventory](FOUNDATION_COMPONENT_INVENTORY.md), mapping required capabilities to upstream candidates, existing prototypes, and explicit gaps.
- [ ] Compare complete base-platform candidates for lifecycle, package ecosystem, security updates, hardware support, installer, and recovery.
- [ ] Build isolated, reproducible Plasma and GNOME candidate profiles without contaminating the bootstrap image.
- [ ] Evaluate full desktop candidates (including Plasma and GNOME) alongside the modular labwc prototype; do not select by appearance or package size alone.
- [ ] Prototype an installable system path and validate an end-to-end candidate through boot, session, hardware, accessibility, developer workflows, update, rollback, and recovery.
- [ ] Record the selected foundation and rejected alternatives with measured evidence in an ADR.

**Exit gate:** A complete candidate OS—not merely a compositor or live-image package manifest—passes documented VM and representative hardware tests, has a maintainable update/recovery path, and has reviewed licensing/provenance.

The existing Milestone 0 live-build work is bootstrap infrastructure for this phase. Its completion does not mean the final Nexus foundation is complete. Nexus-specific differentiation and broad shell implementation should follow the foundation decision while the bootstrap remains available as a fallback.


## Milestone 0 — Build foundation (in progress)

**Goal:** A repeatable live-image build that can be validated in CI.

- [x] Establish Debian live-build configuration and amd64 ISO workflow.
- [x] Add package-list and shell/configuration validation.
- [x] Verify ISO metadata and SHA-256 checksum in CI.
- [x] Upload ISO and checksum as workflow artifacts.
- [ ] Boot the produced ISO in a disposable QEMU/KVM VM.
- [ ] Record boot, login, hardware emulation, and shutdown results.
- [ ] Add automated VM smoke tests where CI runner capabilities permit.

**Exit gate:** A CI-produced ISO boots to a usable live desktop in a documented VM configuration. CI build success alone does not satisfy this gate.

## Milestone 1 — Base OS and kernel profile

**Goal:** Establish a secure, maintainable Linux platform.

- Document supported hardware and target VM profile.
- Select and pin a maintained kernel line based on hardware coverage and support.
- Define kernel configuration and firmware policy.
- Add boot, device, suspend/resume, networking, storage, and recovery tests.
- Establish kernel update and fallback strategy.
- Benchmark candidate kernel configurations before considering Nexus-specific patches.

**Exit gate:** Supported hardware boots reliably, core devices work, security updates remain maintainable, and baseline performance data is published.

## Milestone 2 — Desktop platform prototype

**Goal:** Choose a desktop stack based on evidence, then implement the Nexus shell experience.

- Compare lightweight Wayland session candidates using the same VM and hardware.
- Measure idle memory/CPU, boot/login time, input responsiveness, multi-monitor behavior, and application compatibility.
- Prototype top bar, dock, launcher, workspaces, settings integration, and file-management workflows.
- Evaluate global-menu interoperability and fallback behavior.
- Test accessibility, scaling, keyboard navigation, and reduced motion.
- Select the compositor/toolkit only after the prototype report is reviewed.

**Exit gate:** A selected desktop candidate meets UX and resource criteria with repeatable measurements and a documented rationale.

## Milestone 3 — Developer workstation

**Goal:** Make Nexus productive for real software development.

- Curate a minimal developer base profile and optional language/toolchain profiles.
- Add documented workflows for Git, SSH, Python, Rust, C/C++, Java, JavaScript/TypeScript, and Go.
- Integrate container-based and project-scoped development environments.
- Test representative build, debug, and test workloads.
- Add system diagnostics useful to developers.
- Validate credential isolation and secret-handling practices.

**Exit gate:** A developer can clone, build, test, debug, and package representative projects without destabilizing the host OS.

## Milestone 4 — Nexus Intelligence

**Goal:** Deliver a local-first assistant that can converse and safely operate supported system functions.

1. Define assistant service, model adapter, tool broker, permission model, and UI boundaries.
2. Implement a deterministic action API for a small allowlist: launch app, query system status, and change a limited set of reversible user settings.
3. Add confirmations, audit events, cancellation, timeout, and error reporting.
4. Integrate one small local model as an optional backend; benchmark quantized variants.
5. Add on-demand model loading, inactivity unload, model storage controls, and explicit disable.
6. Add broader actions only after permission and reliability tests pass.
7. Evaluate voice input/output as a separate optional feature.

**Exit gate:** The assistant works offline for supported tasks, cannot bypass authorization, has bounded resource use, and can be fully disabled without affecting OS functionality.

## Milestone 5 — Security, updates, and recovery

**Goal:** Turn the prototype into a maintainable operating system.

- Harden service permissions and application isolation.
- Establish signed update and package verification policy.
- Implement tested rollback/recovery.
- Audit privileged system APIs and assistant tool permissions.
- Add threat modeling and security regression tests.
- Document incident reporting and supported update lifecycle.

**Exit gate:** Update, rollback, recovery, privilege boundaries, and security regression tests pass on supported configurations.

## Milestone 6 — Release candidate and hardware validation

**Goal:** Demonstrate product quality on real hardware.

- Test the defined laptop/desktop hardware matrix.
- Run long-duration stability and suspend/resume tests.
- Validate accessibility and localization.
- Publish resource, latency, battery, and developer-workload benchmarks.
- Verify installation, update, rollback, and recovery paths.
- Complete documentation and known-issues review.

**Exit gate:** No unresolved release-blocking defects; all published claims are backed by repeatable test results.

## Cross-cutting engineering rules

- Keep the main branch protected by review and CI; develop on focused feature branches.
- Keep the current bootable-image path working while replacing temporary components.
- Do not merge a draft pull request or change repository visibility without owner approval.
- Prefer small commits with explicit validation.
- Do not add a heavyweight dependency to the base image without a measured product need.
- Record architecture decisions in ADRs and revisit them when evidence changes.
- Every performance optimization must include before/after measurements and a regression check.
