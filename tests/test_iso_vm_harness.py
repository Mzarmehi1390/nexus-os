import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).parents[1]
HARNESS = ROOT / "scripts/test-iso-vm.sh"


class IsoVmHarnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.bash = shutil.which("bash")
        self.assertIsNotNone(self.bash, "bash is required to run the ISO harness tests")
        self.iso = self.root / "candidate.iso"
        self.iso.write_bytes(b"test iso payload")
        self.args_file = self.root / "qemu-args"
        self._stub("xorriso", "exit 0\n")
        self._stub("dirname", 'case "$1" in */*) printf \'%s\\n\' "${1%/*}" ;; *) printf \'.\\n\' ;; esac\n')
        self._stub("basename", 'exec /usr/bin/basename "$@"\n')
        sha256sum = shutil.which("sha256sum")
        if sha256sum is None:
            raise RuntimeError("sha256sum is required to run the ISO harness tests")
        self._stub("sha256sum", 'exec "$NEXUS_TEST_SHA256SUM" "$@"\n')
        self._stub(
            "qemu-system-x86_64",
            'printf \'%s\n\' "$@" > "$NEXUS_QEMU_ARGS"\n',
        )

    def _stub(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        path.chmod(0o755)

    def _run(self, *args, iso=None):
        env = os.environ.copy()
        env["PATH"] = str(self.bin)
        env["NEXUS_TEST_SHA256SUM"] = shutil.which("sha256sum") or ""
        env["NEXUS_QEMU_ARGS"] = str(self.args_file)
        image = self.iso if iso is None else Path(iso)
        return subprocess.run(
            [self.bash, str(HARNESS), *args, str(image)],
            text=True,
            capture_output=True,
            env=env,
            check=False,
        )


    def test_default_run_uses_disposable_cdrom_without_virtual_disk(self):
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.args_file.read_text(encoding="utf-8").splitlines()
        self.assertIn("-cdrom", args)
        self.assertIn(str(self.iso), args)
        self.assertIn("-m", args)
        self.assertIn("4096", args)
        self.assertIn("-smp", args)
        self.assertIn("2", args)
        self.assertIn("-no-reboot", args)
        self.assertNotIn("-drive", args)
        self.assertNotIn("-hda", args)
        self.assertNotIn("-hdb", args)

    def test_invalid_memory_is_rejected_before_qemu_starts(self):
        result = self._run("--memory-mib", "512")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Memory must be >= 1024 MiB", result.stderr)
        self.assertFalse(self.args_file.exists())

    def test_invalid_cpu_count_is_rejected_before_qemu_starts(self):
        result = self._run("--cpus", "33")
        self.assertEqual(result.returncode, 2)
        self.assertIn("CPU count must be 1..32", result.stderr)
        self.assertFalse(self.args_file.exists())

    def test_valid_adjacent_checksum_allows_qemu_start(self):
        import hashlib

        digest = hashlib.sha256(self.iso.read_bytes()).hexdigest()
        self.iso.with_name(self.iso.name + ".sha256").write_text(
            f"{digest}  candidate.iso\n", encoding="utf-8"
        )
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.args_file.exists())

    def test_xorriso_validation_failure_prevents_qemu_start(self):
        self._stub("xorriso", "exit 7\n")
        result = self._run()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.args_file.exists())

    def test_regular_file_is_not_mistaken_for_kvm_device(self):
        fake_kvm = self.root / "not-a-device"
        fake_kvm.write_text("not KVM", encoding="utf-8")
        env = os.environ.copy()
        env["PATH"] = str(self.bin)
        env["NEXUS_TEST_SHA256SUM"] = shutil.which("sha256sum") or ""
        env["NEXUS_QEMU_ARGS"] = str(self.args_file)
        env["NEXUS_KVM_DEVICE"] = str(fake_kvm)
        result = subprocess.run(
            [self.bash, str(HARNESS), str(self.iso)],
            text=True,
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.args_file.read_text(encoding="utf-8").splitlines()
        self.assertNotIn("-enable-kvm", args)
        self.assertIn("KVM unavailable; using QEMU software emulation", result.stderr)

    def test_explicit_uefi_firmware_is_passed_to_qemu(self):
        firmware = self.root / "OVMF_CODE.fd"
        firmware.write_bytes(b"firmware fixture")
        result = self._run("--uefi-firmware", str(firmware))
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.args_file.read_text(encoding="utf-8").splitlines()
        bios_index = args.index("-bios")
        self.assertEqual(args[bios_index + 1], str(firmware))

    def test_unreadable_uefi_firmware_is_rejected_before_qemu(self):
        firmware = self.root / "missing-OVMF_CODE.fd"
        result = self._run("--uefi-firmware", str(firmware))
        self.assertEqual(result.returncode, 1)
        self.assertIn("UEFI firmware is not a readable regular file", result.stderr)
        self.assertFalse(self.args_file.exists())

    def test_adjacent_checksum_supports_iso_filename_with_spaces(self):
        import hashlib

        image = self.root / "candidate image.iso"
        image.write_bytes(self.iso.read_bytes())
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        image.with_name(image.name + ".sha256").write_text(
            f"{digest}  {image.name}\n", encoding="utf-8"
        )
        result = self._run(iso=image)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.args_file.exists())


    def test_bad_adjacent_checksum_prevents_qemu_start(self):
        self.iso.with_name(self.iso.name + ".sha256").write_text(
            "0" * 64 + "  candidate.iso\n", encoding="utf-8"
        )
        result = self._run()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.args_file.exists())


    def test_non_numeric_memory_is_rejected_before_qemu_starts(self):
        result = self._run("--memory-mib", "four-gigabytes")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Memory must be >= 1024 MiB", result.stderr)
        self.assertFalse(self.args_file.exists())

    def test_non_integer_cpu_count_is_rejected_before_qemu_starts(self):
        result = self._run("--cpus", "2.5")
        self.assertEqual(result.returncode, 2)
        self.assertIn("CPU count must be 1..32", result.stderr)
        self.assertFalse(self.args_file.exists())


    def test_missing_qemu_binary_is_reported_before_startup(self):
        (self.bin / "qemu-system-x86_64").unlink()
        result = self._run()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Required tool missing: qemu-system-x86_64", result.stderr)
        self.assertFalse(self.args_file.exists())

    def test_missing_xorriso_binary_is_reported_before_startup(self):
        (self.bin / "xorriso").unlink()
        result = self._run()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Required tool missing: xorriso", result.stderr)
        self.assertFalse(self.args_file.exists())


    def test_empty_iso_is_rejected_before_qemu_starts(self):
        self.iso.write_bytes(b"")
        result = self._run()
        self.assertEqual(result.returncode, 1)
        self.assertIn("ISO not found or empty", result.stderr)
        self.assertFalse(self.args_file.exists())

    def test_missing_iso_is_rejected_before_qemu_starts(self):
        self.iso.unlink()
        result = self._run()
        self.assertEqual(result.returncode, 1)
        self.assertIn("ISO not found or empty", result.stderr)
        self.assertFalse(self.args_file.exists())


if __name__ == "__main__":
    unittest.main()
