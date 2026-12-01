# Nexus OS

A lightweight, AI-native operating system engineered for software development and cybersecurity.

Nexus OS is a hybrid Linux-based operating system project focused on a distinctive desktop experience, professional developer workflows, defensive security capabilities, optional system-aware AI, and evidence-based performance engineering.

## Project status

**Foundation / pre-development.** The repository currently contains the initial project documentation. No bootable operating-system implementation or build pipeline is claimed to exist yet.

## Start here

- [Master Project Context](docs/MASTER_PROJECT_CONTEXT.md) — primary vision, scope, architecture direction, constraints, and engineering model.
- [Product Requirements (PRD)](docs/PRODUCT_REQUIREMENTS.md) — product goals, users, prioritized requirements, acceptance evidence, release scope, and open questions.
- [AI Agent Operating Model](docs/AI_AGENT_OPERATING_MODEL.md) — autonomy levels, approvals, task execution, branch policy, testing evidence, and reporting.
- [System Architecture](docs/ARCHITECTURE/SYSTEM_ARCHITECTURE.md) — logical layers, subsystem boundaries, interfaces, AI integration, and trust boundaries.
- [Security Threat Model](docs/SECURITY_THREAT_MODEL.md) — assets, threats, mitigations, privacy, and release-blocking security conditions.
- [Technology Evaluation](docs/TECHNOLOGY_EVALUATION.md) — candidate comparison criteria, prototypes, evidence, and decision workflow.
- [AI Agent Instructions](AGENTS.md) — repository-wide contributor rules and branch boundaries.
- [Decision Register](docs/DECISIONS.md) — approved decisions and technology questions under investigation.
- [Preliminary Roadmap](docs/ROADMAP.md) — phases and exit evidence.

## Core principles

- Linux kernel foundation with a hybrid architecture.
- AI is optional; essential OS functionality must work without it.
- Security and least privilege by design.
- Performance claims must be supported by reproducible measurements.
- Prefer mature foundations; custom-build where it creates meaningful value.
- Controlled autonomous development with explicit approval for high-impact decisions.

## Repository and branch policy

This repository is private. The `docs/master-project-context-v0.1.0` branch is reserved for project context, product requirements, decisions, roadmap, and AI-contributor guidance. OS implementation work belongs on separate implementation branches and must not be mixed into this documentation branch. Do not merge the context branch into `main` without explicit user approval.

## Repository

Read the project documents above before proposing or implementing architectural changes.
