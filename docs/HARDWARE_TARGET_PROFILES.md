# Nexus OS — Hardware Target Profiles

**Document ID:** NEXUS-HW-001  
**Version:** 0.1.0  
**Status:** Preliminary profiles for evaluation — no final hardware support promise  
**Last updated:** 2026-12-01

## 1. Purpose

This document defines testable hardware *profiles* so that base-OS, graphics, installer, performance, and AI-runtime decisions are not made against an imaginary universal computer.

It does not declare a final minimum specification, certify devices, or promise support for every machine. Exact CPU generations, RAM/storage thresholds, GPU models, wireless chipsets, and firmware requirements remain open until tested.

## 2. Proposed validation order

1. **x86_64 virtual machine:** fastest repeatable boot, image-build, installer, update, rollback, and CI smoke-test target.
2. **x86_64 physical desktop/laptop:** first real-hardware compatibility target for graphics, audio, Wi-Fi, Bluetooth, suspend/resume, power management, and peripherals.
3. **ARM64 device:** secondary architecture investigation after the x86_64 boot and release pipeline is stable.

**Recommendation for discussion:** prioritize x86_64 UEFI PCs for the first bootable prototype. This is a proposed sequencing choice, not a user-approved permanent architecture restriction.

## 3. Profiles

### HW-P0 — Virtual development target

Purpose:
- Reproducible image builds and automated smoke tests.
- Boot, login, service startup, update/rollback, and basic desktop-session checks.
- CI tests that do not depend on physical GPU or vendor firmware.

Required validation:
- UEFI boot where supported by the selected VM.
- Virtual display, keyboard, pointer, storage, and network.
- Snapshot/revert workflow for destructive test isolation.
- Clear separation between VM-only success and real-hardware validation.

Limitations:
- VM success does not prove GPU acceleration, suspend/resume, battery behavior, firmware, or physical-device compatibility.

### HW-P1 — Primary x86_64 PC/laptop target

Purpose:
- First physical reference platform and desktop UX validation.

Compatibility areas:
- x86_64 CPU and UEFI firmware.
- Integrated graphics and/or discrete GPU.
- Display outputs, multiple monitors, scaling, and refresh rates.
- NVMe/SATA storage and common USB devices.
- Wi-Fi, Bluetooth, audio, webcam, keyboard, touchpad, and suspend/resume.
- Secure Boot state and firmware update interactions.

GPU policy for evaluation:
- Test Mesa-supported Intel and AMD graphics paths where available.
- Evaluate NVIDIA paths separately; do not claim parity until tested on actual devices and supported driver combinations.
- Keep a software-rendering fallback for recovery and low-capability environments, while clearly documenting its performance limits.

No specific vendor/model is mandatory at this stage.

### HW-P2 — ARM64 exploratory target

Purpose:
- Assess portability and future device coverage without delaying the first desktop prototype.

Required evidence:
- Firmware/boot chain availability.
- Kernel and device-tree support.
- GPU/display acceleration.
- Wi-Fi, Bluetooth, audio, suspend/resume, and installer feasibility.
- Availability of reproducible build and test infrastructure.

Status: exploratory; not part of the first release commitment.

## 4. Resource budgets — intentionally not fixed yet

Do not publish minimum or recommended CPU, RAM, storage, or GPU numbers until:
- A defined reference workload exists.
- A bootable prototype is measured.
- Idle, login, multitasking, build, and graphics workloads are repeatable.
- AI-enabled and AI-disabled modes are measured separately.
- Results include hardware, kernel, driver, resolution, power profile, and test procedure.

The AI subsystem must not raise the base OS minimum requirement when AI is disabled. Local inference support will have separate capability tiers based on measured RAM/VRAM and accelerator support.

## 5. Hardware compatibility matrix

Track each tested device with:
- Manufacturer/model and firmware version.
- CPU, RAM, storage, GPU, and network adapters.
- Boot mode and Secure Boot state.
- Kernel and driver versions.
- Installation/boot result.
- Graphics, audio, networking, Bluetooth, input, suspend/resume results.
- Known issues, workarounds, and test date.

Use explicit states: **Not tested**, **Boots**, **Partially supported**, **Supported for tested configuration**, and **Blocked**. Never infer support from a similar model.

## 6. Exit criteria for selecting the first physical reference device

- The device is available for repeated testing.
- Firmware and hardware identifiers can be recorded.
- It represents a realistic desktop/laptop configuration.
- The selected base can boot and provide usable networking and graphics.
- Critical failures and proprietary-driver dependencies are documented.
- A second independent device is identified for compatibility cross-checking.

## 7. Open questions

- Which physical PC/laptop will be the first reference device?
- Is the first public target desktop PCs, laptops, or both?
- Is Secure Boot required for the first prototype or deferred?
- Which GPU vendors/models are available for repeatable testing?
- What minimum storage budget is acceptable for installation and rollback?

---

**End of Nexus OS Hardware Target Profiles v0.1.0.**
