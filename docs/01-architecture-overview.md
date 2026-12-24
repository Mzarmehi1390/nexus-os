# 01 — System Architecture

**Status:** Proposed architecture, subject to feasibility spikes.

## 1. High-level decision

Use an existing independent microkernel operating-system project as the starting point rather than writing a new kernel. The current candidate is **Redox OS**, maintained as an upstream dependency and forked only where necessary.

This is a candidate selection, not proof that Redox already runs the full Nexus product. The largest feasibility risk is the VS Code desktop stack: Chromium/Electron, Node.js, native modules, extension hosts, PTY, filesystem watching, graphics, and GPU integration.

The architecture is deliberately split into:
- upstream OS foundation,
- Nexus platform services,
- desktop and IDE,
- AI/agent services,
- packaging and installer.

## 2. Logical layers

### Layer A — Boot and kernel
Responsibilities:
- UEFI boot handoff.
- CPU and interrupt initialization.
- Address-space and memory primitives.
- Thread/process scheduling primitives.
- IPC primitives and handle/resource validation.
- Timer and basic hardware abstractions.

Kernel policy: keep the privileged kernel small. Do not move application logic, model management, workflow scheduling, package downloads, or desktop policy into kernel mode.

### Layer B — Essential user-space services
Responsibilities:
- device drivers,
- storage and filesystem service,
- network stack and network device drivers,
- input service,
- display/graphics service,
- process/session supervision,
- system logging and crash reporting.

A failed non-critical service should be restartable without rebooting the machine. Service dependencies and restart policy must be explicit.

### Layer C — Nexus platform runtime
Responsibilities:
- stable system API for Nexus applications,
- IPC client libraries,
- process and job management,
- filesystem and watcher API,
- terminal/PTY API,
- networking and TLS integration,
- clipboard, notifications, audio, and settings APIs,
- package and update APIs,
- permission/capability broker.

This layer is also the boundary used by the VS Code port. It must not pretend to implement an API until its semantics and tests are defined.

### Layer D — User experience
- Nexus Shell and window management.
- Nexus Settings and system status.
- Nexus Terminal.
- Nexus IDE based on upstream VS Code.
- Nexus Agent Manager.
- Nexus Orchestrator.
- Model Center.

The shell and agent UI should be native or use a deliberately selected lightweight UI stack. The IDE may keep Chromium initially because removing it prematurely risks losing VS Code behavior.

### Layer E — Optional workloads
- Node.js extension host.
- language servers,
- debuggers,
- compilers and SDKs,
- Git and source-control helpers,
- agent adapters,
- local model runtimes,
- model weights,
- containers/sandboxes if a feasible runtime is selected.

These workloads are installed and launched on demand.

## 3. Process boundaries

Initial process separation:

| Process/service | Failure impact | Privilege |
|---|---|---|
| Kernel | System-wide | Kernel |
| Storage service | Storage unavailable; recovery path required | Narrow device/filesystem rights |
| Network service | Network unavailable | Network device rights |
| Graphics service | Desktop may restart; kernel remains alive | Display/device rights |
| Nexus Shell | User session UI restarts | User session |
| IDE UI | IDE closes/restarts | User session |
| Extension host | Affected extension host restarts | Workspace-scoped |
| Agent worker | One task/agent stops | Explicit task capabilities |
| Orchestrator | Workflows pause; workers are not automatically trusted | Workflow-scoped |
| Model runtime | Model inference unavailable | Model and accelerator access only |

The table is a target design. Actual isolation depends on what the chosen base OS can enforce.

## 4. Communication

Use the upstream OS IPC mechanism for low-level service communication. Define stable Nexus-level protocol schemas separately.

- Local control: typed request/response messages over OS IPC.
- Streaming output: bounded channels with backpressure.
- Large files/artifacts: filesystem references or shared-memory regions with explicit ownership and size limits.
- Cross-process events: versioned event messages.
- Remote agent/provider communication: authenticated TLS connections; never reuse local IPC trust assumptions over a network.

Every protocol must define version, error codes, cancellation, timeout, resource limits, and compatibility behavior.

## 5. Boot sequence

1. Firmware loads the bootloader.
2. Bootloader loads kernel and boot configuration.
3. Kernel initializes memory, CPU, interrupts, and core IPC.
4. Init/supervisor starts essential services in dependency order.
5. Storage and configuration become available.
6. Display and input services start.
7. Login/session service starts.
8. Nexus Shell starts.
9. Optional user services are started only when requested or configured.

The boot log must include service start duration and failure reason. A recovery shell must remain available if the graphical session fails.

## 6. Dependency direction

Allowed:
- Desktop -> Nexus platform APIs.
- IDE adapter -> Nexus platform APIs.
- Agent Manager -> Agent/Package/Permission APIs.
- Orchestrator -> Agent Manager and workflow APIs.
- User-space services -> kernel IPC and device interfaces.

Forbidden:
- Kernel depending on desktop, IDE, model, or agent code.
- Kernel downloading packages or model files.
- Agent worker directly modifying system package database.
- UI code owning security policy.
- Extension code receiving implicit administrator access.

## 7. Architecture risk register

| Risk | Why it matters | Required evidence |
|---|---|---|
| Chromium/Electron port | Major platform and graphics dependency | Minimal Electron/Chromium build and launch spike |
| Node.js port | Extension ecosystem depends on Node APIs | Node test suite and representative extensions |
| POSIX gaps | Native tools may assume Linux behavior | API inventory and test suite |
| GPU acceleration | Browser and editor responsiveness | Driver + graphics API proof on target hardware |
| File watchers | IDE indexing and extensions depend on them | Correctness and load tests |
| PTY/terminal | Integrated terminal depends on process and TTY semantics | Shell, resize, signal, and Unicode tests |
| Hardware coverage | Driver availability varies | Published tested hardware list |
| Memory pressure | Browser, language servers, and models are large | Per-component benchmark and quotas |

## 8. Architecture acceptance

The architecture is accepted only when:
- a minimal image boots reproducibly in QEMU,
- essential services are independently observable,
- the system can recover from a failed non-critical service,
- the first Nexus native application can use the platform API,
- the compatibility spike report identifies which IDE dependencies are feasible, blocked, or require substantial porting.
