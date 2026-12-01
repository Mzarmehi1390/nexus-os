"""Nexus Intelligence action broker: validate typed actions before dispatch.

The broker deliberately has no shell interface and grants no implicit privileges.
Platform integrations must inject narrowly-scoped handlers.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any, Callable, Mapping


class ActionError(ValueError):
    """Raised when an action is malformed, unsupported, or unauthorized."""


@dataclass(frozen=True)
class Action:
    version: int
    name: str
    arguments: Mapping[str, Any]


Handler = Callable[[Mapping[str, Any]], Mapping[str, Any]]


class ActionBroker:
    """Small allowlist-based dispatcher; handlers own their own safe execution."""

    def __init__(self, handlers: Mapping[str, Handler] | None = None) -> None:
        self._handlers = dict(handlers or {})

    def register(self, name: str, handler: Handler) -> None:
        if not name or name in self._handlers:
            raise ActionError("Action name is empty or already registered")
        self._handlers[name] = handler

    @staticmethod
    def parse(payload: str) -> Action:
        try:
            data = json.loads(payload)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ActionError("Payload must be valid JSON") from exc

        if not isinstance(data, dict):
            raise ActionError("Payload must be a JSON object")
        if set(data) != {"version", "action", "arguments"}:
            raise ActionError("Payload must contain only version, action, arguments")
        if type(data["version"]) is not int or data["version"] != 1:
            raise ActionError("Unsupported action protocol version")
        if not isinstance(data["action"], str) or not data["action"]:
            raise ActionError("Action name must be a non-empty string")
        if not isinstance(data["arguments"], dict):
            raise ActionError("Action arguments must be an object")

        return Action(1, data["action"], data["arguments"])

    def dispatch(self, payload: str) -> Mapping[str, Any]:
        action = self.parse(payload)
        handler = self._handlers.get(action.name)
        if handler is None:
            raise ActionError(f"Unsupported action: {action.name}")
        result = handler(action.arguments)
        if not isinstance(result, Mapping):
            raise ActionError("Action handler returned an invalid result")
        return {"ok": True, "action": action.name, "result": dict(result)}


def read_system_resources(arguments: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return a small, read-only resource snapshot from Linux procfs."""
    if arguments:
        raise ActionError("system.resources.read accepts no arguments")

    memory: dict[str, int] = {}
    try:
        with open("/proc/meminfo", encoding="ascii") as stream:
            for line in stream:
                key, separator, value = line.partition(":")
                if separator and key in {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}:
                    fields = value.split()
                    if fields and fields[0].isdigit():
                        memory[key] = int(fields[0])  # Linux reports kB here.
    except OSError as exc:
        raise ActionError("System memory information is unavailable") from exc

    if "MemTotal" not in memory or "MemAvailable" not in memory:
        raise ActionError("System memory information is incomplete")
    return {"memory_kib": memory}


def create_default_broker() -> ActionBroker:
    """Create the intentionally small initial allowlist."""
    return ActionBroker({"system.resources.read": read_system_resources})
