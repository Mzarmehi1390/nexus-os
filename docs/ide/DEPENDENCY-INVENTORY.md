# VS Code Dependency Inventory

**Status:** Not yet audited against a pinned upstream commit. This is the inventory template and expected investigation scope.

## Required pinned inputs

- VS Code repository URL: https://github.com/microsoft/vscode
- exact commit/tag: TBD
- Electron version from that commit: TBD
- Chromium version inherited from Electron: TBD
- Node.js version/ABI: TBD
- target architecture: x86_64
- target OS ABI revision: TBD
- build host/toolchain: TBD

## Dependency categories

| Area | Investigate | Required evidence |
|---|---|---|
| Electron main process | APIs used by VS Code | Build and launch on target |
| Chromium renderer | compositor, GPU, fonts, sandbox | Renderer smoke and graphics tests |
| Node.js | libc, threads, mmap, sockets, signals | Node test suite |
| Native Node modules | N-API/V8 ABI and OS assumptions | Module-by-module build/test |
| Extension host | process launch, IPC, Node APIs | Extension activation tests |
| PTY | terminal backend and process semantics | Terminal acceptance suite |
| File watching | inotify/FSEvents/other abstraction | Correctness and stress tests |
| Git | executable, SSH, credential helper | Git end-to-end tests |
| Debugging | DAP and subprocess lifecycle | Debug adapter tests |
| Language services | LSP, process and filesystem needs | Representative language server tests |
| Secret storage | OS keychain integration | Secure storage tests |
| Updates | product updater assumptions | Nexus package integration |

## Required initial probes

1. Compile a C program against the target libc.
2. Create and join pthreads.
3. Map/unmap memory and change protections.
4. Load a shared library dynamically.
5. Spawn a child process and collect exit status.
6. Open TCP sockets and perform verified TLS.
7. Watch a directory and detect create/rename/delete.
8. Create a PTY, resize it, and deliver terminal signals.
9. Run a small Node.js binary and its test suite.
10. Build and launch a minimal Electron app.
11. Build and launch a minimal Chromium renderer.
12. Test GPU and software rendering paths.

Record command, source commit, target image hash, output, failure, and next action for each probe.
