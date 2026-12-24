# 10 — Platform and Application Compatibility Matrix

**Status:** Initial inventory. Unknown means not yet verified; it does not mean supported or unsupported.

## 1. Status definitions

- **Unknown:** no test evidence collected.
- **Investigating:** source/API investigation in progress.
- **Prototype:** a limited proof exists; not a supported feature.
- **Partial:** some behavior works; limitations are listed.
- **Verified:** defined tests pass on a named build/target.
- **Blocked:** known blocker prevents progress.
- **Not planned:** explicitly outside current scope.

Every status change must include a test result, upstream issue/commit, or reproducible investigation note.

## 2. OS and hardware

| Capability | Initial target | Status | Evidence required |
|---|---|---|---|
| x86_64 CPU | QEMU/OVMF | Investigating | Boot log and CPU feature report |
| UEFI boot | QEMU/OVMF | Investigating | Reproducible image boot |
| QEMU storage | Virtual block device | Unknown | Read/write and recovery tests |
| QEMU network | Supported virtual NIC | Unknown | DHCP/DNS/TCP/TLS tests |
| QEMU display | Supported virtual display | Unknown | Desktop rendering test |
| Keyboard/mouse | QEMU input | Unknown | Input event test |
| NVMe | Named controller models | Unknown | Hardware test matrix |
| SATA/AHCI | Named controller models | Unknown | Hardware test matrix |
| Intel GPU | Named GPU generations | Unknown | Driver, rendering, stability test |
| AMD GPU | Named GPU generations | Unknown | Driver, rendering, stability test |
| Wi-Fi | Named chipsets | Unknown | Firmware, association, roaming test |
| Audio | Named chipsets | Unknown | Playback/capture test |

## 3. OS API compatibility

| API | Required consumers | Status | Test |
|---|---|---|---|
| Process spawn/wait | IDE, extensions, agents | Unknown | Child lifecycle and exit status |
| Dynamic linking | Node, native modules | Unknown | Load shared library |
| pthreads | Node and libraries | Unknown | Thread/synchronization stress |
| mmap/mprotect | Chromium, runtimes | Unknown | Mapping/protection tests |
| epoll or equivalent | Node, Chromium | Unknown | Event-loop semantics |
| filesystem watcher | IDE, language tools | Unknown | Create/rename/delete/overflow |
| PTY | Integrated terminal | Unknown | Resize, signals, Unicode |
| TCP/UDP | IDE, providers | Unknown | Socket and timeout tests |
| TLS | Package/model providers | Unknown | Certificate validation |
| DNS | Network clients | Unknown | Resolver behavior |
| Clipboard | Desktop/IDE | Unknown | Copy/paste across apps |
| Notifications | Desktop/IDE | Unknown | Delivery and dismissal |
| Secret storage | IDE/providers | Unknown | Secure store and access policy |
| GPU acceleration | Chromium/desktop | Unknown | Supported driver and frame test |

## 4. IDE compatibility

| Component | Goal | Status | Evidence |
|---|---|---|---|
| Code - OSS workbench | Preserve | Unknown | Launch and UI test suite |
| Chromium renderer | Preserve initially | Unknown | Renderer launch and graphics test |
| Electron main process | Preserve initially | Unknown | Native app lifecycle |
| Node.js runtime | Required for desktop extensions | Unknown | Node test suite |
| Local extension host | Required | Unknown | Activation and API tests |
| Web extension host | Desired | Unknown | Web extension test suite |
| Native Node modules | Best-effort then catalogued | Unknown | Per-module test |
| Terminal | Required | Unknown | PTY acceptance suite |
| Git integration | Required | Unknown | End-to-end Git test |
| Debugging | Required | Unknown | Debug adapter suite |
| Language servers | Required for declared languages | Unknown | LSP conformance tests |
| Marketplace | Policy/technical review | Unknown | Legal and API compatibility review |

## 5. Agent and model compatibility

| Capability | Goal | Status | Evidence |
|---|---|---|---|
| Agent adapter lifecycle | Required | Unknown | Start/stop/cancel tests |
| Workflow DAG | Required | Unknown | Ordering and cycle tests |
| Workspace isolation | Required | Unknown | Negative access tests |
| Resource limits | Required | Unknown | CPU/RAM/time enforcement |
| Local model runtime | Optional package | Unknown | Runtime smoke test |
| Remote model provider | Optional integration | Unknown | TLS/auth/streaming test |
| GPU inference | Hardware-dependent | Unknown | Runtime + driver benchmark |

## 6. Updating this matrix

When changing a row:
- name the tested Nexus commit,
- name the upstream commit,
- name the hardware/VM configuration,
- link the test or log,
- record limitations,
- record date and reviewer.

Never use a global "Redox supported" or "VS Code supported" label when only one subcomponent has passed.
