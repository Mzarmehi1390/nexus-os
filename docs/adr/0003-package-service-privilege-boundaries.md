# ADR 0003: Package-service privilege boundaries

- Status: Accepted
- Date: 2026-12-02
- Scope: Nexus package preview, future package mutations, and desktop IPC

## Context

The current package service only runs read-only APT simulations. It validates a
small typed request and returns a bounded preview. It does not install, remove,
upgrade, change repositories, or otherwise mutate package state.

Adding a root-owned D-Bus service and Polkit authorization to this preview-only
path would increase the privileged attack surface without granting a capability
that the operation requires. The package-management design must distinguish
read-only inspection from package mutations rather than making every workflow
privileged by default.

## Decisions

1. **Preview stays unprivileged.** The current `PackageService` and its APT
   simulation execute with the desktop user's privileges. A preview request
   must never trigger privilege escalation. If the local APT configuration
   prevents an unprivileged preview, the service reports a bounded error; it
   must not silently retry as root.
2. **No Polkit authorization for preview.** A read-only preview does not invoke
   Polkit and does not require a root-owned system-bus service. If desktop IPC
   is needed, prefer a per-user session-bus service with the user's own UID.
   The adapter must not accept a caller-selected executable, path, environment,
   repository, or arbitrary APT argument.
3. **Mutations are a separate future capability.** Real install, remove,
   upgrade, autoremove, and repository changes are not exposed by the preview
   protocol. They require a separate privileged service and a separately
   reviewed, versioned typed API.
4. **Polkit applies only to privileged mutations.** A future mutation service
   must authenticate the D-Bus sender using identity obtained from the bus
   daemon, construct its authorization subject from trusted process metadata,
   and call Polkit for a narrowly named action. It must not trust a UID, PID,
   username, or authorization result supplied in method arguments.
5. **No generic command interface.** The privileged API must map a finite set
   of typed operations to fixed internal implementations. No method may accept
   shell text, arbitrary executable paths, environment overrides, or free-form
   command arguments.
6. **Keep Debian's native safeguards.** The future executor must use APT/dpkg
   native locks as well as the Nexus coordination lock. Authorization does not
   replace package validation, transaction preview, audit logging, cancellation
   policy, or failure recovery.
7. **Fail closed.** Missing bus identity, unavailable Polkit, malformed
   authorization subjects, timeouts, or unexpected service state must deny
   privileged mutation. The preview-only path remains usable without Polkit.

## Consequences

- The preview core can be tested and integrated without a privileged daemon.
- A session-bus adapter, if implemented, runs as the logged-in user and exposes
  only the existing preview method.
- A root-owned system-bus service and Polkit policy are deferred until there
  is a real mutation API with an explicit authorization model.
- CI now runs the read-only preview integration check as an ordinary, non-root
  user inside a Debian Trixie container; the check passed on the current
  engineering branch. This verifies the unprivileged APT simulation path in
  the build environment, but it does not yet execute inside the produced live
  ISO.
- The remaining package-preview validation is to run the same check in the
  actual live session, then add a narrow session-bus adapter only when a GUI
  client needs IPC. No GUI package client currently requires that adapter.
- CI success alone does not establish D-Bus identity handling, Polkit behavior,
  or privileged transaction safety; those require dedicated integration tests.
