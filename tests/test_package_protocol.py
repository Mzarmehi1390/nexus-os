"""Tests for the strict package-service preview protocol."""
from __future__ import annotations

import json
import unittest

from nexus.system.package_protocol import (
    MAX_REQUEST_BYTES,
    PackagePreviewRequest,
    PackageProtocolError,
)


REQUEST_ID = "123e4567-e89b-12d3-a456-426614174000"


class PackageProtocolTests(unittest.TestCase):
    def make_payload(self, **overrides):
        payload = {
            "schema_version": 1,
            "request_id": REQUEST_ID,
            "action": "preview",
            "operation": "install",
            "packages": ["curl"],
        }
        payload.update(overrides)
        return json.dumps(payload)

    def test_round_trip(self):
        request = PackagePreviewRequest(REQUEST_ID, "install", ("curl", "git"))
        decoded = PackagePreviewRequest.from_json(request.to_json())
        self.assertEqual(decoded, request)

    def test_accepts_utf8_bytes(self):
        self.assertEqual(
            PackagePreviewRequest.from_json(self.make_payload().encode()).packages,
            ("curl",),
        )

    def test_rejects_unknown_or_missing_fields(self):
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json(self.make_payload(extra="value"))
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json(json.dumps({"schema_version": 1}))

    def test_rejects_duplicate_json_keys(self):
        raw = (
            '{"schema_version":1,"request_id":"' + REQUEST_ID
            + '","action":"preview","operation":"install",'
            + '"packages":["curl"],"packages":["git"]}'
        )
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json(raw)

    def test_rejects_wrong_version_and_boolean_version(self):
        for version in (2, True):
            with self.subTest(version=version), self.assertRaises(PackageProtocolError):
                PackagePreviewRequest.from_json(self.make_payload(schema_version=version))

    def test_rejects_non_preview_actions(self):
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json(self.make_payload(action="install"))

    def test_rejects_invalid_uuid_operation_and_package_values(self):
        for payload in (
            self.make_payload(request_id="not-a-uuid"),
            self.make_payload(operation=["install"]),
            self.make_payload(packages=["curl" + chr(10)]),
            self.make_payload(packages=["curl", "curl"]),
            self.make_payload(packages="curl"),
            self.make_payload(packages=[]),
        ):
            with self.subTest(payload=payload), self.assertRaises(PackageProtocolError):
                PackagePreviewRequest.from_json(payload)

    def test_rejects_oversized_invalid_utf8_and_invalid_unicode_messages(self):
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json(b" " * (MAX_REQUEST_BYTES + 1))
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json(bytes([255]))
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json("\\ud800")

    def test_rejects_raw_lone_surrogate_text(self):
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json(chr(0xD800))

    def test_rejects_nonstandard_nan_and_infinity_tokens(self):
        for token in ("NaN", "Infinity", "-Infinity"):
            raw = (
                '{"schema_version":' + token
                + ',"request_id":"' + REQUEST_ID
                + '","action":"preview","operation":"install","packages":["curl"]}'
            )
            with self.subTest(token=token), self.assertRaises(PackageProtocolError):
                PackagePreviewRequest.from_json(raw)

    def test_rejects_excessively_nested_json(self):
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json("[" * 600 + "]" * 600)

    def test_rejects_integer_tokens_exceeding_runtime_limits(self):
        raw = (
            '{"schema_version":' + "9" * 5000
            + ',"request_id":"' + REQUEST_ID
            + '","action":"preview","operation":"install","packages":["curl"]}'
        )
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest.from_json(raw)

    def test_direct_construction_is_validated(self):
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest(REQUEST_ID, "upgrade", ("curl",))
        with self.assertRaises(PackageProtocolError):
            PackagePreviewRequest(REQUEST_ID, "install", ("curl" + chr(10),))


    def test_rejects_oversized_text_before_utf8_encoding(self):
        class OversizedText(str):
            def encode(self, *args, **kwargs):
                raise AssertionError("oversized input must be rejected before encoding")

        with self.assertRaisesRegex(PackageProtocolError, "size limit"):
            PackagePreviewRequest.from_json(OversizedText("x" * (MAX_REQUEST_BYTES + 1)))



if __name__ == "__main__":
    unittest.main()
