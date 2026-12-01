# Nexus OS — Preliminary Roadmap

**Status:** Planning baseline; no implementation phase is declared complete.

| Phase | Focus | Exit evidence |
|---|---|---|
| 0 | Project foundation | Approved architecture decisions, docs, CI baseline, reproducible development workflow |
| 1 | Base operating system | Reproducible image/build, bootable prototype, core services, documented hardware target |
| 2 | Desktop platform | Working display stack, compositor, shell, core UX flows, accessibility baseline |
| 3 | Developer ecosystem | Integrated terminal/toolchains, documented build/debug workflows, tests |
| 4 | Security platform | Threat model, permission model, isolation and defensive tooling validation |
| 5 | AI integration | Deterministic command engine, optional AI runtime, permission gateway, lifecycle tests |
| 6 | Optimization and stabilization | Reproducible benchmarks, compatibility matrix, security/reliability results |
| 7 | Release engineering | Installer, update/rollback strategy, release checks, user documentation |

## Phase 0 — foundation exit checklist

Phase 0 remains in progress. Its documentation baseline now includes:
- [x] Master project context and contributor instructions.
- [x] AI agent operating model and branch/approval policy.
- [x] Decision register with approved decisions separated from open evaluations.
- [x] Preliminary phase roadmap.
- [x] Initial product requirements baseline (draft; open product questions remain).
- [x] Logical architecture baseline and subsystem boundary map (technology-neutral draft).
- [x] Initial security threat model and threat register.
- [x] Technology evaluation framework and candidate register.
- [x] Preliminary hardware target profiles documented (`docs/HARDWARE_TARGET_PROFILES.md`); final physical reference device decision remains open.
- [ ] CI strategy and a validated minimal documentation/build workflow.
- [ ] Physical reference device selected and tested; base OS candidates built and compared using the same VM/physical test procedure.
- [ ] Existing-compositor vs custom-compositor prototype comparison; service/IPC prototype and authorization tests.
- [ ] Reproducible development environment specification.

A checked documentation item means the corresponding document exists; it does not mean the underlying operating-system capability has been implemented or validated.

## Planning rules
- Do not assign release dates before estimating dependencies and validating build feasibility.
- Define measurable acceptance criteria for each milestone.
- Identify hardware targets before selecting numerical performance goals.
- Track blockers and risks explicitly.
- A phase is complete only when its exit evidence is available and reviewed.
