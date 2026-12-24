# 06 — Storage, Networking, Security, and Updates

## 1. Storage

Start with the filesystem supported and maintained by the chosen upstream base. Do not invent a filesystem for branding reasons.

Required behavior:
- reliable boot and recovery,
- clear system/user/package/model data separation,
- atomic package updates or rollback strategy,
- permissions and ownership,
- integrity checking,
- crash recovery,
- documented backup/restore procedure.

Proposed logical layout (adapt to actual Redox filesystem semantics):
- system image and boot assets,
- immutable or versioned system packages,
- user home/workspaces,
- package cache,
- model store,
- logs and crash reports,
- recovery data.

Do not assume Linux FHS paths exist. Define Nexus paths and compatibility mappings only where required by applications.

## 2. Package model

Packages must declare:
- unique name and version,
- target architecture and OS ABI,
- source and license,
- content digest,
- dependencies,
- files installed,
- required services,
- required capabilities,
- install/uninstall scripts or declarative actions,
- update compatibility.

Use signed repository metadata and verify package hashes before installation. Package operations must be transactional or have a documented rollback method.

Separate channels:
- stable,
- testing,
- development.

The package manager must not execute arbitrary untrusted package scripts with unrestricted privileges.

## 3. Network

Required services:
- network device abstraction,
- DHCP/static configuration,
- DNS,
- TCP/UDP,
- TLS certificate validation,
- proxy settings,
- time synchronization,
- firewall/network policy,
- diagnostic tools.

Remote model providers and agent backends require TLS and explicit endpoint identity. Certificate validation must not be disabled to "make it work".

## 4. Security model

Threat actors include:
- malicious or compromised extensions,
- malicious agent instructions,
- compromised model provider,
- malicious project repository,
- compromised package repository,
- local unprivileged process,
- network attacker.

Security boundaries:
- kernel/user-space,
- service/service,
- user/session,
- workspace/agent,
- package/repository,
- local/remote provider.

Minimum controls:
- signed packages and repository metadata,
- least-privilege service identities/capabilities,
- secret isolation,
- workspace trust,
- agent tool permission broker,
- network policy,
- process resource limits,
- audit log,
- secure update verification,
- recovery mode.

## 5. Updates

System updates must:
1. verify repository metadata and signatures,
2. verify package hashes,
3. check dependency compatibility,
4. stage changes,
5. apply atomically where possible,
6. retain a recovery route,
7. record the resulting version and package manifest.

IDE updates are managed separately from OS updates, but must be tested against the platform ABI. Upstream VS Code updates require the full IDE compatibility suite.

## 6. Logging and privacy

Logs must be structured and bounded. Default logs must not contain:
- API keys,
- passwords,
- model prompts unless the user explicitly enables diagnostic capture,
- source code contents,
- private workspace file contents.

Diagnostic bundles must show what they include and allow review before export.
