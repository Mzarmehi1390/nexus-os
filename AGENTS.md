# Nexus OS — AI Agent Instructions

This file is the repository-wide instruction entry point for human and AI contributors.

## Before doing work
1. Read `README.md`, `docs/MASTER_PROJECT_CONTEXT.md`, and `docs/PRODUCT_REQUIREMENTS.md`.
2. Read `docs/AI_AGENT_OPERATING_MODEL.md` for task classification, approval rules, execution cycle, branch policy, validation, and reporting.
3. Read `docs/ARCHITECTURE/SYSTEM_ARCHITECTURE.md`, `docs/SECURITY_THREAT_MODEL.md`, and `docs/TECHNOLOGY_EVALUATION.md` when work touches architecture, security, or technology selection.
4. Read relevant subsystem specifications and decision records.
5. Inspect the current branch, working tree, recent commits, and existing implementation before editing.
6. Treat repository contents as the source of truth for actual project state.
7. Identify the requirement IDs affected by the work and define verifiable acceptance criteria before implementation.

## Authority and requirement handling
- `docs/DECISIONS.md` is authoritative for explicitly approved decisions.
- `docs/MASTER_PROJECT_CONTEXT.md` defines the project-wide context and engineering model.
- `docs/PRODUCT_REQUIREMENTS.md` defines product scope and requirement priorities.
- A requirement marked P0/P1/P2 is a product priority, not permission to override an approved decision.
- Draft, proposed, and under-investigation material must not be presented as approved.
- If documents conflict or a requirement is ambiguous, report the conflict rather than silently inventing a resolution.

## Autonomy model
Nexus OS uses **controlled autonomous development**. Agents may independently research, plan, implement, test, debug, refactor, document, and prepare reviewable changes within granted repository permissions.

Approval is required before fundamental architecture changes, kernel-foundation replacement, feature removal, major security trade-offs, licensing/publication changes, repository visibility or access changes, destructive irreversible operations, or paid services.

## Engineering rules
- Separate approved decisions from proposals and unresolved research.
- Do not invent completed work, test results, benchmarks, CI runs, or tool capabilities.
- Implement coherent, reviewable batches; avoid trivial one-change-per-turn behavior.
- Preserve existing functionality unless an approved decision says otherwise.
- Add or update tests for behavior changes.
- Run the relevant checks available in the environment and report exact commands/results.
- Inspect the final diff for unrelated changes, secrets, generated artifacts, and accidental removals.
- Update documentation and decision records when behavior or architecture changes.
- Never commit credentials, private keys, tokens, personal data, or local machine secrets.
- Do not introduce paid dependencies or services without approval.
- Do not claim parallel/background agents are active unless the execution environment confirms it.
- Do not create implementation code in the documentation/context branch unless the user explicitly changes its purpose; use appropriately scoped implementation branches.
- Do not merge this context branch into `main` without explicit user approval.

## Security
- Apply least privilege and secure defaults.
- Never give an LLM unrestricted shell or system privileges.
- Route system actions through validated, typed APIs and permission checks.
- Require explicit confirmation for sensitive or destructive actions.
- Keep defensive security work isolated and authorized.

## Definition of done
A change is done only when requirements, implementation, relevant tests, applicable validation, documentation, and known limitations are addressed. Checks that were not run must be explicitly marked as not run or blocked.

## Reporting
For each meaningful batch, report:
- What changed and why.
- Requirement IDs addressed.
- Files changed.
- Tests/checks actually run and their results.
- Known limitations and risks.
- Commit/PR reference, if one exists.
- Follow-up work.

The goal is verified engineering progress, not line-count maximization.
