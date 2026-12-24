# 02 — Platform, Kernel, and OS Base

## 1. Candidate base: Redox OS

Redox is the current candidate because it is an independent Rust operating system with a microkernel architecture, user-space services/drivers, a filesystem, a display stack, a C library named relibc, and an existing build system.

Official upstream references:
- https://github.com/redox-os/redox
- https://gitlab.redox-os.org/redox-os/book
- https://github.com/redox-os/drivers
- https://github.com/redox-os/relibc
- https://github.com/redox-os/orbital

Important limitation: Redox is not Linux and does not promise complete POSIX or Linux ABI compatibility. Its own documentation describes relibc as almost POSIX-compliant and notes that some software requires patches. Therefore, "Linux binary compatibility" is not an assumed feature.

## 2. Fork policy

Do not copy the entire upstream repository into a one-off unmaintainable tree.

- Keep the upstream remote and record the exact upstream commit used for every Nexus integration.
- Prefer small, reviewable patches.
- Keep Nexus-only services in separate repositories or clearly separated workspace directories where possible.
- Never edit vendored/upstream code without recording the reason and upstream file path.
- Maintain an upstream merge/rebase procedure.
- Every fork patch must have a test or a documented reason why it cannot yet be tested.

## 3. Kernel responsibilities

Keep kernel changes limited to features that genuinely require privilege:
- memory/address-space primitives,
- thread and process primitives,
- scheduling,
- interrupt and timer handling,
- IPC primitives,
- handle/resource validation,
- low-level architecture support,
- security enforcement primitives.

Do not add:
- UI rendering policy,
- window manager,
- package manager,
- agent orchestration,
- model download logic,
- language-server management,
- application-specific file indexing.

If a feature can be implemented safely in user space, it should normally remain there.

## 4. Initial platform target

- Architecture: x86_64 only.
- Firmware: UEFI.
- Virtualization: QEMU + OVMF.
- Initial CI: deterministic virtual devices supported by the upstream base.
- Physical hardware support: explicitly listed and tested; no generic compatibility claim.

ARM64 and RISC-V are future architecture projects, not part of the first release.

## 5. Required OS capabilities

The platform capability inventory must cover:

### Process and execution
- create and terminate processes,
- spawn with explicit environment and working directory,
- wait and collect exit status,
- signals or equivalent cancellation semantics,
- process groups/jobs,
- resource limits,
- executable loading and dynamic linking.

### Memory
- virtual memory mapping,
- shared memory with ownership rules,
- memory protection,
- memory accounting,
- optional memory pressure notifications,
- address-space isolation.

### Filesystem
- create/read/write/rename/unlink,
- directory enumeration,
- permissions and ownership,
- symlink behavior where supported,
- atomic replacement,
- file locking semantics,
- filesystem notifications/watchers,
- large-file support,
- crash consistency and recovery.

### Terminal
- PTY or equivalent pseudoterminal,
- terminal resize,
- Unicode and UTF-8,
- job control,
- stdin/stdout/stderr,
- signal/cancellation semantics,
- terminal escape sequences needed by developer tools.

### Networking
- loopback and TCP/UDP sockets,
- DNS resolution,
- TLS 1.2+ and preferably TLS 1.3,
- certificate store and validation,
- proxy configuration,
- IPv4; IPv6 before general release,
- socket polling/event notification.

### Graphics and input
- display modes,
- framebuffer or GPU-backed presentation,
- window surfaces,
- keyboard and pointer events,
- clipboard,
- multi-window composition,
- font rendering and text input.

### Developer ecosystem
- C ABI and libc coverage,
- pthreads and synchronization,
- dynamic libraries,
- mmap,
- file watchers,
- subprocesses,
- PTY,
- TLS,
- locale/ICU needs,
- native build toolchain.

This is a requirements inventory, not a claim that Redox already implements all items to the level VS Code needs.

## 6. Compatibility strategy

Create a Nexus Platform Compatibility Layer (NPCL) only for missing or semantically different APIs required by selected applications.

Do not implement a fake Linux kernel API wholesale. For each required API:
1. identify the upstream consumer and call sites,
2. define exact semantics,
3. check existing Redox/relibc support,
4. implement the smallest compatible interface,
5. add conformance tests,
6. document unsupported edge cases,
7. upstream generic fixes where accepted.

## 7. Memory and performance budgets

Do not set a fabricated RAM requirement before a baseline exists.

Benchmark separately:
- kernel and init,
- essential services,
- desktop shell,
- IDE renderer,
- IDE main process,
- extension host,
- language server,
- agent manager,
- agent worker,
- model runtime,
- model weights and accelerator memory.

After the Redox baseline is reproducible, set:
- Base profile idle budget,
- Desktop profile idle budget,
- Developer profile idle budget,
- per-agent soft and hard memory limits,
- system reserve for recovery and essential services.

No component may hide its memory use inside a combined number.

## 8. Kernel/base acceptance gate

Before major Nexus UI work:
- boot x86_64 UEFI image in QEMU,
- verify serial logs and recovery path,
- verify storage and network devices,
- verify service restart behavior,
- capture RAM and boot measurements,
- pin upstream revision,
- produce a build reproduction document.

If the upstream base cannot meet a required capability without an unreasonable rewrite, create an ADR evaluating alternatives. Do not silently switch to Linux or claim an untested fork works.
