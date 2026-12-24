# VS Code Dependency Inventory

**Status:** Not yet audited against a pinned upstream VS Code commit. This is the investigation checklist, not evidence of compatibility.

## Pinned inputs
- VS Code repository: https://github.com/microsoft/vscode
- exact commit/tag: TBD
- Electron version: TBD from pinned VS Code source
- Chromium version: inherited from Electron
- Node.js version/ABI: inherited from pinned source
- target: x86_64 Linux
- OS base: pinned Debian Stable Minimal + glibc
- build host/toolchain: pinned Debian container; exact versions TBD

## Dependency categories
| Area | Inspect | Evidence |
|---|---|---|
| Electron main | Linux APIs used by VS Code | Build and launch on Nexus |
| Chromium renderer | Wayland/X11 path, GPU, fonts, sandbox | Renderer/graphics tests |
| Node.js | glibc, threads, mmap, sockets, signals | Node test suite |
| Native Node modules | N-API/V8 ABI, Linux native dependencies | Module-by-module build/test |
| Extension host | process launch, IPC, Node APIs | Extension activation |
| PTY | Linux PTY backend and process semantics | Terminal tests |
| File watching | inotify and overflow/recovery behavior | Correctness/stress tests |
| Git | executable, SSH, credential helper | Git end-to-end |
| Debugging | DAP and subprocess lifecycle | Debug adapter tests |
| Language services | LSP, process and filesystem needs | Representative server tests |
| Secret storage | Linux keyring/secret-service integration | Secure storage tests |
| Updates | upstream updater assumptions | Nexus package integration |

## Required initial probes
1. Build the unmodified pinned Code - OSS desktop on the pinned Debian host.
2. Build the same source against the Nexus image/runtime.
3. Launch Electron and verify Wayland session behavior.
4. Run the local Node.js extension host.
5. Verify native modules from the declared v1 extension set.
6. Test PTY, filesystem watcher, Git/SSH, TLS and secret storage.
7. Test GPU acceleration and software fallback.

Record exact command, source commit, target image hash, output, failure and next bounded action. Do not repeat probes already recorded in the work log.