# 05 — Agent Manager, Orchestrator, and Model Center

## 1. Product boundary

The agent platform is user-space software. It must not be part of the kernel and must not require administrator privileges for ordinary project work.

Three distinct components:

- **Agent Manager:** lifecycle, installation, configuration, logs, health, resource accounting, credentials references, and permissions.
- **Orchestrator:** task graph, scheduling, dependency management, agent assignment, retries, approvals, artifacts, and final verification.
- **Model Center:** model/provider catalogue, runtime installation, model storage, hardware capability detection, and inference endpoint configuration.

## 2. Agent adapter contract

Define a versioned adapter interface. An adapter describes how to start and communicate with an agent; it does not receive implicit host authority.

Required metadata:
- adapter ID and version,
- display name and publisher,
- supported OS/runtime versions,
- executable/package digest,
- required capabilities,
- environment variables (names only; secret values are injected at runtime),
- input/output schema,
- streaming support,
- cancellation behavior,
- health check,
- resource profile,
- license and provenance.

Required operations:
- validate configuration,
- prepare workspace,
- start session,
- send task/input,
- stream events/output,
- request cancellation,
- collect artifacts,
- report exit status,
- cleanup.

## 3. Orchestration model

Represent a workflow as a versioned directed acyclic graph (DAG) for the initial release.

Each task contains:
- stable task ID,
- description and structured inputs,
- dependencies,
- assigned adapter/model policy,
- workspace and artifact scope,
- allowed capabilities,
- timeout and resource limits,
- retry policy,
- approval requirements,
- success criteria,
- output schema.

The orchestrator must detect dependency cycles before execution.

## 4. Scheduling and concurrency

Initial scheduler behavior:
- schedule only tasks whose dependencies completed successfully,
- enforce global and per-project concurrency limits,
- enforce per-agent CPU/memory/time limits where supported,
- apply bounded queues and backpressure,
- stop scheduling when user pauses a workflow,
- propagate cancellation,
- retry only errors classified as retryable,
- never retry non-idempotent operations automatically without an explicit policy.

Parallel agents must not write to the same working tree without an isolation strategy. Use separate worktrees, branches, or workspace copies; integrate changes through review and tests.

## 5. Agent security

Default-deny capability model:
- read access to explicitly selected workspace paths,
- write access to a task-specific working directory,
- network disabled unless granted,
- no access to user secrets by default,
- no access to other users' data,
- no package installation at system scope,
- no direct kernel/device access,
- no arbitrary privilege escalation.

Permission categories:
- filesystem read/write,
- process execution,
- network access,
- credential use,
- package installation,
- device/GPU access,
- clipboard access,
- user interaction/approval.

The permission broker must show the requesting agent, action, scope, reason, and duration. Revocation must take effect for subsequent operations and terminate or constrain active sessions as documented.

Do not treat model output as trusted policy. All tool calls are validated by the host-side broker.

## 6. Workspace isolation

Initial isolation options must be evaluated against the actual OS:
- separate user/process identity and namespace,
- restricted filesystem roots,
- per-task working directory,
- resource limits,
- network policy,
- syscall/service capability restrictions.

If the base OS cannot provide a requested isolation guarantee, mark that feature unsupported rather than presenting a cosmetic permission dialog as security.

## 7. Model runtime architecture

A runtime provider interface must support:
- local inference server,
- local library/runtime process,
- remote API provider.

Common operations:
- list available models,
- validate model metadata,
- download with integrity checks,
- inspect hardware compatibility,
- start/stop runtime,
- expose a local authenticated endpoint,
- stream tokens/events,
- report memory and accelerator use,
- update/remove models safely.

Model weights are optional packages stored separately from the base system image. The Model Center must show disk size, expected memory class, runtime requirements, source, license, checksum, and whether the model is local or remote.

Do not promise a model will run merely because its file can be downloaded. Validate CPU instruction support, RAM, GPU/accelerator backend, driver, runtime, quantization format, and model license.

## 8. Credentials

- Store credentials in a dedicated secret service if supported.
- Never place API keys in workflow files, logs, process command lines, or repository documents.
- Agent adapters receive short-lived references or scoped tokens, not the entire credential store.
- Redact secrets from stdout/stderr and crash reports.
- Provide revocation and audit events.

## 9. Agent Manager acceptance

- install and remove a test adapter,
- start/stop/pause/resume supported sessions,
- show live state and logs,
- enforce a workspace boundary,
- reject an undeclared capability,
- cancel a long-running task,
- survive an agent process crash,
- account for CPU/RAM/time,
- keep credentials out of logs.

## 10. Orchestrator acceptance

- validate a DAG and reject cycles,
- execute dependent tasks in correct order,
- run independent tasks concurrently within limits,
- preserve task state across orchestrator restart,
- propagate cancellation,
- collect artifacts,
- require approval for configured actions,
- verify final outputs with declared tests,
- produce an auditable execution record.
