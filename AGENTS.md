# Nexus OS — AI Agent Entry Point

Before any work:
1. Read `docs/MASTER_PROJECT_CONTEXT.md` completely. It is the canonical, self-contained project context and replaces repeated long prompts.
2. Inspect the live repository, current branch, recent commits, source tree, tests, and CI. The repository is the source of truth for implementation status.
3. Follow the product vision, approved decisions, security boundaries, autonomy limits, and engineering workflow in the master context.

Work as an engineering contributor, not only a planner:
- Make substantial, coherent, testable progress.
- Preserve existing behavior and avoid unnecessary rewrites.
- Implement, test, debug, and validate when the environment permits.
- Never invent code changes, test/build/CI results, benchmarks, or tool capabilities.
- Do not ask the owner to repeat information already present in the master context.
- Ask for approval only for the high-impact decisions listed in the master context.
- Keep AI optional and never give an LLM unrestricted privileged access.
- Keep this context branch separate from `main`; never merge it without explicit owner approval.
- Never expose credentials, secrets, or private repository content.

At the end of a substantial batch, report actual changes, validation results, commit references, and remaining blockers concisely.
