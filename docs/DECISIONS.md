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

## Proposed / under investigation

### NEXUS-0101 — Base system
- **Status:** Under Investigation
- **Candidates:** NixOS and other suitable Linux foundations.
- **Required evaluation:** Reproducible builds, package/update model, hardware support, security, maintainability, installer path, and suitability for a custom desktop product.

### NEXUS-0102 — Systems languages
- **Status:** Proposed
- **Candidates:** Rust and C.
- **Required evaluation:** Component-specific suitability, FFI boundaries, ecosystem maturity, safety, and maintainability.

### NEXUS-0103 — Display and compositor stack
- **Status:** Under Investigation
- **Candidates:** Wayland and a Smithay-based or alternative compositor.
- **Required evaluation:** GPU/driver compatibility, accessibility, multi-monitor behavior, input, color management, performance, and maintenance cost.

### NEXUS-0104 — Package and application distribution
- **Status:** Under Investigation
- **Candidates:** Nix and Flatpak, with other options evaluated as needed.
- **Required evaluation:** Atomicity, rollback, sandboxing, developer ergonomics, integration, and update security.

### NEXUS-0105 — AI model/runtime
- **Status:** Under Investigation
- **Candidates:** Existing open-weight models, including DeepSeek; local inference runtimes to be evaluated.
- **Required evaluation:** License, quality, hardware requirements, privacy, offline operation, load/unload behavior, and resource isolation.

---
Do not treat proposed or under-investigation entries as approved implementation requirements.
