# 03 — Nexus IDE: VS Code Preservation and Porting

## 1. Objective

Nexus IDE must be based on the upstream VS Code source. It is not a new editor that merely resembles VS Code.

The compatibility objective is to preserve the user-visible and extension-facing capabilities:
- editor and workbench behavior,
- settings and profiles,
- keybindings and command palette,
- file/workspace handling,
- search and replace,
- source control,
- integrated terminal,
- debugging,
- language features,
- extension installation and activation,
- tasks,
- themes and accessibility,
- multi-root workspaces,
- remote development capabilities where technically supported.

A capability is not "preserved" merely because a button exists. It must work in an acceptance test.

## 2. Upstream and licensing

Primary upstream:
- https://github.com/microsoft/vscode
- https://github.com/microsoft/vscode/wiki/How-to-Contribute
- https://code.visualstudio.com/api/advanced-topics/extension-host
- https://code.visualstudio.com/api/extension-guides/overview

Use the Code - OSS source and comply with the repository's license and third-party notices. Do not assume Microsoft Marketplace access, Microsoft branding, proprietary services, telemetry configuration, or product-specific assets can be copied into Nexus. Marketplace and service compatibility must be assessed separately.

## 3. Do not remove Electron in the first port

Electron is not just a window wrapper. It supplies Chromium rendering and a Node.js-backed desktop host plus platform integrations. Replacing it before a working port would multiply unknowns.

Phase 1 keeps the upstream desktop architecture wherever possible and proves whether the required Chromium/Electron/Node stack can be built and run on the chosen OS.

Phase 2 moves platform-specific operations behind a Nexus backend:
- window lifecycle,
- file dialogs,
- filesystem access,
- process spawning,
- terminal/PTY,
- clipboard,
- notifications,
- menu integration,
- keychain/secret storage,
- networking/proxy behavior,
- crash reporting,
- update/install integration.

Phase 3 may replace individual Electron-facing services only when the replacement passes compatibility tests. Chromium replacement is a separate high-risk project and is not required for the first working IDE.

## 4. Dependency inventory

Before coding the port, inspect the exact upstream commit and enumerate:
- Electron version and build configuration,
- Chromium version and required build dependencies,
- Node.js version and ABI,
- native Node modules,
- platform-specific Electron APIs,
- sandbox assumptions,
- graphics backend,
- font and text stack,
- ICU and locale dependencies,
- process and signal assumptions,
- file watcher implementation,
- PTY implementation,
- Git and SSH integrations,
- extension host launch path,
- update and product configuration.

Store the inventory in `docs/ide/DEPENDENCY-INVENTORY.md` with columns: dependency, upstream location, target OS requirement, current Redox support, test evidence, owner, status.

## 5. Extension host requirements

VS Code supports local Node.js extension hosts, web extension hosts, and remote extension hosts depending on configuration. Nexus must define which are supported in each release.

Minimum desktop goal:
- local Node.js extension host,
- extension process isolation,
- extension activation/deactivation,
- extension storage,
- extension logs,
- workspace trust and permissions,
- language servers and debug adapters launched as child processes,
- native module compatibility for declared target architectures.

Web extensions are a separate execution class and must not be confused with Node extensions.

Remote extension host support may be implemented using a Nexus remote worker protocol, but it is not a substitute for local support unless the product requirement explicitly permits that trade-off.

## 6. Native module compatibility

Native extensions and Node modules may assume Linux-specific syscalls, libc behavior, filesystem semantics, process APIs, or prebuilt binaries.

Create a compatibility catalogue:
- pure JavaScript modules,
- Node-API/N-API modules,
- V8 ABI modules,
- modules requiring Linux-specific syscalls,
- modules requiring external executables,
- modules with no source available.

Do not claim universal extension compatibility. Publish a tested extension set and clear failure diagnostics.

## 7. IDE acceptance matrix

Each row needs a reproducible test, expected behavior, result, target build, and evidence link.

| Feature | Required test |
|---|---|
| Startup | Cold launch and workspace restore |
| Editing | Multi-file edit, undo/redo, save, encoding |
| Search | Workspace search with ignored files |
| Files | Create, rename, delete, large workspace |
| Git | Status, diff, stage, commit, branch |
| Terminal | Spawn shell, resize, Unicode, Ctrl-C, exit code |
| Debug | Launch, breakpoint, step, variables, terminate |
| Language server | Diagnostics, completion, hover, rename |
| Extensions | Install, enable, disable, update, uninstall |
| Settings | User/workspace settings and sync behavior if supported |
| Themes | Theme and icon theme loading |
| Accessibility | Keyboard navigation and screen-reader semantics |
| Multi-root | Open and switch multiple workspace folders |
| Crash recovery | Extension host crash does not corrupt editor state |
| Security | Workspace trust and secret storage behavior |

## 8. Porting sequence

1. Pin an upstream VS Code commit and Electron/Node versions.
2. Build the unmodified upstream desktop application on a supported host to verify the build recipe.
3. Build a minimal native dependency probe for Redox: libc, threads, mmap, dynamic linking, sockets, process spawn, file watch, PTY.
4. Build Chromium/Electron feasibility probes separately.
5. Port Node.js only after its platform dependencies are enumerated.
6. Launch a minimal Electron app on the target.
7. Launch unmodified Code - OSS.
8. Fix platform integration behind a Nexus backend.
9. Run the compatibility matrix.
10. Only then optimize memory and startup.

## 9. Stop/go gate

If Chromium/Electron cannot be brought up with a bounded, maintainable effort, do not pretend a lightweight webview is equivalent.

Prepare an engineering decision report comparing:
- native Chromium/Electron port,
- a compatible remote UI + local Nexus extension host,
- a VS Code web workbench with Nexus native services,
- a different upstream editor only as a last resort.

The comparison must state feature losses, extension compatibility, memory use, security, and maintenance cost. No alternative is accepted if it silently violates the no-feature-loss invariant.

## 10. Upstream maintenance

- Track upstream tags and commits.
- Keep Nexus patches isolated.
- Run a documented upstream merge procedure.
- Re-run the IDE compatibility suite after every upstream rebase.
- Record extension compatibility regressions.
- Preserve license files and third-party notices.
