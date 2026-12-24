# 06 — Storage, Networking, Security, and Updates

## 1. Storage
Use Linux-supported filesystems; ext4 is the initial installation filesystem. Do not invent a filesystem for branding.

Required: reliable boot/recovery, system/user/package/model data separation, permissions, integrity checks, crash recovery, backup/restore and a tested rollback route.

Keep system/boot assets, user home/workspaces, package cache, model store, logs/crash reports and recovery data logically separated. Use standard Linux filesystem conventions where useful for application compatibility.

## 2. Package foundation
Use Debian APT/dpkg and signed repositories for v1. Nexus may provide curated profiles/catalogue metadata but must not replace the package manager.

Verify signed repository metadata and package hashes. Keep stable/testing/development channels distinct. Avoid running untrusted package scripts with unrestricted privileges. Document rollback behavior and test it.

## 3. Networking
Use upstream Linux networking and systemd-networkd initially. Required capabilities include DHCP/static configuration, DNS, TCP/UDP, TLS certificate validation, proxy settings, time sync, firewall/network policy and diagnostics.

Remote model providers and agent backends require TLS and explicit endpoint identity. Never disable certificate validation to make a connection work.

## 4. Security model
Threats include compromised extensions, malicious agent instructions, compromised model providers/repositories, malicious project content, local unprivileged processes and network attackers.

Use Linux kernel-enforced boundaries:
- users, groups and process credentials,
- namespaces for process/mount/network separation,
- cgroups v2 for resource accounting and limits,
- seccomp-BPF for syscall filtering,
- Linux capabilities for privilege reduction,
- Landlock where supported for additional filesystem restrictions,
- signed packages, secret isolation, workspace trust and audit logs.

The Agent Manager UI is not itself a security boundary. Validate enforcement with negative tests. Do not claim a sandbox property that the selected kernel/configuration does not enforce.

## 5. Updates
Verify repository signatures and package hashes; check dependencies; stage updates; retain a recovery route; record resulting package manifest and versions. IDE updates are managed separately and must pass the full VS Code compatibility suite.

## 6. Logging and privacy
Logs are structured and bounded. Do not log API keys, passwords, model prompts unless diagnostic capture is explicitly enabled, source code or private workspace file contents. Diagnostic bundles must show contents and allow review before export.