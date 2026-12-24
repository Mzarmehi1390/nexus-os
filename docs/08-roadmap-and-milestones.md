# 08 — Finite v1 Roadmap and Exit Gates

This roadmap is intentionally finite. The target is a usable v1, not an endless OS research program. Every milestone has one deliverable and an exit gate. Anything not required for v1 goes to the post-v1 backlog.

## M0 — Architecture lock and repository baseline
**Deliver:** consistent docs, ADR-0004, pinned v1 scope and verified repository-state inventory.  
**Exit:** no active guidance instructs agents to use Redox; all current stack decisions match `CONTEXT.md`. M0 is documentation-only; no OS implementation or CI is implied.

## M1 — Bootable Linux base
**Deliver:** reproducible x86_64 UEFI image using pinned Linux LTS + Debian Stable Minimal, systemd-boot, systemd, glibc and ext4; QEMU/OVMF logs and initial benchmarks.  
**Exit:** clean build and repeatable boot, networking, storage, input, serial logs and recovery path. Record image size, boot time and idle RAM.

## M2 — Minimal graphical desktop
**Deliver:** Wayland session using Sway (wlroots) from Debian Stable with Nexus Shell as a separate client, DRM/KMS + Mesa path, libinput, D-Bus, Settings and the compositor adapter; software-rendering fallback (ADR-0005).  
**Exit:** multi-window desktop, window/workspace actions through the compositor adapter, keyboard/input, clipboard, RTL text smoke tests, crash recovery and measured desktop footprint.

## M3 — Developer environment / real VS Code
**Deliver:** upstream Code - OSS build running on Nexus with Electron, Chromium, Node.js local extension host, terminal, Git, file access and declared v1 extensions.  
**Exit:** IDE acceptance matrix passes for the published v1 feature set. No substitute editor and no silent feature removal.

## M4 — Agent platform
**Deliver:** Agent Manager, bounded DAG Orchestrator, Model Center, adapter contract, permission broker and OS-enforced isolation/resource limits.  
**Exit:** multiple test agents run a workflow; cancellation, approval, logs, artifacts, resource limits and negative permission tests pass.

## M5 — Release candidate
**Deliver:** installer/image profiles, signed packages/updates, recovery, docs, hardware matrix, security review and complete benchmark report.  
**Exit:** clean install, upgrade, rollback/recovery, boot, desktop, IDE, agent, security and performance gates all pass.

## Hard anti-loop rules
- Each milestone gets at most two focused implementation/proof iterations per blocking issue.
- If still blocked, record evidence and choose a supported fallback, reduce the feature to an explicit v1 subset, or mark it BLOCKED. Do not research indefinitely.
- Do not reopen an accepted ADR without a reproducible blocker, security defect, licensing issue or material regression.
- Do not add new v1 milestones. New ideas go to post-v1.
- Do not start downstream work before its dependency milestone passes.
- A milestone is PASS, BLOCKED with named blocker/disposition, or NOT STARTED; avoid vague "almost done" states.
- When M5 passes, freeze features and prepare release.

## Post-v1 backlog
ARM64, broader hardware support, alternative filesystems, advanced power management, extra runtimes, expanded desktop features and optional model/accelerator integrations.