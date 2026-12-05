import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import nexus.intelligence.application_catalog as application_catalog

from nexus.intelligence.action_broker import ActionError
from nexus.intelligence.application_catalog import _read_bounded, load_trusted_catalog


class TrustedApplicationCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "applications.json"
        self.owner = os.getuid()

    def write_catalog(self, document, mode=0o644):
        self.path.write_text(json.dumps(document), encoding="utf-8")
        self.path.chmod(mode)

    def valid_document(self):
        return {
            "version": 1,
            "applications": {
                "org.example.editor": ["/usr/bin/env", "python3", "--version"]
            },
        }

    def test_bounded_reader_rejects_growth_past_catalog_limit(self):
        payload = b' ' * (64 * 1024 + 1)
        with self.assertRaises(ActionError):
            _read_bounded(io.BytesIO(payload))

    def test_rejects_relative_catalog_path(self):
        with self.assertRaisesRegex(ActionError, "path must be absolute"):
            load_trusted_catalog("relative/applications.json", trusted_uid=self.owner)

    def test_loads_fixed_argument_arrays(self):
        self.write_catalog(self.valid_document())
        result = load_trusted_catalog(self.path, trusted_uid=self.owner)
        self.assertEqual(
            result["org.example.editor"],
            ("/usr/bin/env", "python3", "--version"),
        )

    def test_missing_file_is_distinguishable(self):
        with self.assertRaises(FileNotFoundError):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_group_or_world_writable_catalog(self):
        self.write_catalog(self.valid_document(), 0o666)
        with self.assertRaises(ActionError):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_wrong_owner(self):
        self.write_catalog(self.valid_document())
        with self.assertRaises(ActionError):
            load_trusted_catalog(self.path, trusted_uid=self.owner + 1)

    def test_rejects_symlink(self):
        target = Path(self.temporary.name) / "target.json"
        target.write_text(json.dumps(self.valid_document()), encoding="utf-8")
        self.path.symlink_to(target)
        with self.assertRaises(ActionError):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_duplicate_json_keys(self):
        self.path.write_text(
            '{"version":1,"applications":{},"applications":{}}',
            encoding="utf-8",
        )
        with self.assertRaises(ActionError):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_invalid_executable(self):
        document = {
            "version": 1,
            "applications": {"org.example.bad": ["relative/program"]},
        }
        self.write_catalog(document)
        with self.assertRaises(ActionError):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_invalid_unicode_in_trusted_arguments(self):
        self.path.write_text(
            r'{"version":1,"applications":{"org.example.bad":["/usr/bin/env","\ud800"]}}',
            encoding="utf-8",
        )
        self.path.chmod(0o644)
        with self.assertRaisesRegex(ActionError, "invalid Unicode"):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_unknown_document_fields(self):
        document = self.valid_document()
        document["command"] = "not allowed"
        self.write_catalog(document)
        with self.assertRaises(ActionError):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_catalog_over_size_limit(self):
        self.path.write_text(" " * (64 * 1024 + 1), encoding="utf-8")
        with self.assertRaises(ActionError):
            load_trusted_catalog(self.path, trusted_uid=self.owner)


    def test_rejects_excessive_json_nesting(self):
        nested = "[" * 70 + "0" + "]" * 70
        self.path.write_text(
            '{"version":1,"applications":{},"extra":' + nested + '}',
            encoding="utf-8",
        )
        self.path.chmod(0o644)
        with self.assertRaisesRegex(ActionError, "nesting depth"):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_non_standard_json_constants(self):
        self.path.write_text(
            '{"version":1,"applications":{},"extra":NaN}',
            encoding="utf-8",
        )
        self.path.chmod(0o644)
        with self.assertRaisesRegex(ActionError, "Non-standard JSON constant"):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_non_regular_file(self):
        self.path.mkdir()
        with self.assertRaises(ActionError):
            load_trusted_catalog(self.path, trusted_uid=self.owner)

    def test_rejects_fifo_replaced_after_initial_path_check(self):
        self.write_catalog(self.valid_document())
        original_open = os.open

        def replace_with_fifo_then_open(path, flags, *args, **kwargs):
            self.path.unlink()
            os.mkfifo(self.path)
            return original_open(path, flags, *args, **kwargs)

        with patch.object(application_catalog.os, "open", side_effect=replace_with_fifo_then_open):
            with self.assertRaisesRegex(ActionError, "regular file"):
                load_trusted_catalog(self.path, trusted_uid=self.owner)


if __name__ == "__main__":
    unittest.main()
