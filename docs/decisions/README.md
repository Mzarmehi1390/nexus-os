# Architecture Decision Records

ADRs record decisions that materially affect architecture, compatibility, security or long-term maintenance.

## Status vocabulary
- **Proposed:** under evaluation.
- **Accepted:** selected; implementation may proceed.
- **Superseded:** replaced by a later ADR.
- **Rejected:** considered and not selected.

## Required ADR format
1. Title and number.
2. Status and date.
3. Context/problem.
4. Options considered.
5. Decision.
6. Consequences and trade-offs.
7. Evidence required or links to proof.
8. Revisit conditions.

## Current decision records
- [ADR-0001: Redox as initial base candidate — superseded](0001-redox-as-base-candidate.md)
- [ADR-0002: x86_64 UEFI as first target](0002-x86_64-uefi-first.md)
- [ADR-0003: Preserve upstream VS Code capabilities](0003-vscode-capability-preservation.md)
- [ADR-0004: Linux LTS + Debian Minimal base — accepted](0004-linux-lts-debian-base.md)
- [ADR-0005: Sway (wlroots) as the v1 compositor foundation — accepted](0005-compositor-foundation.md)

The highest-priority operational contract is `../../CONTEXT.md`.