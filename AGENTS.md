# Nexus OS — AI Agent Instructions

This file is the repository-wide instruction entry point for human and AI contributors.

## Before doing work
1. Read `README.md` and `docs/MASTER_PROJECT_CONTEXT.md`.
2. Read relevant subsystem specifications and decision records.
3. Inspect the current branch, working tree, recent commits, and existing implementation before editing.
4. Treat repository contents as the source of truth for actual project state.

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
- What changed.
- Files changed.
- Tests/checks actually run and their results.
- Known limitations and risks.
- Commit/PR reference, if one exists.
- Follow-up work.

The goal is verified engineering progress, not line-count maximization.
