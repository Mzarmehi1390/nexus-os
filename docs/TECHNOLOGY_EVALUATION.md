# Nexus OS — Technology Evaluation Framework

**Document ID:** NEXUS-TECH-EVAL-001  
**Version:** 0.1.0  
**Status:** Evaluation framework and candidate register — no new technology decisions approved  
**Last updated:** 2026-12-01

> This document prevents technology choices from being made by popularity, novelty, or personal preference alone. Candidate entries are hypotheses to investigate, not endorsements or approved dependencies.

## 1. Purpose

Nexus OS must select a maintainable technology stack for a Linux-based desktop operating system. Foundational choices have long-term consequences for security, hardware compatibility, performance, contributor onboarding, release engineering, and maintenance cost.

This framework defines:
- Evaluation criteria and evidence standards.
- Candidate technologies and alternatives.
- Required prototypes and comparison tests.
- Decision gates and documentation expectations.
- Current unresolved choices.

## 2. Evaluation rules

1. Start from product requirements and architecture contracts, not from a preferred technology.
2. Compare at least two viable options for every foundational decision unless a clear constraint makes alternatives irrelevant.
3. Verify current project health, release activity, security practices, licensing, and compatibility from primary sources.
4. Distinguish upstream capability from Nexus-specific integration work.
5. Prefer a small proof of concept for high-risk choices.
6. Record negative findings and rejected candidates; do not erase decision history.
7. Do not select multiple overlapping frameworks without a clear ownership boundary.
8. Avoid custom infrastructure when a mature upstream solution meets requirements.
9. Re-evaluate when upstream maintenance, licensing, security, or hardware requirements materially change.
10. A decision is not approved until it is recorded in `docs/DECISIONS.md`.

## 3. Scoring model

Use a 1–5 score for each criterion:
- **1:** poor fit or major unresolved risk.
- **2:** weak fit; substantial mitigation or customization required.
- **3:** acceptable with known trade-offs.
- **4:** strong fit with manageable limitations.
- **5:** excellent fit supported by evidence.

Suggested weighting (adjust only with a documented rationale):

| Criterion | Weight |
|---|---:|
| Security architecture and maintenance response | 20% |
| Functional fit with Nexus architecture/PRD | 15% |
| Long-term maintenance and upstream health | 15% |
| Hardware and ecosystem compatibility | 15% |
| Performance and resource overhead | 10% |
| Build reproducibility and release engineering | 10% |
| License and redistribution compatibility | 5% |
| Integration complexity and contributor skills | 5% |
| Migration/replacement cost | 5% |

Weighted score is a decision aid, not an automatic decision. A candidate with an unacceptable security, license, or maintenance risk must be rejected regardless of total score.

For each score, attach:
- Evidence URL and access date.
- Tested version and environment where relevant.
- Assumptions and confidence (low/medium/high).
- Known risks and unresolved questions.
- Prototype or benchmark reference.

Do not assign numeric scores until evidence is collected. Do not invent benchmark results or upstream status.

## 4. Candidate evaluation register

### 4.1 Base operating system and system model

**Question:** Which base provides a maintainable, secure, reproducible system while allowing Nexus-specific integration?

Candidates to investigate:
- NixOS / Nix-based declarative system configuration.
- Fedora Atomic-family / image-based systems.
- Debian or Ubuntu base with a more conventional package/system model.
- Other maintained Linux distributions if requirements justify them.

Evaluate:
- Declarative configuration and reproducibility.
- Atomic or transactional update support and rollback behavior.
- Hardware enablement and firmware availability.
- Desktop integration and application packaging.
- Security update cadence and support lifecycle.
- Installer and recovery customization cost.
- Build infrastructure and image generation.
- Contributor learning curve and maintenance ownership.

Required prototype:
- Build a minimal image in a clean environment.
- Boot it in a VM and on declared target hardware when available.
- Apply an update, interrupt a controlled test update, and validate recovery behavior.
- Install/remove a third-party application through the intended distribution path.
- Measure idle resources and update/build duration.

**Current status:** Open. No base distribution selected.

### 4.2 Display protocol, compositor, and desktop shell

**Question:** Should Nexus integrate with an existing desktop/compositor or maintain a custom shell/compositor stack?

Candidates to investigate:
- Wayland as the display protocol direction, subject to client/hardware requirements.
- Existing compositors and desktop shells (for example, KDE Plasma/KWin, GNOME/Mutter, or wlroots-based environments).
- Smithay as a Rust framework for building Wayland compositors.
- Other maintained compositor frameworks where their current maturity and integration fit are demonstrated.

Evaluate:
- Protocol and client compatibility.
- GPU acceleration and graphics-driver coverage.
- Multi-monitor, fractional scaling, HDR, color management, input, accessibility, and screen capture behavior.
- Window management and shell customization flexibility.
- Security boundaries and protocol isolation.
- Stability, crash recovery, and upstream maintenance.
- Implementation complexity and long-term staffing.
- Ability to deliver Nexus UX without maintaining an entire graphics stack.

Required prototype:
- Launch representative Wayland clients.
- Test multi-monitor and scaling on the declared hardware.
- Test input, clipboard, screen sharing/recording portals, accessibility, and suspend/resume.
- Compare an existing desktop integration against a custom-shell/compositor proof of concept.
- Measure frame-time distribution and input-to-visible-response latency.

**Current status:** Open. Wayland and compositor candidates are under investigation, not approved by this document.

### 4.3 Systems programming languages

**Question:** Which languages should be used for system services, shell components, and low-level integration?

Candidates:
- Rust.
- C.
- C++ where required by mature upstream libraries/toolkits.
- Higher-level languages for non-privileged utilities and UI tooling where appropriate.

Evaluate:
- Memory-safety properties and unsafe-code boundaries.
- Kernel/userspace and C ABI integration.
- Library maturity and ecosystem support.
- Performance and resource profile.
- Build times, cross-compilation, packaging, and debugging.
- FFI complexity and long-term maintenance.
- Availability of contributors with relevant experience.

Required prototype:
- Implement one representative unprivileged service API in shortlisted languages.
- Compare binary size, startup, memory, testability, build complexity, and integration.
- For any privileged component, document memory-safety and attack-surface rationale.

**Current status:** Open. No universal language mandate selected.

### 4.4 IPC and service activation

**Question:** How should desktop applications and platform services communicate?

Candidates to investigate:
- D-Bus and existing Linux desktop service conventions.
- Unix domain sockets with typed protocols.
- gRPC or another RPC framework where cross-language contracts justify it.
- Existing system service APIs where they already satisfy the requirement.

Evaluate:
- Authentication of caller identity.
- Authorization integration.
- Service activation and lifecycle.
- Schema/version compatibility.
- Cancellation, timeout, retry, and idempotency semantics.
- Language interoperability and observability.
- Complexity and runtime overhead.

Required prototype:
- Define one read-only and one privileged sample API.
- Test caller identity, denial paths, version mismatch, cancellation, and malformed input.
- Compare complexity and compatibility across at least two viable mechanisms.

**Current status:** Open.

### 4.5 Package management, application distribution, and isolation

**Question:** How should the base OS, system packages, and third-party applications be managed?

Candidates:
- Base distribution's native package and image mechanisms.
- Flatpak for desktop application distribution and sandboxing.
- Nix-based package and environment management.
- OCI containers for development and service workloads.
- Other ecosystem-native approaches where justified.

Evaluate:
- Trust/provenance and signature verification.
- Permissions and sandbox enforcement.
- GPU, audio, portal, filesystem, and device integration.
- Updates, rollback, and cleanup.
- Storage duplication and disk footprint.
- Developer workflow and reproducibility.
- Compatibility with the selected base.

These technologies are not interchangeable. The evaluation must define which layer owns the base OS, desktop applications, development environments, and service containers.

**Current status:** Open.

### 4.6 Containers and virtualization

Candidates to investigate:
- Podman and OCI-compatible tooling.
- KVM/QEMU and libvirt ecosystem.
- Existing distro-integrated virtualization management.
- Lightweight sandbox mechanisms for untrusted workloads.

Evaluate:
- Host isolation and attack surface.
- User namespace and privilege model.
- Networking and storage behavior.
- GPU/device passthrough needs.
- Resource overhead and startup time.
- Desktop integration and lifecycle.
- Hardware/firmware requirements.

Required prototype:
- Run a non-privileged development container.
- Verify host filesystem/device boundaries.
- Create and operate a test VM where supported.
- Document privileged modes and their risks.

**Current status:** Open.

### 4.7 AI model and inference runtime

Candidates to investigate:
- Open-weight model families appropriate to supported hardware and licenses.
- Local inference runtimes with maintained CPU/GPU/accelerator backends.
- Optional remote inference providers behind a provider-neutral interface.

Evaluate:
- License and redistribution/use restrictions.
- Model provenance and integrity.
- Quality on representative OS/developer tasks.
- Tool-use reliability and structured-output adherence.
- Prompt-injection robustness (never assume immunity).
- RAM/VRAM, cold-start, tokens/second, latency, energy use.
- Quantization quality and supported accelerators.
- Runtime maintenance, security, and offline behavior.
- Privacy and data export semantics.

Required prototype:
- Create a fixed, versioned task evaluation set.
- Compare candidate models on task accuracy and unsafe-action refusal.
- Measure memory, cold-start, warm latency, throughput, and idle footprint.
- Test offline operation and explicit remote opt-in.
- Keep model reasoning separate from authorization and execution.

**Current status:** Open. No model family or runtime selected.

### 4.8 Graphics and UI toolkit

Candidates to investigate based on shell architecture:
- Qt.
- GTK.
- Rust UI frameworks where maturity and accessibility support are sufficient.
- Custom rendering only for clearly justified shell-specific components.

Evaluate:
- Wayland integration and graphics acceleration.
- Accessibility and localization.
- Theme consistency and design-system flexibility.
- Long-term maintenance and platform compatibility.
- Runtime footprint and rendering performance.
- Licensing and redistribution obligations.
- Interoperability with existing desktop applications.

**Current status:** Open.

### 4.9 Build, CI, and release engineering

Candidates to investigate:
- GitHub Actions for repository automation.
- Native build systems of the selected base and components.
- Nix or containerized build environments for reproducibility.
- SBOM, artifact signing, provenance, and vulnerability scanning tools.

Evaluate:
- Reproducibility and cache correctness.
- Secret isolation and signing-key custody.
- Build matrix and hardware/emulation test capability.
- Supply-chain provenance and dependency pinning.
- Maintenance cost and service availability.
- Whether critical release steps can be independently verified.

**Current status:** Open.

## 5. Cross-cutting hard gates

A candidate must not be approved if any of these remain unresolved:
- License is incompatible with intended distribution or obligations are unknown.
- Upstream is unmaintained or has no credible security response path.
- Required hardware or core product requirements are unsupported.
- It requires broad privilege where a narrower alternative exists.
- It prevents AI from being disabled or violates the AI trust boundary.
- It creates an unmanageable maintenance burden without a compelling product benefit.
- Critical performance or reliability claims are unsupported and the candidate cannot be prototyped.

## 6. Required evidence sources

Use primary sources first:
- Official project documentation and release notes.
- Official source repositories and issue/security advisories.
- License texts and redistribution guidance.
- Official compatibility/hardware support documentation.
- Reproducible prototype results produced by Nexus.
- Independent security advisories and reputable technical analysis as corroboration.

Record the exact version and access date. A search snippet alone is not sufficient evidence for a foundational decision.

## 7. Decision workflow

1. Identify the requirement and architecture boundary.
2. Define evaluation criteria and hard constraints.
3. Shortlist viable candidates.
4. Collect current primary-source evidence.
5. Build prototypes for high-risk integration assumptions.
6. Run comparable tests on the same hardware/workload.
7. Document trade-offs, costs, risks, and rejected alternatives.
8. Propose a decision with status clearly marked.
9. Obtain required user approval for high-impact choices.
10. Record the approved decision and rationale in `docs/DECISIONS.md`.
11. Update architecture and roadmap only after approval.

## 8. Evaluation record template

For each decision, create or update a record with:

- Decision ID and title.
- Requirement IDs affected.
- Options considered.
- Hard constraints and weighted criteria.
- Evidence URLs, versions, and access dates.
- Prototype/benchmark methodology and results.
- License and maintenance findings.
- Security and privacy implications.
- Migration/replacement cost.
- Recommendation and confidence.
- Approval status and approver.
- Review trigger/date.

## 9. Next evaluation order

Recommended sequence:
1. Initial hardware architecture and minimum target profile.
2. Base OS and system-image/update model.
3. Boot, init, and service supervision.
4. Display/compositor/shell strategy.
5. Privilege authorization and IPC.
6. Package/application distribution and sandboxing.
7. Languages and UI toolkit.
8. Build/release engineering.
9. AI model/runtime after core interfaces and hardware budgets are known.

This order reduces the risk of selecting UI or AI technology before hardware, base-system, and security constraints are understood.

## 10. Related documents

- `docs/ARCHITECTURE/SYSTEM_ARCHITECTURE.md`
- `docs/SECURITY_THREAT_MODEL.md`
- `docs/PRODUCT_REQUIREMENTS.md`
- `docs/DECISIONS.md`
- `docs/ROADMAP.md`
- `AGENTS.md`

---
**End of Nexus OS Technology Evaluation Framework v0.1.0.**


## 11. Evidence snapshot — 2026-12-01

This is a preliminary source review, not a final scoring exercise. Search snippets and project landing pages are useful for triage; approval still requires reviewing the relevant documentation, license, release/security history, and a Nexus prototype.

### 11.1 Base-system findings

| Candidate | Evidence observed | Initial implication | Remaining validation |
|---|---|---|---|
| NixOS | Official manual documents declarative system configuration, test/switch flows, and boot-generation rollback. | Strong candidate where reproducible declarative system state and rollback are central. | Installer customization, hardware enablement, binary cache trust, image build/release pipeline, contributor learning curve, desktop integration. |
| Fedora Atomic family | Fedora describes rpm-ostree-based desktop variants; deployment-oriented updates and rollback are documented. | Strong candidate for an image/deployment model and desktop-focused upstream ecosystem. | Custom image ownership, layered-package constraints, recovery/installer customization, lifecycle policy, integration with Nexus-specific services. |
| Debian Stable | Debian documents a five-year release lifecycle for stable releases (three years full support plus two years LTS); Debian 13 lists amd64 and arm64 among supported architectures. | Strong candidate where conservative package base and broad architecture coverage matter. | Transactional image/rollback design would need additional engineering; desktop freshness, custom installer, and update/recovery integration. |

Sources:
- NixOS manual: https://nixos.org/manual/nixos/stable/index.html
- Fedora Atomic Desktops project: https://fedoraproject.org/wiki/Changes/AtomicDesktops
- Debian release lifecycle: https://www.debian.org/releases/
- Debian 13 release information: https://www.debian.org/releases/stable/index.en.html

Preliminary conclusion: keep all three candidates open. NixOS currently aligns naturally with declarative configuration; Fedora Atomic aligns naturally with deployment-based desktop updates; Debian offers a conservative, broad-architecture base but would require Nexus to design more of its image/rollback layer. No candidate has yet been built or measured by Nexus.

### 11.2 Display/compositor findings

- Wayland is a protocol and architecture, not a ready-made desktop environment. The compositor owns important window-management and user-experience behavior; therefore, selecting Wayland does not by itself select the shell or compositor.
- Mutter is a mature compositor/display-server library used by GNOME Shell and includes window management, compositing, focus, workspace, keybinding, and monitor-configuration functionality.
- Smithay provides Rust building blocks for compositors; its own documentation explicitly says it is not a full compositor. Choosing it therefore means accepting responsibility for significant integration and product engineering.
- KWin remains a candidate for an existing-compositor integration prototype; do not assume it is easier or more suitable without testing the required shell customization boundaries.

Sources:
- Wayland architecture: https://wayland.freedesktop.org/docs/book/Architecture.html
- Wayland protocol model: https://wayland.freedesktop.org/docs/book/Protocol.html
- Mutter documentation: https://gnome.pages.gitlab.gnome.org/mutter/
- Smithay project and scope: https://github.com/Smithay/smithay

Preliminary conclusion: keep Wayland as the leading protocol direction for evaluation, but do not approve a custom compositor yet. Compare (A) an existing compositor with a Nexus shell against (B) a nested Smithay proof-of-concept. A custom compositor is a high-maintenance choice and must demonstrate a requirement that cannot reasonably be met by an existing compositor.

### 11.3 Required next prototypes

1. Build the same minimal bootable image using the leading base-system candidates in isolated, reproducible environments.
2. Boot each image in the same UEFI VM profile; record image size, build time, boot success, update behavior, rollback behavior, and idle resources.
3. On the first physical x86_64 reference device, test firmware, graphics, network, audio, input, suspend/resume, and recovery.
4. Launch representative Wayland clients in an existing-compositor environment; validate scaling, multi-monitor, clipboard, portals, screen capture, accessibility, and session recovery.
5. Build a minimal nested Smithay compositor experiment only after the existing-compositor baseline is working; compare engineering scope and frame-time/input latency under the same test conditions.

Do not turn this snapshot into weighted scores until versions, hardware, methods, and evidence are recorded. No benchmark has been run as part of this document update.


### 11.4 IPC, service activation, and authorization findings

Primary-source review indicates that these concerns should be treated as separate architectural layers rather than choosing one technology to do everything:

- **D-Bus** provides a standard Linux desktop/system message-bus model, authentication, message routing, service activation, and policy controls. Its API-design guidance distinguishes the system bus from a per-user session bus and warns that the session bus is generally not a privilege boundary.
- **polkit** is an authorization decision service for privileged mechanisms that receive requests from unprivileged subjects. It does not replace input validation or service-side authorization checks; the privileged mechanism must still treat the caller and all request parameters as untrusted.
- **systemd socket activation** can create/listen on sockets before a daemon starts and pass the sockets to it, allowing on-demand service startup and cleaner daemon lifecycle handling.
- **Unix domain sockets** remain a candidate for narrow private service APIs where a message bus would add unnecessary routing or API surface. Peer identity, access control, protocol versioning, and message validation must be explicitly designed.

Sources:
- D-Bus specification: https://dbus.freedesktop.org/doc/dbus-specification.html
- D-Bus API design and security guidance: https://dbus.freedesktop.org/doc/dbus-api-design.html
- polkit reference manual: https://polkit.pages.freedesktop.org/polkit/polkit.8.html
- polkit application best practices: https://www.freedesktop.org/software/polkit/docs/latest/polkit-apps.html
- systemd daemon/socket activation guidance: https://www.freedesktop.org/software/systemd/man/latest/daemon.html

**Preliminary architectural hypothesis (not approved):**
1. Use D-Bus as the default integration candidate for desktop/system services where Linux desktop interoperability and service activation are useful.
2. Use polkit or an equivalently reviewed authorization authority for specific privileged operations, with narrowly scoped actions and explicit user interaction where policy requires it.
3. Use Unix domain sockets for private, narrow, high-throughput or tightly scoped internal APIs when D-Bus is not a better fit.
4. Keep service authentication, authorization, input validation, and audit logging inside the service boundary. A successful IPC connection must never be treated as permission to perform every operation.
5. Keep AI tool execution behind the same policy gateway as other untrusted clients; AI must not gain a privileged bypass path.

Required prototype:
- Define one read-only service API and one privileged operation with a narrow typed request.
- Test caller identity, unauthorized caller denial, malformed/oversized messages, replay/idempotency behavior, timeout/cancellation, service restart, and audit events.
- Verify that authorization is checked by the privileged mechanism, not trusted to the client UI.
- Compare D-Bus plus polkit against a Unix-socket implementation for complexity, compatibility, observability, and resource overhead.
- Verify service activation and shutdown behavior on the selected base system.

No IPC prototype or security test has been executed by this documentation update.
