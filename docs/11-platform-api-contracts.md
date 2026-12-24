# 11 — Nexus Platform API Contracts

This document defines required semantics. It does not claim that these APIs are implemented.

## 1. Versioning

Every public platform interface has:
- stable name,
- semantic version,
- request/response schema,
- error catalogue,
- permission requirement,
- timeout/cancellation behavior,
- compatibility policy.

Breaking changes require an API version change and migration note.

## 2. Process API

Required operations:
- spawn executable with argv, environment allowlist, working directory, stdio configuration, and capability set,
- receive process identifier/handle,
- wait for exit and collect exit code,
- send graceful termination,
- force termination after a documented timeout,
- enumerate only processes visible to the caller,
- apply CPU, memory, process-count, and time limits where supported.

Rules:
- never construct a shell command by concatenating untrusted strings,
- executable path and arguments are separate values,
- environment inheritance is opt-in,
- secrets are not placed in argv or environment unless an explicitly scoped interface requires it,
- child processes inherit only declared capabilities.

## 3. Filesystem API

Required operations:
- open/read/write/seek/close,
- enumerate directory,
- create/remove/rename,
- atomic replace,
- metadata and permissions,
- watcher registration and cancellation.

Watcher events:
- created,
- modified,
- removed,
- renamed (or a documented remove/create fallback),
- overflow/rescan-required.

The API must document event ordering, duplicate events, race behavior, and whether events can be lost. IDE clients must be able to recover by rescanning.

Path rules:
- normalize paths at the API boundary,
- prevent traversal outside granted roots,
- define symlink handling,
- distinguish not-found, permission-denied, stale-handle, and I/O errors.

## 4. Terminal API

Required operations:
- create PTY pair,
- spawn shell or command attached to PTY,
- read/write byte streams,
- resize terminal dimensions,
- signal/cancel process,
- report process exit.

Requirements:
- UTF-8 bytes pass through without lossy conversion,
- terminal dimensions are explicit,
- control characters are preserved,
- job-control behavior is documented,
- output streams are bounded and apply backpressure.

## 5. IPC API

Messages include:
- protocol name and version,
- request ID,
- operation,
- payload,
- deadline,
- caller identity/capabilities.

Responses include:
- request ID,
- success payload or typed error,
- optional continuation/stream handle.

Rules:
- reject unknown protocol versions,
- validate message size before allocation,
- bound queues,
- support cancellation,
- do not trust a caller-provided identity field,
- authenticate caller through OS-provided IPC identity/capabilities.

## 6. Network API

Required:
- TCP/UDP sockets,
- DNS resolution,
- TLS connections with certificate verification,
- proxy configuration,
- cancellation and deadlines,
- byte and connection limits.

Remote provider credentials must be passed through a secret broker and must not be serialized into ordinary logs.

## 7. Graphics API

Required:
- create/destroy surface,
- submit buffer/frame,
- damage region,
- receive input events,
- focus and window lifecycle,
- clipboard operations subject to session policy,
- frame pacing and resize notifications.

The initial API may expose only the functionality supported by the upstream display stack. Unsupported GPU features must be explicit.

## 8. Permission broker API

A permission request contains:
- requesting process identity,
- application/agent identity,
- capability name,
- target resource,
- requested scope,
- duration,
- human-readable reason.

The broker returns allow, deny, or require-user-approval. A UI prompt is not itself enforcement; every protected operation must be checked by the service that owns the resource.

## 9. Error model

Use stable error categories:
- invalid argument,
- unsupported operation,
- permission denied,
- not found,
- resource exhausted,
- timeout,
- cancelled,
- stale handle,
- I/O failure,
- protocol mismatch,
- internal failure.

Avoid leaking sensitive paths, credentials, or internal memory details to untrusted callers.
