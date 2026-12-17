from __future__ import annotations

import importlib.util
import pathlib
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"


def load_script(filename: str):
    path = SCRIPTS / filename
    spec = importlib.util.spec_from_file_location(
        filename.replace("-", "_").removesuffix(".py"), path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validator = load_script("validate-live-foundation.py")

CONFIG = """\
#!/bin/sh
set -eu

lb config noauto \
  --mode debian \
  --distribution trixie \
  --architecture amd64 \
  --archive-areas "main contrib non-free non-free-firmware" \
  --bootloaders "grub-efi,syslinux" \
  --apt-secure true \
  --bootappend-live "boot=live components console=tty0 console=ttyS0,115200n8" \
  "$@"
"""


class LiveFoundationTestCase(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = pathlib.Path(workspace.name)
        self.config = self.root / "auto" / "config"
        self.lists = self.root / "package-lists"
        write_config(self.config)
        self.write_list("nexus-desktop", "kde-plasma-desktop\nkwin-wayland\nsddm\n")
        self.write_list("nexus-developer", "build-essential\ngit\n")
        self.write_list("nexus-compatibility", "wine\n")

    def write_list(self, profile: str, text: str) -> pathlib.Path:
        path = self.lists / f"{profile}.list.chroot"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_validator(self, *extra: str) -> int:
        return validator.main(
            [
                "--config",
                str(self.config),
                "--package-lists",
                str(self.lists),
                *extra,
            ]
        )


def write_config(path: pathlib.Path, text: str = CONFIG) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class ValidationTests(LiveFoundationTestCase):
    def test_valid_foundation_passes(self) -> None:
        self.assertEqual(self.run_validator(), 0)

    def test_missing_profile_list_fails(self) -> None:
        (self.lists / "nexus-developer.list.chroot").unlink()

        with self.assertRaises(SystemExit):
            self.run_validator()

    def test_empty_profile_list_fails(self) -> None:
        self.write_list("nexus-developer", "# nothing yet\n")

        with self.assertRaises(SystemExit):
            self.run_validator()

    def test_duplicate_package_fails(self) -> None:
        self.write_list("nexus-developer", "git\ngit\n")

        with self.assertRaises(SystemExit):
            self.run_validator()

    def test_multiple_packages_on_one_line_fail(self) -> None:
        self.write_list("nexus-developer", "git curl\n")

        with self.assertRaises(SystemExit):
            self.run_validator()

    def test_missing_serial_console_fails(self) -> None:
        write_config(
            self.config,
            CONFIG.replace("console=tty0 console=ttyS0,115200n8", "quiet"),
        )

        with self.assertRaises(SystemExit):
            self.run_validator()

    def test_serial_console_must_be_the_last_console(self) -> None:
        write_config(
            self.config,
            CONFIG.replace(
                "console=tty0 console=ttyS0,115200n8",
                "console=ttyS0,115200n8 console=tty0",
            ),
        )

        with self.assertRaises(SystemExit):
            self.run_validator()

    def test_missing_secured_apt_fails(self) -> None:
        write_config(self.config, CONFIG.replace("--apt-secure true", "--apt-secure false"))

        with self.assertRaises(SystemExit):
            self.run_validator()

    def test_missing_live_boot_arguments_fail(self) -> None:
        write_config(
            self.config,
            CONFIG.replace(
                '"boot=live components console=tty0 console=ttyS0,115200n8"',
                '"console=tty0 console=ttyS0,115200n8"',
            ),
        )

        with self.assertRaises(SystemExit):
            self.run_validator()

    def test_desktop_foundation_must_be_declared(self) -> None:
        self.write_list("nexus-desktop", "konsole\nkate\n")

        with self.assertRaises(SystemExit):
            self.run_validator()

    def test_missing_configuration_fails(self) -> None:
        self.config.unlink()

        with self.assertRaises(SystemExit):
            self.run_validator()


if __name__ == "__main__":
    unittest.main()
