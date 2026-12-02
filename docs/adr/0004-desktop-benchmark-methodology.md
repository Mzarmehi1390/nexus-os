# ADR 0004: Desktop benchmark methodology

- **Status:** Proposed
- **Date:** 2026-12-02
- **Related:** [ADR 0001 — Desktop platform prototype](0001-desktop-platform-prototype.md), [Roadmap](../ROADMAP.md)

## Context

Nexus must compare desktop session candidates without selecting a compositor based on impressions or measurements taken under different workloads. The current benchmark helper is intentionally read-only and reports system-wide CPU activity, memory availability, and per-process RSS/PSS. It is not a complete desktop performance suite.

## Decision

Use a controlled, repeatable comparison protocol before selecting a desktop stack.

### Controlled environment

For every candidate, record and keep constant:

- VM hypervisor and version, vCPU count, RAM, virtual GPU/acceleration mode, storage type, and firmware mode.
- Guest kernel version, Debian suite, package update state, display resolution, refresh rate, scaling, and display server protocol.
- User account, startup applications, background services, network state, and benchmark tool version.
- Warm-up period and idle definition. A run is idle only after startup activity settles and no user interaction or foreground workload is running.

Candidate-specific services and compositor processes remain enabled; do not artificially remove normal components merely to improve a score.

### Sampling

- Perform at least three independent runs per candidate after a fresh login.
- Use the same warm-up duration and at least 60 seconds of idle observation for resource sampling.
- Run the helper with `python3 scripts/desktop-benchmark.py --seconds 60`.
- Record median values across runs; retain raw JSON output and environment metadata.
- Report both RSS and PSS. Use PSS as the preferred per-process comparison when available; mark missing PSS explicitly and do not silently compare it with RSS.
- Treat `MemAvailable` as system context, not as the sum of process memory.
- CPU is system-wide over the sample interval and must not be attributed to the desktop alone.

### Required measurements beyond the helper

The helper does not measure these values. Collect them separately using documented, consistent procedures:

- Time from login submission to usable desktop.
- Application launch latency for a fixed representative app set.
- Interactive responsiveness under a defined input workload.
- Multi-monitor, fractional scaling, lock/unlock, suspend/resume, and accessibility behavior.
- Developer workload performance: clean and incremental builds, debugger startup, and container startup.
- Stability: session crashes, compositor restarts, and failed suspend/resume cycles.

Do not combine unlike measurements into a single score unless weights and raw values are published. UX and compatibility gates cannot be offset by lower RAM use.

## Consequences

- Candidate selection is evidence-based and reviewable.
- PSS improves process memory comparison but is not a complete accounting of kernel, GPU, page cache, or all shared resources.
- A VM comparison is a screening step, not a substitute for physical-hardware validation.
- No compositor or toolkit is selected by this ADR.
- XFCE remains the bootable fallback until a replacement session has passed boot, login, hardware, and recovery checks.

## Revisit when

The first two candidate sessions have comparable prototype images and at least three valid measurement runs each, or when the benchmark tooling changes materially.
