"""Unprivileged core for the Nexus package preview service.

This module is transport-neutral. A future D-Bus adapter must authenticate
its peer and enforce policy before invoking this handler. No package mutation
is exposed here.
"""
from __future__ import annotations

from dataclasses import asdict
import json
import unicodedata
import uuid
from typing import Any

from nexus.system.apt_preview import AptPreviewService, PackageManagerError
from nexus.system.package_protocol import (
    MAX_REQUEST_BYTES,
    PackagePreviewRequest,
    PackageProtocolError,
)


MAX_RESPONSE_BYTES = 64 * 1024
MAX_ERROR_MESSAGE_CHARS = 240


def _safe_error_message(message: str) -> str:
    """Keep untrusted protocol details from injecting terminal/UI controls."""
    safe_chars: list[str] = []
    # Bound scanning as well as output: a huge run of discarded controls or
    # whitespace must not force a full traversal of an adapter-supplied string.
    for char in message[: MAX_ERROR_MESSAGE_CHARS * 4]:
        category = unicodedata.category(char)
        if char.isspace():
            if safe_chars and safe_chars[-1] != " ":
                safe_chars.append(" ")
        elif category in {"Cc", "Cs"}:
            continue
        elif category == "Cf" and char not in {"\u200c", "\u200d"}:
            continue
        else:
            safe_chars.append(char)
        # Bound work and temporary memory even when an adapter supplies an
        # unexpectedly large exception message.
        if len(safe_chars) >= MAX_ERROR_MESSAGE_CHARS:
            break
    # Match str.split() semantics: no leading or trailing whitespace.
    return "".join(safe_chars).strip()[:MAX_ERROR_MESSAGE_CHARS]


def _safe_exception_message(exc: BaseException) -> str:
    """Format adapter exceptions without trusting custom __str__ methods."""
    try:
        message = str(exc)
    except Exception:
        return "package preview failed"
    return _safe_error_message(message)


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate keys while extracting IDs from untrusted requests."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


class PackageService:
    """Validate preview requests and return bounded, structured responses."""

    def __init__(self, preview_service: AptPreviewService | None = None) -> None:
        self._preview = preview_service if preview_service is not None else AptPreviewService()

    @staticmethod
    def _encode_response(payload: dict[str, Any]) -> str:
        encoded = json.dumps(
            payload, ensure_ascii=True, allow_nan=False,
            separators=(",", ":"), sort_keys=True
        )
        if len(encoded.encode("utf-8")) > MAX_RESPONSE_BYTES:
            raise PackageManagerError("package preview response exceeded the safety limit")
        return encoded

    def handle(self, message: str | bytes) -> str:
        """Handle exactly one preview request; never mutate package state."""
        request_id: str | None = None
        try:
            if isinstance(message, bytes):
                if len(message) > MAX_REQUEST_BYTES:
                    raise PackageProtocolError("request exceeds the size limit")
                try:
                    decoded = message.decode("utf-8", errors="strict")
                except UnicodeDecodeError as exc:
                    raise PackageProtocolError("request must be UTF-8") from exc
            elif isinstance(message, str):
                decoded = message
            else:
                raise PackageProtocolError("request must be text or UTF-8 bytes")
            if len(decoded) > MAX_REQUEST_BYTES:
                raise PackageProtocolError("request exceeds the size limit")
            try:
                encoded_size = len(decoded.encode("utf-8"))
            except UnicodeEncodeError as exc:
                raise PackageProtocolError("request must contain valid Unicode text") from exc
            if encoded_size > MAX_REQUEST_BYTES:
                raise PackageProtocolError("request exceeds the size limit")

            # Extract only a syntactically valid correlation ID for error replies.
            try:
                raw = json.loads(decoded, object_pairs_hook=_unique_json_object)
                candidate = raw.get("request_id") if isinstance(raw, dict) else None
                if isinstance(candidate, str):
                    try:
                        parsed_id = uuid.UUID(candidate)
                    except (ValueError, TypeError, AttributeError):
                        pass
                    else:
                        if str(parsed_id) == candidate:
                            request_id = candidate
            except (ValueError, RecursionError):
                pass

            request = PackagePreviewRequest.from_json(decoded)
            preview = self._preview.preview(request.operation, request.packages)
            return self._encode_response({
                "schema_version": 1,
                "request_id": request.request_id,
                "ok": True,
                "preview": {
                    "operation": preview.operation,
                    "requested": list(preview.requested),
                    "changes": [asdict(change) for change in preview.changes],
                    "summary": preview.summary,
                },
                "error": None,
            })
        except (PackageProtocolError, PackageManagerError) as exc:
            return self._encode_response({
                "schema_version": 1,
                "request_id": request_id,
                "ok": False,
                "preview": None,
                "error": {"code": "invalid_request" if isinstance(exc, PackageProtocolError)
                          else "preview_failed", "message": _safe_exception_message(exc)},
            })
        except Exception:
            # Do not leak adapter, subprocess, or implementation details to clients.
            return self._encode_response({
                "schema_version": 1,
                "request_id": request_id,
                "ok": False,
                "preview": None,
                "error": {
                    "code": "internal_error",
                    "message": "package preview service encountered an internal error",
                },
            })


def handle_preview_message(message: str | bytes) -> str:
    """Convenience entry point for adapters and tests."""
    return PackageService().handle(message)
