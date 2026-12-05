#!/usr/bin/env bash
set -Eeuo pipefail
usage() {
  cat <<'USAGE'
Usage: scripts/test-iso-vm.sh [--memory-mib N] [--cpus N] [--uefi] [--uefi-firmware FILE] IMAGE.iso
Boot a Nexus ISO in an interactive, disposable QEMU virtual machine.
No virtual hard disk is attached; exit QEMU after inspecting the live session.
USAGE
}
memory=4096
cpus=2
uefi=0
uefi_firmware=""
while (($#)); do
  case "$1" in
    --memory-mib) (($# >= 2)) || { usage >&2; exit 2; }; memory="$2"; shift 2 ;;
    --cpus) (($# >= 2)) || { usage >&2; exit 2; }; cpus="$2"; shift 2 ;;
    --uefi) uefi=1; shift ;;
    --uefi-firmware) (($# >= 2)) || { usage >&2; exit 2; }; uefi=1; uefi_firmware="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
    *) break ;;
  esac
done
(($# == 1)) || { usage >&2; exit 2; }
iso="$1"
[[ -f "$iso" && -s "$iso" ]] || { echo "ISO not found or empty: $iso" >&2; exit 1; }
[[ "$memory" =~ ^[0-9]+$ && "$memory" -ge 1024 ]] || { echo "Memory must be >= 1024 MiB." >&2; exit 2; }
[[ "$cpus" =~ ^[0-9]+$ && "$cpus" -ge 1 && "$cpus" -le 32 ]] || { echo "CPU count must be 1..32." >&2; exit 2; }
for tool in qemu-system-x86_64 xorriso; do
  command -v "$tool" >/dev/null || { echo "Required tool missing: $tool" >&2; exit 1; }
done
if [[ -f "$iso.sha256" ]]; then
  (cd "$(dirname "$iso")" && sha256sum --check "$(basename "$iso").sha256")
else
  echo "Warning: adjacent SHA-256 file not found; checksum skipped." >&2
fi
xorriso -indev "$iso" -pvd_info >/dev/null
args=(-name "Nexus OS live test" -m "$memory" -smp "$cpus" -machine q35 -boot 'order=d,menu=on' -cdrom "$iso" -nic 'user,model=virtio-net-pci' -no-reboot)
kvm_device="${NEXUS_KVM_DEVICE:-/dev/kvm}"
if [[ -c "$kvm_device" && -r "$kvm_device" && -w "$kvm_device" ]]; then
  args+=(-enable-kvm)
  echo "Using KVM acceleration."
else
  echo "KVM unavailable; using QEMU software emulation (may be slow)." >&2
fi
if ((uefi)); then
  if [[ -n "$uefi_firmware" ]]; then
    [[ -f "$uefi_firmware" && -r "$uefi_firmware" ]] || {
      echo "UEFI firmware is not a readable regular file: $uefi_firmware" >&2
      exit 1
    }
    firmware="$uefi_firmware"
  else
    firmware=""
    for candidate in /usr/share/OVMF/OVMF_CODE.fd /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/edk2/ovmf/OVMF_CODE.fd; do
      if [[ -r "$candidate" ]]; then firmware="$candidate"; break; fi
    done
    [[ -n "$firmware" ]] || { echo "UEFI firmware not found; install OVMF or pass --uefi-firmware FILE." >&2; exit 1; }
  fi
  args+=(-bios "$firmware")
fi
echo "Starting disposable live VM; no virtual hard disk is attached."
echo "Inspect boot, desktop, input, display, networking, and shutdown."
exec qemu-system-x86_64 "${args[@]}"
