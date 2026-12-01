# Nexus OS — Decision Register

This register tracks decisions that materially affect product scope, architecture, security, and engineering policy.

Statuses:
- **Approved** — explicitly selected.
- **Proposed** — suggested but not accepted.
- **Under Investigation** — requires evidence or a prototype.
- **Rejected** — evaluated and not selected.
- **Superseded** — replaced by a later decision.

## Approved decisions

### NEXUS-0001 — Project identity
- **Status:** Approved
- **Decision:** The project name is Nexus OS and the repository is `Mzarmehi1390/nexus-os`.
- **Rationale:** User-selected project identity.
- **Notes:** Trademark and domain availability have not been verified.

### NEXUS-0002 — Private repository
- **Status:** Approved
- **Decision:** The GitHub repository remains private.
- **Rationale:** User explicitly requested private visibility.

### NEXUS-0003 — Git object hash algorithm
- **Status:** Approved
- **Decision:** SHA-256 was selected during repository creation.
- **Rationale:** Selected for this new repository.
- **Notes:** Do not assume every third-party Git tool or hosting integration supports SHA-256 repositories equally; verify compatibility before adopting tooling.

### NEXUS-0004 — Hybrid Linux-based architecture
- **Status:** Approved
- **Decision:** Retain the Linux kernel and build a differentiated system/user-space platform above it.
- **Rationale:** Balance hardware compatibility and mature kernel capabilities with product-level innovation.

### NEXUS-0005 — Controlled autonomous AI development
- **Status:** Approved
- **Decision:** AI contributors may independently perform normal engineering work, while fundamental, high-risk, irreversible, publication, access, licensing, and spending decisions require user approval.
- **Rationale:** Enable substantial development autonomy without surrendering project governance.

### NEXUS-0006 — Optional AI subsystem
- **Status:** Approved
- **Decision:** AI assistance is optional; the operating system must remain fully usable with AI disabled.
- **Rationale:** User control, privacy, resource efficiency, and resilience.

### NEXUS-0007 — Documentation/context branch purpose
- **Status:** Approved
- **Decision:** The `docs/master-project-context-v0.1.0` branch is reserved for project context, product requirements, AI-contributor guidance, architecture/product documentation, decisions, and roadmap maintenance. Operating-system implementation code belongs on separate implementation branches.
- **Rationale:** Keep the AI's project instructions and product/engineering reference material coherent and separate from implementation work.
- **Governance:** Do not merge this branch into `main` without explicit user approval. Documentation changes on this branch do not authorize changes to repository visibility, access, licensing, or release policy.

## Proposed / under investigation

### NEXUS-0101 — Base system
- **Status:** Under Investigation
- **Candidates:** NixOS; Fedora Atomic family; Debian Stable; Ubuntu LTS or another suitable Linux foundation if evidence justifies it.
- **Required evaluation:** Reproducible builds, declarative configuration, transactional updates/rollback, package/update model, hardware support, security, lifecycle, maintainability, installer path, and suitability for a custom desktop product. A preliminary evidence snapshot exists in `docs/TECHNOLOGY_EVALUATION.md`; no candidate has been built or benchmarked by Nexus.

### NEXUS-0102 — Systems languages
- **Status:** Proposed
- **Candidates:** Rust and C.
- **Required evaluation:** Component-specific suitability, FFI boundaries, ecosystem maturity, safety, and maintainability.

### NEXUS-0103 — Display and compositor stack
- **Status:** Under Investigation
- **Candidates:** Wayland protocol; KWin, Mutter, and Smithay-based compositor prototype; other maintained alternatives if justified.
- **Required evaluation:** GPU/driver compatibility, accessibility, multi-monitor behavior, input, color management, performance, maintenance cost, and the difference between integrating an existing compositor and owning a custom compositor. See `docs/TECHNOLOGY_EVALUATION.md`.

### NEXUS-0104 — Package and application distribution
- **Status:** Under Investigation
- **Candidates:** Nix and Flatpak, with other options evaluated as needed.
- **Required evaluation:** Atomicity, rollback, sandboxing, developer ergonomics, integration, and update security.

### NEXUS-0105 — AI model/runtime
- **Status:** Under Investigation
- **Candidates:** Existing open-weight models, including DeepSeek; local inference runtimes to be evaluated.
- **Required evaluation:** License, quality, hardware requirements, privacy, offline operation, load/unload behavior, and resource isolation.


### NEXUS-0106 — IPC and privileged-operation authorization
- **Status:** Under Investigation
- **Candidates:** D-Bus for desktop/system integration; polkit or an equivalent reviewed authority for privileged-operation authorization; Unix domain sockets for narrowly scoped private APIs; systemd socket activation where supported by the selected base.
- **Required evaluation:** Caller identity, service-side authorization, input validation, least privilege, activation/lifecycle, protocol compatibility, auditability, cancellation, and runtime overhead. AI requests must pass through the same authorization gateway as other untrusted clients.
- **Evidence:** Preliminary source review recorded in `docs/TECHNOLOGY_EVALUATION.md`; no Nexus prototype or security test has been run.

---
Do not treat proposed or under-investigation entries as approved implementation requirements.
