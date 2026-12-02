# ADR 0002: Debian package transaction architecture

- Status: Accepted for the initial implementation
- Date: 2026-12-02
- Scope: Nexus Store, Nexus Update Manager, and all Nexus-owned APT workflows

## Context

Nexus OS is Debian-first. APT and dpkg remain the authoritative package and
dependency-management stack. Nexus must not create a competing package
database or permit its Store and Update Manager to race package operations.

The first implementation milestone must remain safe and observable. A read-only
transaction preview is useful before a privileged executor exists, but it must
not be mistaken for an install/remove implementation.

## Decisions

1. **APT/dpkg remain authoritative.** Nexus calls the system APT tools and
   respects their package metadata, trust configuration, dependency resolution,
   and native locks. Nexus does not write dpkg status databases directly.
2. **Preview is non-mutating.** `AptPreviewService` uses `apt-get -s` with a
   fixed executable path, a validated package-name allowlist, bounded request
   size/output, a timeout, a controlled environment, and argv execution without
   a shell. It supports install and remove previews only.
3. **Nexus workflows share an inter-process lock.** All Nexus package-changing
   workflows must acquire `PackageOperationLock` before starting an operation.
   The initial protected path is `/run/nexus/package-manager.lock`; the
   privileged service must provision `/run/nexus` as a root-owned directory
   that is not group- or world-writable.
4. **The lock is additional coordination, not a replacement for APT/dpkg locks.**
   APT and dpkg must still acquire and manage their native locks. Direct terminal
   APT invocations outside Nexus are not serialized by the Nexus lock and must
   be handled through APT's own locking/error reporting.
5. **No privileged package executor is accepted yet.** The current milestone
   does not run real install, remove, upgrade, autoremove, or repository mutation
   operations. A future executor requires a narrow authenticated IPC API,
   explicit user authorization, polkit policy, operation audit events, timeout
   and cancellation semantics, and failure recovery tests.
6. **One transaction coordinator is shared.** Store and Update Manager must
   call the same service/API and may not independently invoke privileged APT
   commands. Operations are serialized and their origin, requested changes,
   preview, result, and errors are recorded without secrets.
7. **No implicit source or suite changes.** Nexus must preserve configured
   Debian repositories and suites. Repository changes require a separate
   explicit, validated user action and must never be smuggled into package
   install requests.

## Security properties

- Package names are validated before they reach APT.
- Commands are passed as argument arrays with `shell=False`.
- Lock files are opened without following symlinks, must be regular files,
  single-linked, owned by the expected service UID, and not writable by
  group/other users.
- Lock directories must be real directories, owned by the expected service
  UID, and not writable by group/other users.
- Lock acquisition is exclusive, bounded by a caller-supplied timeout, and
  automatically released when the context exits.
- The lock is advisory: every Nexus package workflow must cooperate.
- The privileged service must own the runtime directory and must not expose
  lock-file path selection to untrusted clients.

## Current implementation status

- Implemented: read-only APT install/remove simulation.
- Implemented: bounded cross-process package-operation lock primitive.
- CI: unit tests and ISO build workflow; CI success does not prove real package
  installation or privileged IPC behavior.
- Implemented: strict versioned JSON preview-request protocol with duplicate-key
  rejection, a 16 KiB limit, UUID correlation IDs, exact-field validation, and
  package allowlisting. The protocol is transport-neutral and preview-only.
- Implemented: transport-neutral `PackageService` core that validates requests,
  calls only the read-only preview service, and returns bounded structured JSON
  responses. It has no package-mutation API and performs no peer authentication.
- Not implemented: D-Bus adapter, peer-credential checks, polkit integration,
  privileged executor, graphical Store, graphical Update Manager, rollback,
  or real upgrade flow.

## Consequences

The architecture prevents two cooperating Nexus components from starting
conflicting package-changing operations at once, while retaining Debian's own
package-manager safeguards. It deliberately does not claim to serialize
external APT commands or to provide atomic package transactions.

Privilege boundaries for preview and future mutations are defined in
[ADR 0003](0003-package-service-privilege-boundaries.md). In particular, the
preview-only core must remain unprivileged; Polkit is reserved for a future,
separate privileged mutation service. A desktop UI must never execute root
commands directly or elevate arbitrary client-supplied commands.
