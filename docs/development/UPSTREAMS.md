# Upstream Dependency and Fork Policy

## 1. Required upstreams

| Project | Purpose | URL | Status |
|---|---|---|---|
| Redox OS | OS base candidate | https://github.com/redox-os/redox | Candidate; revision not pinned |
| Redox Book | Build and architecture reference | https://gitlab.redox-os.org/redox-os/book | Reference |
| Redox drivers | Driver inventory/reference | https://github.com/redox-os/drivers | Reference |
| relibc | C library compatibility | https://github.com/redox-os/relibc | Candidate dependency |
| VS Code | IDE source | https://github.com/microsoft/vscode | Required source base; revision not pinned |
| Node.js | Extension host/runtime | https://github.com/nodejs/node | Port feasibility required |
| Electron | VS Code desktop shell | https://github.com/electron/electron | Port feasibility required |
| Chromium | Renderer/browser engine | https://chromium.googlesource.com/chromium/src | Port feasibility required |

## 2. Pinning policy

Every upstream dependency used in a build must be pinned to:
- immutable commit SHA or signed release,
- source URL,
- license,
- build toolchain,
- patch set,
- artifact hash.

Floating branches such as `main` or `master` are not acceptable as production build inputs.

## 3. Patch policy

- Keep patches minimal and grouped by purpose.
- Include upstream file/path references.
- Include tests for behavioral changes.
- Document whether the patch is submitted upstream, rejected upstream, or Nexus-only.
- Rebase on upstream only in a dedicated change with full tests.
- Do not overwrite local changes while syncing upstream.

## 4. Supply-chain policy

- Verify source and release checksums/signatures where available.
- Audit licenses before distribution.
- Generate an SBOM for release images.
- Record transitive dependencies for IDE and agent runtimes.
- Never commit API keys, model credentials, signing keys, or private tokens.
- Do not commit large model weights or build artifacts.
