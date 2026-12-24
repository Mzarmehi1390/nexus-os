# ADR-0003: Preserve Upstream VS Code Capabilities

- **Status:** Accepted as a product requirement; implementation strategy remains staged.
- **Date:** 2026-12-24

## Context

Nexus requires a real IDE and the project owner explicitly wants the upstream VS Code feature set rather than a replacement editor with fewer capabilities.

## Decision

Use the upstream VS Code source as the IDE base. Keep Electron/Chromium/Node.js initially if they are required to preserve behavior. Port platform integrations behind a Nexus backend. Replace components only after a compatibility suite proves equivalent behavior for the supported scope.

## Consequences

- Chromium/Electron and Node.js are acknowledged as major footprint and porting dependencies.
- The minimal OS remains small by not starting the IDE or its runtime at boot.
- Extension compatibility must be measured and published.
- The project may need to add platform services or compatibility APIs rather than deleting IDE features.
- The IDE may be a large optional package even if the kernel/base image is small.

## Required evidence

A working port must pass the IDE acceptance matrix in `docs/03-vscode-porting-strategy.md`. A screenshot or a successful editor window launch is not sufficient.

## Revisit conditions

Only revisit the upstream editor choice if a documented technical blocker makes the VS Code source impossible to maintain on the target. Any proposed alternative must list feature losses and obtain an explicit product decision.
