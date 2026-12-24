# 03 — Nexus IDE: Preserve Upstream VS Code

## Objective
Nexus IDE must be based on the upstream VS Code / Code - OSS source. It is not a custom editor that merely resembles VS Code. Preserve the upstream workbench and extension-facing capabilities.

## Upstream and licensing
- https://github.com/microsoft/vscode
- https://code.visualstudio.com/api/advanced-topics/extension-host
- Use Code - OSS source and comply with its license and third-party notices.
- Do not assume Microsoft Marketplace access, Microsoft branding, proprietary services or product assets can be redistributed. Review marketplace/service compatibility separately.

## Locked runtime strategy
Run the upstream desktop architecture on the Linux foundation:
- Electron main process,
- Chromium renderer,
- Node.js runtime and local extension host,
- glibc and Linux ABI,
- native modules for the declared target architecture.

Do not remove Electron, replace Chromium, or move the core editor into a web-only/remote substitute for v1. Linux is selected specifically to reuse this ecosystem rather than port it to an OS with a different ABI.

## Required capabilities
The v1 IDE acceptance set includes editor/workbench, settings, keybindings, command palette, workspace/file operations, search, Git, integrated terminal, debugging, language services, extension install/activation, themes, accessibility and multi-root workspaces. A button or screenshot is not proof: each feature needs a working test.

## Dependency inventory
Pin exact VS Code commit/tag and record Electron, Chromium and Node versions inherited from that source. Record native modules, Linux libraries, graphics backend, fonts/ICU, process/PTY, filesystem watcher, Git/SSH, secret storage, sandbox and updater assumptions in `docs/ide/DEPENDENCY-INVENTORY.md`.

## Extension host
The minimum desktop target is the local Node.js extension host. Test activation/deactivation, process isolation, extension storage/logs, workspace trust, language servers, debug adapters and native modules. Web and remote extension hosts are additional capabilities, not substitutes for local extension support.

## Acceptance matrix
For every supported v1 feature, record expected behavior, test, result, target build and evidence:
- startup and workspace restore,
- editing/save/undo/redo/encoding,
- workspace search,
- create/rename/delete/large workspace,
- Git status/diff/stage/commit/branch,
- terminal spawn/resize/Unicode/signals/exit code,
- debugging and debug adapters,
- language-server diagnostics/completion/rename,
- extension install/enable/disable/update/uninstall,
- settings, themes, accessibility and multi-root,
- extension-host crash recovery,
- workspace trust and secret storage.

## Optimization
Optimize only after functional acceptance. Profile renderer/main/extension host separately; avoid unnecessary background extensions and services. Never claim lower memory by silently deleting required features.

## Upstream maintenance
Pin upstream commits, isolate Nexus patches, preserve licenses, re-run the compatibility suite after rebases and record regressions.