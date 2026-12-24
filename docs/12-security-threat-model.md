# 12 — Security Threat Model

## 1. Assets to protect

- source code and project files,
- user credentials and API keys,
- model/provider credentials,
- package signing keys,
- OS update integrity,
- agent workflow state and artifacts,
- user identity/session data,
- system availability and hardware resources.

## 2. Trust boundaries

1. Kernel vs user space.
2. OS service vs OS service.
3. User session vs system service.
4. IDE workbench vs extension host.
5. Extension host vs individual extension.
6. Agent Manager vs agent worker.
7. Orchestrator vs task executor.
8. Workspace vs host filesystem.
9. Local process vs remote provider.
10. Package repository vs installed system.

## 3. Threat scenarios

| Threat | Example | Required mitigation |
|---|---|---|
| Malicious extension | Reads unrelated project files | Extension host isolation and workspace grants |
| Prompt/tool injection | Agent is instructed to exfiltrate files | Host-side policy broker; model text is untrusted |
| Compromised agent | Worker executes arbitrary command | Restricted process identity, filesystem roots, network policy |
| Malicious repository | Build script steals credentials | Workspace trust and isolated build environment |
| Package compromise | Tampered runtime package | Signed metadata, hashes, rollback |
| Secret leakage | API key appears in logs | Secret broker and log redaction |
| Resource exhaustion | Agent spawns many processes | CPU/RAM/process/time quotas |
| IPC spoofing | Process claims another identity | OS-authenticated caller identity |
| Network attack | Fake model endpoint | TLS validation and endpoint identity |
| Update rollback | Old vulnerable package installed | Signed version metadata and anti-rollback policy where feasible |

## 4. Security invariants

- Agent/model output is data, never authorization.
- No agent gets unrestricted host filesystem access by default.
- No agent receives system administrator capability by default.
- Network access is denied unless granted by policy.
- Credentials are scoped, revocable, and redacted.
- Package installation requires integrity verification.
- UI prompts do not replace enforcement in privileged services.
- Every permission decision is auditable without logging secret values.

## 5. Residual risks

Linux-based architecture does not automatically make the system secure. Bugs in kernel drivers, privileged services, IPC protocols, libraries, boot chain, package manager, or permission broker can still compromise the system.

A sandbox that is not backed by OS-enforced isolation must be labeled as a convenience boundary, not a security boundary.

## 6. Security acceptance

- attempt unauthorized workspace read/write,
- attempt network access without grant,
- attempt secret access from an agent,
- attempt to exceed process and memory limits,
- crash/restart a worker and verify cleanup,
- verify package signature rejection,
- verify update integrity,
- inspect logs for secret leakage,
- verify that revocation prevents subsequent protected operations.
