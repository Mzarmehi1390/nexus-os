# Nexus OS — Master Project Context
**Version:** 0.1.0  
**Status:** Foundation / pre-development  
**Authority:** Primary project reference  
**Repository:** `Mzarmehi1390/nexus-os` (private)  
**Development model:** Controlled autonomous development

## 1. Project identity

Nexus OS is an independent, AI-native, performance-oriented operating system intended primarily for professional software engineering, cybersecurity, systems administration, networking, and advanced computing. It is not merely a Linux distribution with a customized theme. Its differentiation is expected to come from a coherent desktop experience, purpose-built system services and integrations, a professional developer environment, security architecture, optional system-aware AI, and evidence-based performance engineering.

### Vision
Combine the hardware support and mature kernel ecosystem of Linux with a distinctive, polished desktop experience, powerful developer workflows, defensive security capabilities, and an optional intelligent assistant—while maintaining security, reliability, maintainability, and measurable resource efficiency.

### Product principles
1. Performance improvements must be measured; do not make unsupported claims.
2. Do not remove useful capabilities merely to reduce resource usage.
3. Prefer mature, maintained foundations over unnecessary reinvention.
4. Keep modules cohesive, interfaces explicit, and privileges minimal.
5. AI must be optional and must never be a dependency for essential OS functionality.
6. Secure defaults, user control, transparency, and reproducible engineering are mandatory.
7. Preserve a distinctive Nexus identity; do not copy proprietary assets or code from other operating systems.

## 2. AI contributor operating model

Detailed rules for task classification, approval boundaries, execution cycles, branch separation, multi-agent coordination, validation evidence, and completion reporting are maintained in `docs/AI_AGENT_OPERATING_MODEL.md`. All AI contributors must follow that operating model together with `AGENTS.md`.

## 3. Product requirements authority

The detailed product scope, prioritized functional/non-functional requirements, acceptance evidence, first-release scope proposal, risks, and unresolved product questions are maintained in `docs/PRODUCT_REQUIREMENTS.md`. Every implementation batch should identify the requirement IDs it addresses. The PRD is a draft product baseline; it does not override approved entries in `docs/DECISIONS.md`, and open questions must not be silently decided by an AI contributor.

## 4. Architecture, security, and technology evaluation

The logical subsystem boundaries and service contracts are defined in `docs/ARCHITECTURE/SYSTEM_ARCHITECTURE.md`. The initial defensive threat model is in `docs/SECURITY_THREAT_MODEL.md`. Foundational technology candidates must be evaluated using `docs/TECHNOLOGY_EVALUATION.md`; candidates remain unapproved until the decision register explicitly records approval. These documents complement, but do not supersede, approved decisions.

## 5. Audience and product scope

Primary audiences include software developers, systems programmers, application/platform engineers, cybersecurity learners and professionals, network engineers, DevOps/infrastructure engineers, and advanced Linux users. The system should also remain approachable for general desktop use.

Expected domains:
- General-purpose desktop computing.
- Software development, build, debugging, profiling, and toolchain management.
- System administration and networking.
- Defensive cybersecurity, auditing, and isolated security labs.
- Optional local or remote AI assistance under explicit user control.

## 6. Architectural direction

### Approved direction
Use a **hybrid Linux-based architecture**. Retain the Linux kernel as the foundation for process and memory management, scheduling, drivers, and hardware compatibility. Build or integrate differentiated user-space components above it.

### Candidate technologies — not yet approved
| Area | Candidates to evaluate |
|---|---|
| Base distribution/build foundation | NixOS or alternatives |
| Systems languages | Rust and C |
| Display protocol | Wayland |
| Compositor | Smithay-based implementation or alternatives |
| Configuration/package management | Nix and alternatives |
| Third-party desktop apps | Flatpak |
| Containers | Podman |
| Virtualization | KVM |

No candidate becomes mandatory until it has been evaluated for compatibility, security, licensing, maintenance health, hardware support, performance, and long-term sustainability. The project must not confuse a candidate with an approved architecture decision.

### Logical system layers
1. Linux kernel and hardware enablement.
2. Boot and system initialization.
3. Core system services and service lifecycle.
4. Storage and filesystem integration.
5. Networking.
6. Identity, permissions, and security policy.
7. Package, configuration, and update management.
8. Display server, compositor, and window management.
9. Desktop shell and system applications.
10. Developer ecosystem.
11. Optional AI integration.
12. User applications.

Each layer must have documented responsibilities, APIs, dependency boundaries, privilege requirements, and failure behavior.

## 7. Desktop environment and UX

The intended quality bar is a polished, consistent, responsive desktop with interaction quality comparable to leading commercial desktop environments. This is a quality target, not permission to copy proprietary implementation or visual assets.

Expected components:
- Global menu bar and system status area.
- Dock and application launcher.
- File manager.
- Global search and actionable system search.
- Window overview and virtual desktops.
- Control Center and Notification Center.
- System Settings.
- Integrated terminal.
- Consistent window, keyboard shortcut, and application behavior.

Rendering principles:
- GPU acceleration where beneficial.
- Efficient damage tracking and frame scheduling.
- Avoid unnecessary redraws and background animation.
- Adaptive animation and reduced-motion support.
- Carefully budget blur, transparency, and other visual effects.
- Maintain readability, accessibility, and predictable behavior across light/dark themes.

## 8. Optional AI system

### Product behavior
The assistant may support text and optional voice interaction. Intended tasks include launching applications, changing permitted settings, reporting resource usage, explaining system state, helping diagnose builds, searching documentation, and assisting with multi-step development workflows.

### Two execution layers
**Deterministic Command Engine:** handles clear, predefined system actions without requiring an LLM.

**AI Reasoning Engine:** handles ambiguous requests, multi-step planning, contextual explanations, and complex assistance.

### Model strategy
Evaluate suitable existing open-weight models before considering foundational model training. DeepSeek is one candidate, not a locked choice. Evaluate model license, hardware requirements, RAM/VRAM usage, latency, quality, quantization, offline operation, and runtime lifecycle.

### Resource and privacy requirements
- AI can be completely disabled.
- When disabled, no model or inference runtime should remain active unnecessarily.
- Load models on demand; unload them after a configurable idle period where practical.
- Support local inference without mandatory internet access.
- Make remote inference explicitly optional.
- Expose model selection and resource budgets.
- Make history retention and deletion user-controllable.

### Permission boundary
Models must not receive unrestricted operating-system access. All actions pass through a narrow, typed System API and Permission/Action Gateway:

`Request → Intent validation → Policy evaluation → Permission check → Confirmation when required → Execution → Audit event`

Validate action parameters independently of model output. Require explicit confirmation for sensitive, destructive, privileged, or externally consequential actions. Provide an auditable record while respecting user privacy.

## 9. Security architecture

Security is a foundational property. Apply least privilege, secure defaults, isolation, explicit permission boundaries, secure update design, dependency verification, reproducible builds, appropriate encryption, auditability, and defense in depth.

The security environment is focused on legitimate defensive work:
- Network diagnostics and traffic analysis.
- System monitoring and log analysis.
- Security auditing and vulnerability assessment.
- Sandboxing and isolated virtual laboratories.
- Security policy and permission management.

Security tools must operate within clear authorization and isolation boundaries. Threat modeling and security requirements must be written before sensitive subsystems are implemented.

## 10. Performance engineering

Establish baselines before optimization. Measure, as applicable:
- Boot and shutdown time.
- Idle and workload CPU use.
- Memory footprint and memory pressure.
- Application launch latency.
- Desktop input-to-photon and frame-time behavior.
- Storage and network performance.
- Power use on supported hardware.
- Background service overhead.

Every benchmark must record hardware, software revision, configuration, workload, methodology, repetitions, and results. Compare like-for-like conditions. Track regressions. Do not publish numerical targets until supported hardware classes and baseline measurements are defined.

## 11. Developer ecosystem

Plan for a professional, integrated environment covering:
- Terminal and shell integration.
- Git and repository workflows.
- Compilers, SDKs, build systems, and toolchain management.
- Debuggers and profilers.
- Containers and virtual machines.
- Network diagnostics.
- IDE/editor integration.
- Isolated and reproducible development environments.
- Searchable documentation.

Prioritize workflows based on validated user requirements and implementation feasibility. Do not assume every tool must be preinstalled in the base image.

## 12. Controlled autonomous development

### Authorized work
Within repository permissions and available execution infrastructure, an AI agent may inspect the codebase, research options, plan work, implement features, refactor, write tests, run builds and static analysis, diagnose failures, update documentation, review diffs, and prepare commits or pull requests.

Agents must make coherent, meaningful batches of progress rather than artificial one-line iterations. They must not claim work was executed when it was only proposed.

### Approval required
Obtain explicit approval before:
- Replacing the Linux kernel foundation or changing the fundamental architecture.
- Removing established product capabilities.
- Accepting major security trade-offs.
- Changing licensing or publication strategy.
- Publishing private source or changing repository visibility/access.
- Performing destructive or irreversible actions outside an explicitly approved scope.
- Spending money or enabling paid services.
- Making major release or ownership decisions.

### Engineering cycle
1. Inspect current repository state and instructions.
2. Identify the problem and acceptance criteria.
3. Research when needed and distinguish facts from assumptions.
4. Plan a coherent implementation batch.
5. Implement and add/update tests.
6. Run relevant validation.
7. Inspect the complete diff for correctness and unintended changes.
8. Document outcomes, limitations, and decisions.
9. Commit or prepare a PR according to repository policy.
10. Update project status and decision records.

Parallel agents may be used only when the environment actually supports them. Assign explicit file/module ownership and integration responsibilities. Never imply that background agents are running unless execution confirms it.

## 13. Quality gates and definition of done

Production-bound changes should include appropriate formatting, static analysis, unit/integration/system tests, security checks, dependency review, and performance tests where relevant.

A feature is not complete because code exists. Completion requires:
- Requirements and acceptance criteria.
- Implementation.
- Relevant automated tests.
- Applicable checks executed with results recorded.
- Security and performance implications reviewed.
- Documentation updated.
- Known limitations recorded.

If a check cannot run, mark it as not run or blocked. Never report it as passing.

## 14. Preliminary roadmap

These are planning phases, not release-date commitments:
0. Project foundation, documentation, decisions, CI.
1. Base Linux foundation, reproducible build environment, boot, core services, hardware enablement.
2. Display stack, compositor, desktop shell, core desktop applications.
3. Developer ecosystem and toolchains.
4. Security services, permissions, isolation, defensive tooling.
5. Command Engine, AI Engine, Permission Gateway, model lifecycle.
6. Benchmarking, optimization, compatibility, security and reliability stabilization.
7. Installer, update mechanism, release channels, documentation, release validation.

Dependencies and sequencing must be refined after technical research and a working build prototype.

## 15. Decision management

Record every significant decision with: ID, date, status, context, problem, alternatives, evaluation criteria, selected option, rationale, consequences, and reversibility.

Statuses: Proposed, Under Investigation, Approved, Rejected, Superseded.

An AI agent must never silently promote a proposal into an approved decision.

## 16. Source of truth and conflict resolution

The private GitHub repository is the primary source of truth for approved documentation, implementation, and engineering decisions.

When instructions conflict, use:
1. Explicitly approved decision records.
2. This Master Project Context and approved specialized specifications.
3. Current implementation and automated tests as evidence of actual behavior.
4. Current plans and proposals.
5. Historical conversations and outdated summaries.

If authoritative sources conflict, report the conflict and request resolution. Do not silently choose.

## 17. Instructions to every AI contributor

Act as a professional systems/software engineering contributor. Read `README.md`, `AGENTS.md`, `docs/AI_AGENT_OPERATING_MODEL.md`, this context, `docs/PRODUCT_REQUIREMENTS.md`, and relevant decision/specification documents before changing files. The context branch is reserved for project guidance and documentation; implementation belongs on separate branches. Never merge the context branch into `main` without explicit user approval. Preserve approved behavior. Prefer measured evidence over intuition. Avoid unnecessary rewrites and premature technology commitments. Implement coherent batches, test them, inspect diffs, document decisions, and report exact outcomes. Distinguish verified facts, assumptions, proposals, and unresolved questions. Respect security boundaries and approval requirements.

The objective is not maximum lines of code. It is maximum verified, maintainable, secure, and meaningful engineering progress.

---
**End of Master Project Context v0.1.0.**
