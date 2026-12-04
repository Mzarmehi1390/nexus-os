"""Strict JSON protocol for unprivileged Nexus package-service clients.

This protocol intentionally exposes previews only. It carries no executable,
filesystem path, repository, environment, or arbitrary APT argument fields.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
import uuid
from typing import Any


PROTOCOL_VERSION = 1
MAX_REQUEST_BYTES = 16 * 1024
MAX_PACKAGES = 32
_PACKAGE_NAME = re.compile(r"[a-z0-9][a-z0-9+.-]{0,127}\Z")


class PackageProtocolError(ValueError):
    """Malformed or unsupported package-service message."""


def _reject_nonstandard_constant(value: str) -> None:
    """Reject JavaScript-style NaN and Infinity tokens, which are not JSON."""
    raise PackageProtocolError(f"non-standard JSON constant: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PackageProtocolError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


@dataclass(frozen=True)
class PackagePreviewRequest:
    request_id: str
    operation: str
    packages: tuple[str, ...]

    def __post_init__(self) -> None:
        try:
            parsed_id = uuid.UUID(self.request_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise PackageProtocolError("request_id must be a UUID") from exc
        if str(parsed_id) != self.request_id:
            raise PackageProtocolError("request_id must use canonical UUID form")
        if not isinstance(self.operation, str) or self.operation not in {"install", "remove"}:
            raise PackageProtocolError("operation must be install or remove")
        if not isinstance(self.packages, tuple) or not 1 <= len(self.packages) <= MAX_PACKAGES:
            raise PackageProtocolError(f"packages must contain 1..{MAX_PACKAGES} names")
        if any(not isinstance(package, str) or not _PACKAGE_NAME.fullmatch(package)
               for package in self.packages):
            raise PackageProtocolError("invalid Debian package name")
        if len(set(self.packages)) != len(self.packages):
            raise PackageProtocolError("duplicate package names are not allowed")

    def to_json(self) -> str:
        payload = {
            "schema_version": PROTOCOL_VERSION,
            "request_id": self.request_id,
            "action": "preview",
            "operation": self.operation,
            "packages": list(self.packages),
        }
        encoded = json.dumps(payload, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
        if len(encoded.encode("utf-8")) > MAX_REQUEST_BYTES:
            raise PackageProtocolError("request exceeds the size limit")
        return encoded

    @classmethod
    def from_json(cls, message: str | bytes) -> "PackagePreviewRequest":
        if isinstance(message, bytes):
            if len(message) > MAX_REQUEST_BYTES:
                raise PackageProtocolError("request exceeds the size limit")
            try:
                message = message.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise PackageProtocolError("request must be UTF-8") from exc
        elif not isinstance(message, str):
            raise PackageProtocolError("request must be text or UTF-8 bytes")
        if len(message) > MAX_REQUEST_BYTES:
            raise PackageProtocolError("request exceeds the size limit")
        try:
            encoded_size = len(message.encode("utf-8"))
        except UnicodeEncodeError as exc:
            raise PackageProtocolError("request must contain valid Unicode text") from exc
        if encoded_size > MAX_REQUEST_BYTES:
            raise PackageProtocolError("request exceeds the size limit")
        try:
            payload = json.loads(
                message,
                object_pairs_hook=_unique_object,
                parse_constant=_reject_nonstandard_constant,
            )
        except PackageProtocolError:
            raise
        except (ValueError, RecursionError) as exc:
            raise PackageProtocolError("request is not valid bounded JSON") from exc
        if not isinstance(payload, dict):
            raise PackageProtocolError("request must be a JSON object")
        expected = {"schema_version", "request_id", "action", "operation", "packages"}
        if set(payload) != expected:
            raise PackageProtocolError("request contains missing or unsupported fields")
        if type(payload["schema_version"]) is not int or payload["schema_version"] != PROTOCOL_VERSION:
            raise PackageProtocolError("unsupported protocol version")
        if payload["action"] != "preview":
            raise PackageProtocolError("only preview requests are supported")
        if not isinstance(payload["request_id"], str):
            raise PackageProtocolError("request_id must be a string")
        if not isinstance(payload["operation"], str):
            raise PackageProtocolError("operation must be a string")
        packages = payload["packages"]
        if not isinstance(packages, list) or any(not isinstance(item, str) for item in packages):
            raise PackageProtocolError("packages must be an array of strings")
        return cls(payload["request_id"], payload["operation"], tuple(packages))
