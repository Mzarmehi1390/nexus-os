# Nexus OS — System Architecture

**Document ID:** NEXUS-ARCH-001  
**Version:** 0.1.0  
**Status:** Proposed logical architecture — technology choices remain subject to evaluation  
**Last updated:** 2026-12-01

> This document defines subsystem boundaries, responsibilities, trust boundaries, and interaction contracts. It does not select a Linux distribution, compositor, init system, package manager, programming language, or AI runtime unless a choice is explicitly approved in `docs/DECISIONS.md`.

## 1. Architecture objectives

The Nexus OS architecture must:

1. Preserve the Linux kernel as the operating-system kernel foundation.
2. Separate hardware/kernel responsibilities from user-space platform services and desktop applications.
3. Keep the desktop usable when optional services, especially AI, are stopped or unavailable.
4. Minimize privileged code and isolate components that do not need elevated permissions.
5. Define stable interfaces between independently testable subsystems.
6. Permit replacing implementation technologies without changing unrelated product behavior.
7. Support reproducible builds, diagnosability, automated testing, and controlled updates.
8. Avoid unnecessary always-running daemons, duplicate services, and uncontrolled background activity.
9. Support a coherent desktop experience without requiring every application to use one toolkit.
10. Make failure containment, recovery, and safe degradation explicit.

## 2. Architectural principles

### 2.1 Layering with explicit contracts
Dependencies should generally point toward well-defined lower-level capabilities or stable interfaces. UI components must not directly manipulate kernel state or privileged resources. Cross-layer operations use documented service APIs.

### 2.2 Least privilege
A component receives only the permissions and resources required for its responsibility. Privileged operations are centralized behind narrow interfaces, validated inputs, authorization checks, and audit events.

### 2.3 Optionality and failure isolation
Optional capabilities must not become boot-critical dependencies. AI, advanced desktop effects, telemetry-like diagnostics, and curated developer profiles must be independently disableable where feasible.

### 2.4 Prefer upstream, customize selectively
Use maintained upstream components where they meet product requirements. Build Nexus-specific components only where integration, UX, security, or product differentiation justifies the maintenance cost.

### 2.5 Observable behavior
Subsystems expose health, version, logs, and failure state through documented mechanisms. Observability must not leak secrets or unnecessary personal data.

### 2.6 No implicit trust in natural language
AI output, user-supplied text, retrieved documents, and process output are data, not authority. All requested actions are independently validated by deterministic policy and permission layers.

## 3. Logical system map

The following is a conceptual map, not a final process topology. Some components may be implemented together or split into separate processes after security and performance evaluation.

```mermaid
flowchart TB
  U[User and Applications]
  subgraph UX[Desktop Experience Layer]
    SHELL[Desktop Shell]
    APPS[First-party and third-party Apps]
    SETTINGS[Settings and System Utilities]
  end
  subgraph PLATFORM[User-space Platform Services]
    SESSION[Session and Identity]
    DEVICE[Device and Hardware Services]
    NET[Network Management]
    STORAGE[Storage and Mount Management]
    UPDATE[Update and Software Management]
    NOTIFY[Notifications and Portals]
    IPC[IPC and Service Contracts]
  end
  subgraph TRUST[Security and Policy Boundary]
    AUTH[Authorization and Policy]
    PRIV[Privileged Operations Broker]
    AUDIT[Audit and Diagnostics]
  end
  subgraph AI[Optional AI Subsystem]
    ROUTER[Intent Router]
    DET[Deterministic Command Engine]
    REASON[Reasoning Engine]
    MODEL[Local or Optional Remote Model Runtime]
  end
  subgraph BASE[Base Operating System]
    USERSPACE[Core User-space and Init]
    KERNEL[Linux Kernel]
    HW[Hardware]
  end
  U --> SHELL
  U --> APPS
  U --> SETTINGS
  SHELL --> IPC
  APPS --> IPC
  SETTINGS --> IPC
  IPC --> SESSION
  IPC --> DEVICE
  IPC --> NET
  IPC --> STORAGE
  IPC --> UPDATE
  IPC --> NOTIFY
  ROUTER --> DET
  ROUTER --> REASON
  REASON --> MODEL
  DET --> AUTH
  REASON --> AUTH
  AUTH --> PRIV
  PRIV --> DEVICE
  PRIV --> NET
  PRIV --> STORAGE
  PRIV --> UPDATE
  PRIV --> AUDIT
  PLATFORM --> USERSPACE
  USERSPACE --> KERNEL
  KERNEL --> HW
```

The diagram is intentionally logical: actual IPC mechanisms, process boundaries, and service ownership are open design questions.

## 4. System layers and responsibilities

### 4.1 Hardware and kernel foundation

**Responsibilities**
- CPU scheduling, memory management, process isolation, filesystems, networking primitives, device drivers, graphics interfaces, and hardware security features exposed by Linux.
- Kernel configuration, module policy, and supported hardware enablement.
- Kernel/user-space ABI compatibility.

**Constraints**
- Do not fork or replace the Linux kernel without an explicit high-impact decision.
- Prefer upstream kernel features and maintained drivers.
- Keep out-of-tree kernel modules to a minimum and document their maintenance/security impact.
- Kernel configuration must be versioned and reproducible.

**Requirement links:** BOOT-001, BOOT-003, SEC-001, SYS-002.

### 4.2 Base operating-system layer

This layer provides the selected distribution/base image, init and service supervision, core user-space utilities, system configuration, package/update foundation, user/group primitives, and boot integration.

**Responsibilities**
- Build and assemble a coherent bootable system image.
- Start, supervise, and stop system services.
- Manage system configuration and system-level updates.
- Establish user identity and baseline filesystem layout.
- Provide package and trust infrastructure.

**Design questions**
- Image-based/immutable versus mutable base.
- Declarative configuration and rollback strategy.
- Init/service manager and service sandboxing.
- Package formats and third-party application integration.

These questions are evaluated in the technology decision process; no candidate is approved by this architecture document.

### 4.3 Platform service layer

Platform services expose reusable system capabilities to the shell and applications. Each service must have a single documented owner for its state and behavior.

Candidate service domains:

| Domain | Responsibility | Security expectation |
|---|---|---|
| Session and identity | Login session, user identity, session lifecycle | Authentication and session boundaries enforced |
| Device management | Device discovery and supported hardware actions | Privileged actions brokered; device access scoped |
| Network management | Connection state and configuration | Secrets protected; changes authorized |
| Storage management | Volumes, mounts, removable media | Mount and format operations permission-checked |
| Update management | Update discovery, verification, installation, rollback hooks | Signed/verified artifacts and recoverable operations |
| Application management | Installed app inventory and supported install/remove workflows | Package provenance and permission model visible |
| Notification service | Notification routing and user controls | App identity and notification permissions respected |
| Diagnostics | Logs, health, support bundles | Secret filtering and user consent for export |
| Power/session integration | Power state, suspend/resume coordination | Safe handling of unsaved work and device state |

A service should not be created solely to wrap a single function if an existing trusted system component already provides the capability adequately.

### 4.4 Desktop experience layer

This layer includes the compositor/display session, shell, launcher/search, panel/dock, workspace overview, notification UI, settings, file manager, terminal, and first-party desktop applications.

**Responsibilities**
- Present coherent navigation and interaction.
- Coordinate window/session UX.
- Expose system settings through platform service interfaces.
- Respect accessibility, localization, display scaling, and reduced-motion preferences.
- Degrade visual effects when unsupported or too costly.

**Constraints**
- UI processes should not hold broad administrative privileges.
- Shell crashes should not corrupt persistent system state.
- Applications should use supported portals/service APIs rather than bypassing policy.
- Avoid coupling all UI components to one implementation language or toolkit unless evaluation justifies it.

### 4.5 Developer environment layer

This is a user-facing collection of optional tools and workflows rather than a mandatory core-system dependency.

**Capabilities**
- Git and repository workflows.
- Editors/IDEs and language toolchains.
- Build, test, debug, and profiling tools.
- Containers and virtualization where supported.
- Reproducible project environments and development profiles.

**Constraints**
- Development dependencies should not unnecessarily enlarge or destabilize the base image.
- Build environments should be isolated and reproducible where practical.
- Privileged container and virtualization features require explicit security review.
- Toolchain versions and support status must be documented.

### 4.6 Defensive security environment

Security tooling should be delivered as curated, permission-aware workflows. It must distinguish local diagnostics, authorized assessment, and isolated lab activity.

**Constraints**
- Default to safe, non-destructive diagnostics.
- Make target scope and authorization explicit.
- Separate lab environments from host credentials and sensitive data.
- Do not provide an AI pathway that bypasses tool-level authorization.
- Keep audit and privacy expectations documented.

## 5. Optional AI subsystem architecture

AI is an optional user-space capability and must not be a dependency of boot, login, networking, file access, settings, or ordinary desktop use.

### 5.1 Components

1. **User interface:** receives requests and displays explanations, proposed actions, confirmations, and results.
2. **Intent router:** classifies a request as informational, deterministic, or reasoning-required.
3. **Deterministic command engine:** handles explicitly supported commands using typed parsers and fixed workflows; no LLM is required.
4. **Reasoning engine:** interprets complex requests and proposes structured plans. Its output is untrusted.
5. **Policy and authorization gateway:** validates action schemas, user permissions, target scope, risk class, and confirmation requirements.
6. **Execution adapters:** narrow interfaces to approved platform services; never a general unrestricted root shell.
7. **Model/runtime manager:** starts local inference on demand, applies resource limits, and stops/unloads it according to policy.
8. **Optional remote inference adapter:** disabled unless the user opts in; discloses data transfer and provider boundary.
9. **Audit and history manager:** stores only the information needed for user-visible history and security accountability, with retention/deletion controls.

### 5.2 Mandatory action pipeline

`Request → Intent validation → Policy evaluation → Permission check → Confirmation when required → Typed execution adapter → Result validation → Audit event`

- Informational responses do not automatically imply permission to act.
- Model-generated plans must be converted into a typed allowlisted action schema.
- The policy gateway must validate the user, operation, arguments, target, and current system state.
- Destructive, privileged, privacy-sensitive, or externally consequential actions require explicit confirmation.
- Confirmation must describe the actual effect, not a vague summary.
- The execution adapter returns structured results; the model cannot fabricate success.
- Cancellation and timeout behavior must be defined for long-running actions.

### 5.3 Lifecycle and resource behavior

- AI disabled: no AI daemon, model runtime, or background inference should be required for core operation.
- AI enabled but idle: avoid keeping large model weights resident without an explicit user preference.
- Request received: load the selected model/runtime only when required.
- Request completed: apply configurable idle timeout and unload policy.
- Resource limits: expose measurable CPU, memory, GPU/accelerator, and storage budgets where the platform supports them.
- Remote inference: never silently transmit local files, command output, logs, or personal data.

### 5.4 Failure behavior

If AI crashes, runs out of memory, loses model files, or cannot reach an optional remote provider:
- Core OS and desktop remain usable.
- In-progress actions are cancelled or reconciled safely.
- No action is reported as successful without an execution result.
- The user receives a clear error and recovery path.
- Audit data records the failure without logging secrets.

## 6. Inter-process communication and API contracts

The final IPC mechanism is not selected. Candidate mechanisms must be evaluated for security, compatibility, observability, performance, language interoperability, and service activation.

Any service API should define:
- Stable service and interface identity.
- Versioning and compatibility policy.
- Typed request and response schemas.
- Caller identity and authorization requirements.
- Timeout, cancellation, retry, and idempotency behavior.
- Error taxonomy and actionable error details.
- Data sensitivity and logging rules.
- Resource limits and abuse protection.

### 6.1 API design rules
- Prefer narrow domain-specific interfaces over generic command execution.
- Validate all inputs at the receiving boundary.
- Avoid passing arbitrary shell strings as service commands.
- Use idempotency keys or explicit transaction semantics for operations that may be retried.
- Make long-running tasks observable and cancellable.
- Never treat possession of a local socket address as sufficient authorization by itself.

## 7. Privilege and trust boundaries

### 7.1 Trust zones

| Zone | Examples | Default trust |
|---|---|---|
| User applications | Third-party apps, plugins, scripts | Untrusted |
| Desktop shell | Launcher, settings UI, file manager | User-level; no broad privilege |
| AI reasoning | Model and generated plans | Untrusted |
| Platform services | Network, storage, update services | Trusted only within defined service authority |
| Privileged broker | Narrow administrative operations | High trust; minimal API and code |
| Kernel | Linux kernel and drivers | Critical trust boundary |
| Remote providers | Optional inference/update infrastructure | External trust boundary |

### 7.2 Privileged operation requirements
- A privileged broker exposes a minimal set of typed operations.
- Each operation declares caller authorization, arguments, risk class, and audit policy.
- The broker must not accept arbitrary model-generated shell commands.
- User confirmation is not a replacement for authorization; both may be required.
- Privileged services should be sandboxed and have narrowly scoped filesystem, device, and network access.
- Fail closed when authorization or policy state is unavailable for a sensitive operation.

## 8. Data and state ownership

Each persistent data domain must have a declared owner and lifecycle.

| Data domain | Proposed owner | Required policy |
|---|---|---|
| System configuration | Base OS/configuration manager | Versioned, recoverable, access-controlled |
| User preferences | User/session settings service or selected desktop standard | Per-user, backed up where appropriate |
| Application data | Individual application | User ownership and documented backup behavior |
| Package/update metadata | Base/package/update system | Integrity verified |
| AI model files | AI model manager | Provenance, version, storage and removal controls |
| AI history | AI history manager | User-visible retention and deletion controls |
| Audit events | System audit/diagnostics subsystem | Restricted access, secret filtering, retention policy |
| Credentials/secrets | Dedicated secret/credential facilities | Never stored in plain logs or prompts by default |

Avoid duplicate sources of truth. If a capability is already owned by an established system service, Nexus components should integrate with it rather than maintain competing state.

## 9. Startup, shutdown, and dependency policy

- Define a minimal boot-critical service set.
- Optional services must be activated on demand or independently of critical boot where practical.
- Use dependency declarations rather than implicit startup ordering.
- Services must handle missing optional dependencies and report degraded state.
- Shutdown should provide bounded time for safe cleanup and cancellation.
- A failed noncritical service must not create an unbounded restart loop.
- Resource-heavy services must expose health and resource status.

## 10. Update and recovery architecture

The update design must be selected only after base-system evaluation. Regardless of implementation:

- Verify artifact integrity and authenticity before installation.
- Separate system update state from user data.
- Define behavior for interrupted downloads, interrupted installation, and failed boot.
- Provide a documented recovery path.
- Record the running system version and update provenance.
- Do not claim atomic updates or rollback until the chosen implementation demonstrates them.
- Protect against downgrade or replay where the update model requires it.

## 11. Performance architecture

Performance is a cross-cutting property, not a late visual polish task.

Measure at minimum:
- Cold and warm boot time.
- Idle and representative workload CPU/memory.
- Login-to-interactive desktop time.
- Application launch and file-manager operations.
- Input-to-visible-response latency.
- Frame-time distribution and dropped frames.
- Storage and network workload performance.
- Power consumption and suspend/resume where measurable.
- AI cold-start, warm inference, peak memory, and idle footprint separately from core OS.

Every measurement must record hardware, build revision, configuration, workload, repetitions, and method. Compare like-for-like builds. No numerical target is approved by this document.

## 12. Failure containment and recovery

For each service, specify:
- Failure modes and detection.
- Restart policy and backoff.
- What dependent features become unavailable.
- Whether user data may be at risk.
- How to inspect logs and collect diagnostics.
- How to recover or safely disable the service.

Critical failure classes include boot failure, display/session failure, storage failure, update failure, network failure, privilege broker failure, and optional AI failure. The system should fail safely and communicate the available recovery path.

## 13. Testing strategy by layer

| Layer | Minimum validation |
|---|---|
| Kernel/base image | Reproducible build, boot tests, configuration and artifact verification |
| Platform services | Unit tests, API contract tests, permission tests, failure/restart tests |
| Desktop shell | UI interaction tests, keyboard/accessibility checks, session lifecycle tests |
| Developer environment | Clean-environment sample builds, reproducibility checks, container isolation tests |
| Security workflows | Authorized lab tests, scope enforcement, isolation and audit checks |
| AI subsystem | Schema validation, policy bypass tests, confirmation tests, offline tests, resource/lifecycle tests |
| Updates/recovery | Integrity, interruption, rollback/recovery, and data-preservation tests |
| Integrated system | End-to-end smoke tests, hardware matrix, performance regression suite |

## 14. Architecture decisions still open

The following must be evaluated and recorded in `docs/DECISIONS.md` before implementation depends on them:

1. Base distribution and system-image model.
2. Init and service supervision.
3. Package manager, declarative configuration, and update/rollback mechanism.
4. Display protocol, compositor, shell process topology, and graphics stack.
5. Primary implementation languages and FFI policy.
6. IPC mechanism and service activation model.
7. Authentication, authorization, polkit or equivalent integration, and privileged broker design.
8. Application sandboxing and portals.
9. Filesystem layout, encryption defaults, and recovery strategy.
10. AI model format, inference runtime, hardware acceleration, and model lifecycle.
11. Logging, audit, crash reporting, and diagnostic privacy.
12. Initial hardware architecture and firmware support.

## 15. Architecture acceptance checklist

This architecture baseline is ready to guide prototype evaluation when:
- [ ] Every major subsystem has one clear responsibility and owner.
- [ ] Every cross-subsystem interaction has a documented interface or an explicit open question.
- [ ] Privileged operations and trust boundaries are mapped.
- [ ] Optional AI failure cannot block core OS operation.
- [ ] Data ownership and secret-handling rules are defined.
- [ ] Boot-critical and optional service dependencies are distinguished.
- [ ] Candidate technologies are compared against this architecture.
- [ ] High-risk assumptions have prototype or research evidence.
- [ ] Open decisions are recorded without being misrepresented as approved.

## 16. Related documents

- `docs/MASTER_PROJECT_CONTEXT.md`
- `docs/PRODUCT_REQUIREMENTS.md`
- `docs/AI_AGENT_OPERATING_MODEL.md`
- `docs/SECURITY_THREAT_MODEL.md` (planned)
- `docs/TECHNOLOGY_EVALUATION.md` (planned)
- `docs/DECISIONS.md`
- `docs/ROADMAP.md`
- `AGENTS.md`

---
**End of Nexus OS System Architecture v0.1.0.**
