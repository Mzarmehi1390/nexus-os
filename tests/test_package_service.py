"""Tests for the transport-neutral Nexus package service core."""
from __future__ import annotations

import json
import unittest

from nexus.system.apt_preview import (
    PackageChange,
    PackageManagerError,
    TransactionPreview,
)
from nexus.system.package_service import PackageService
from nexus.system.package_protocol import PackagePreviewRequest


REQUEST_ID = "123e4567-e89b-12d3-a456-426614174000"


class FakePreviewService:
    def __init__(self, *, fail: bool = False):
        self.fail = fail
        self.calls = []

    def preview(self, operation, packages):
        self.calls.append((operation, tuple(packages)))
        if self.fail:
            raise PackageManagerError("simulated APT failure")
        return TransactionPreview(
            operation=operation,
            requested=tuple(packages),
            changes=(PackageChange("curl", "install", "8.10.1", "amd64"),),
            summary="0 upgraded, 1 newly installed",
        )


class PackageServiceTests(unittest.TestCase):
    def make_request(self):
        return PackagePreviewRequest(REQUEST_ID, "install", ("curl",)).to_json()

    def test_returns_structured_preview(self):
        fake = FakePreviewService()
        response = json.loads(PackageService(fake).handle(self.make_request()))
        self.assertTrue(response["ok"])
        self.assertEqual(response["request_id"], REQUEST_ID)
        self.assertEqual(response["preview"]["changes"][0]["architecture"], "amd64")
        self.assertEqual(fake.calls, [("install", ("curl",))])

    def test_uses_injected_preview_service_even_when_falsey(self):
        class FalseyPreviewService(FakePreviewService):
            def __bool__(self):
                return False

        fake = FalseyPreviewService()
        response = json.loads(PackageService(fake).handle(self.make_request()))
        self.assertTrue(response["ok"])
        self.assertEqual(fake.calls, [("install", ("curl",))])

    def test_invalid_request_never_calls_apt(self):
        fake = FakePreviewService()
        response = json.loads(PackageService(fake).handle('{"schema_version":1}'))
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "invalid_request")
        self.assertEqual(fake.calls, [])

    def test_preserves_request_id_on_validation_error(self):
        message = (
            '{"schema_version":1,"request_id":"' + REQUEST_ID
            + '","action":"install","operation":"install","packages":["curl"]}'
        )
        response = json.loads(PackageService(FakePreviewService()).handle(message))
        self.assertEqual(response["request_id"], REQUEST_ID)
        self.assertFalse(response["ok"])

    def test_error_message_strips_control_and_format_characters(self):
        message = (
            '{"schema_version":1,"request_id":"' + REQUEST_ID
            + '","action":"preview","operation":"install",'
            + '"packages":["curl"],"bad\\nkey":1,"bad\\nkey":2}'
        )
        response = json.loads(PackageService(FakePreviewService()).handle(message))
        error_message = response["error"]["message"]
        self.assertNotIn("\\n", error_message)
        self.assertNotIn("\n", error_message)
        self.assertNotIn("\r", error_message)
        self.assertFalse(any(ord(char) < 32 for char in error_message))

    def test_error_message_normalizes_unicode_separators_and_preserves_joiners(self):
        class UnicodeErrorPreviewService:
            def preview(self, operation, packages):
                raise PackageManagerError("bad\u2028line\u2029break\u200cword\u200djoin")

        response = json.loads(
            PackageService(UnicodeErrorPreviewService()).handle(self.make_request())
        )
        message = response["error"]["message"]
        self.assertEqual(message, "bad line break\u200cword\u200djoin")
        self.assertNotIn("\u2028", message)
        self.assertNotIn("\u2029", message)

    def test_error_message_removes_bidi_controls_but_preserves_persian_joiners(self):
        class UnicodeControlErrorPreviewService:
            def preview(self, operation, packages):
                raise PackageManagerError(
                    "متن\u202e\u2066پنهان\u2069\u200cواژه\u200dپیوسته"
                )

        response = json.loads(
            PackageService(UnicodeControlErrorPreviewService()).handle(self.make_request())
        )
        self.assertEqual(
            response["error"]["message"], "متنپنهان\u200cواژه\u200dپیوسته"
        )
    def test_error_message_is_bounded_before_full_input_is_scanned(self):
        class LargeErrorPreviewService:
            def preview(self, operation, packages):
                raise PackageManagerError("safe " + ("x" * 1000000))

        response = json.loads(
            PackageService(LargeErrorPreviewService()).handle(self.make_request())
        )
        message = response["error"]["message"]
        self.assertEqual(len(message), 240)
        self.assertEqual(message, "safe " + ("x" * 235))

    def test_error_message_bounds_scanning_of_discarded_characters(self):
        class LargeControlErrorPreviewService:
            def preview(self, operation, packages):
                raise PackageManagerError(("\x00" * 1000000) + "visible")

        response = json.loads(
            PackageService(LargeControlErrorPreviewService()).handle(self.make_request())
        )
        self.assertEqual(response["error"]["message"], "")

    def test_invalid_request_id_is_not_reflected(self):
        for candidate in ("not-a-uuid", "A" * 10000, "123e4567-e89b-12d3-a456-426614174000\\n"):
            message = json.dumps({
                "schema_version": 1,
                "request_id": candidate,
                "action": "preview",
                "operation": "install",
                "packages": ["curl"],
            })
            response = json.loads(PackageService(FakePreviewService()).handle(message))
            self.assertIsNone(response["request_id"])
            self.assertFalse(response["ok"])

    def test_duplicate_request_id_keys_are_not_reflected(self):
        message = (
            '{"schema_version":1,"request_id":"' + REQUEST_ID
            + '","request_id":"123e4567-e89b-12d3-a456-426614174001",'
            + '"action":"preview","operation":"install","packages":["curl"]}'
        )
        response = json.loads(PackageService(FakePreviewService()).handle(message))
        self.assertIsNone(response["request_id"])
        self.assertFalse(response["ok"])

    def test_unexpected_preview_exception_is_sanitized(self):
        class BrokenPreviewService:
            def preview(self, operation, packages):
                raise RuntimeError("private implementation detail")

        response_text = PackageService(BrokenPreviewService()).handle(self.make_request())
        response = json.loads(response_text)
        self.assertFalse(response["ok"])
        self.assertIsNone(response["preview"])
        self.assertEqual(response["error"]["code"], "internal_error")
        self.assertNotIn("private implementation detail", response_text)

    def test_preview_error_is_reported_without_claiming_success(self):
        response = json.loads(
            PackageService(FakePreviewService(fail=True)).handle(self.make_request())
        )
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "preview_failed")
        self.assertIsNone(response["preview"])

    def test_accepts_utf8_bytes(self):
        response = json.loads(
            PackageService(FakePreviewService()).handle(self.make_request().encode())
        )
        self.assertTrue(response["ok"])

    def test_rejects_non_text_oversized_and_invalid_unicode_input(self):
        service = PackageService(FakePreviewService())
        for message in (object(), b"x" * (16 * 1024 + 1), chr(0xD800)):
            with self.subTest(message=type(message).__name__):
                response = json.loads(service.handle(message))
                self.assertFalse(response["ok"])

    def test_oversized_adapter_response_becomes_bounded_error(self):
        class OversizedPreviewService:
            def preview(self, operation, packages):
                return TransactionPreview(
                    operation=operation,
                    requested=tuple(packages),
                    changes=(),
                    summary="x" * (64 * 1024),
                )

        response_text = PackageService(OversizedPreviewService()).handle(self.make_request())
        self.assertLessEqual(len(response_text.encode("utf-8")), 64 * 1024)
        response = json.loads(response_text)
        self.assertFalse(response["ok"])
        self.assertIsNone(response["preview"])
        self.assertEqual(response["error"]["code"], "preview_failed")
        self.assertNotIn("xxxxx", response_text)
    def test_non_finite_adapter_values_never_escape_as_nonstandard_json(self):
        class NonFinitePreviewService:
            def preview(self, operation, packages):
                return TransactionPreview(
                    operation=operation,
                    requested=tuple(packages),
                    changes=(PackageChange("curl", "install", float("nan"), "amd64"),),
                    summary="preview",
                )

        response_text = PackageService(NonFinitePreviewService()).handle(self.make_request())
        response = json.loads(response_text, parse_constant=lambda value: self.fail(value))
        self.assertFalse(response["ok"])
        self.assertIsNone(response["preview"])
        self.assertEqual(response["error"]["code"], "internal_error")

    def test_response_is_versioned_and_has_stable_fields(self):
        response = json.loads(
            PackageService(FakePreviewService()).handle(self.make_request())
        )
        self.assertEqual(
            set(response), {"schema_version", "request_id", "ok", "preview", "error"}
        )
        self.assertEqual(response["schema_version"], 1)


    def test_exception_with_broken_string_conversion_returns_safe_error(self):
        class BrokenStringError(PackageManagerError):
            def __str__(self):
                raise RuntimeError("string conversion failed")

        class BrokenPreviewService:
            def preview(self, operation, packages):
                raise BrokenStringError()

        response_text = PackageService(BrokenPreviewService()).handle(self.make_request())
        response = json.loads(response_text)
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "preview_failed")
        self.assertEqual(response["error"]["message"], "package preview failed")
        self.assertNotIn("string conversion failed", response_text)

    def test_rejects_oversized_text_before_utf8_encoding(self):
        class OversizedText(str):
            def encode(self, *args, **kwargs):
                raise AssertionError("oversized input must be rejected before encoding")

        response = json.loads(
            PackageService(FakePreviewService()).handle(
                OversizedText("x" * (16 * 1024 + 1))
            )
        )
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "invalid_request")



if __name__ == "__main__":
    unittest.main()
