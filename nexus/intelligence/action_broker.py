"""Nexus Intelligence: typed, allowlisted desktop action broker."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
import re
import subprocess
import stat
from typing import Any, Callable, Mapping, Sequence


class ActionError(ValueError):
    """Malformed, unsupported, or unauthorized action."""


@dataclass(frozen=True)
class Action:
    version: int
    name: str
    arguments: Mapping[str, Any]


Handler = Callable[[Mapping[str, Any]], Mapping[str, Any]]
ThemeSetter = Callable[[str], Mapping[str, Any]]
_DESKTOP_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_MAX_PAYLOAD_BYTES = 64 * 1024
_MAX_APPLICATIONS = 4096
_MAX_ARGV_ITEMS = 64
_MAX_ARG_LENGTH = 4096
_MAX_ARGV_BYTES = 16 * 1024


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate keys instead of accepting parser-dependent overrides."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ActionError("JSON objects must not contain duplicate keys")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ActionError(f"Non-standard JSON constant is not allowed: {value}")


def _validate_json_object_keys(value: Any) -> None:
    """Reject mapping keys that JSON would silently coerce to strings."""
    pending = [value]
    visited: set[int] = set()
    while pending:
        current = pending.pop()
        if isinstance(current, Mapping):
            identity = id(current)
            if identity in visited:
                continue
            visited.add(identity)
            for key, child in current.items():
                if not isinstance(key, str):
                    raise ActionError("Handler result object keys must be strings")
                pending.append(child)
        elif isinstance(current, (list, tuple)):
            identity = id(current)
            if identity in visited:
                continue
            visited.add(identity)
            pending.extend(current)


def _validate_json_nesting(payload: str) -> None:
    """Bound structural JSON nesting without counting delimiters inside strings."""
    stack: list[str] = []
    in_string = False
    escaped = False
    matching = {"]": "[", "}": "{"}
    for character in payload:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            in_string = True
        elif character in "[{":
            stack.append(character)
            if len(stack) > 64:
                raise ActionError("Payload exceeds the maximum JSON nesting depth")
        elif character in "]}":
            if not stack or stack.pop() != matching[character]:
                raise ActionError("Payload contains mismatched JSON delimiters")
    if in_string or stack:
        raise ActionError("Payload contains an unterminated JSON string or structure")


class ActionBroker:
    """Dispatch only explicitly registered handlers; never execute model shell text."""

    def __init__(self, handlers: Mapping[str, Handler] | None = None) -> None:
        self._handlers: dict[str, Handler] = {}
        for name, handler in (handlers or {}).items():
            self.register(name, handler)

    def register(self, name: str, handler: Handler) -> None:
        if not isinstance(name, str) or not name:
            raise ActionError("Action name must be a non-empty string")
        if not callable(handler):
            raise ActionError("Action handler must be callable")
        if name in self._handlers:
            raise ActionError("Action name is already registered")
        self._handlers[name] = handler

    @staticmethod
    def parse(payload: str) -> Action:
        if not isinstance(payload, str):
            raise ActionError("Payload must be a JSON string")
        try:
            payload_size = len(payload.encode("utf-8"))
        except UnicodeEncodeError as exc:
            raise ActionError("Payload must contain valid Unicode text") from exc
        if payload_size > _MAX_PAYLOAD_BYTES:
            raise ActionError("Payload exceeds the maximum allowed size")
        _validate_json_nesting(payload)
        try:
            data = json.loads(payload, object_pairs_hook=_unique_json_object, parse_constant=_reject_json_constant)
        except (RecursionError, json.JSONDecodeError) as exc:
            raise ActionError("Payload must be valid, reasonably nested JSON") from exc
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
        try:
            result = handler(action.arguments)
        except Exception as exc:
            raise ActionError("Action handler failed") from exc
        if not isinstance(result, Mapping):
            raise ActionError("Action handler returned an invalid result")
        try:
            normalized_result = dict(result)
            _validate_json_object_keys(normalized_result)
            response = {"ok": True, "action": action.name, "result": normalized_result}
            serialized = json.dumps(
                response, allow_nan=False, ensure_ascii=False, separators=(",", ":")
            )
            if len(serialized.encode("utf-8")) > _MAX_PAYLOAD_BYTES:
                raise ActionError("Action handler response exceeds the maximum allowed size")
            _validate_json_nesting(serialized)
            safe_response = json.loads(serialized, object_pairs_hook=_unique_json_object)
        except ActionError:
            raise
        except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
            raise ActionError("Action handler returned a non-JSON result") from exc
        return safe_response


def read_system_resources(arguments: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return a read-only memory snapshot from Linux procfs."""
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
                        memory[key] = int(fields[0])
    except OSError as exc:
        raise ActionError("System memory information is unavailable") from exc
    if "MemTotal" not in memory or "MemAvailable" not in memory:
        raise ActionError("System memory information is incomplete")
    return {"memory_kib": memory}


def make_application_launcher(catalog: Mapping[str, Sequence[str]]) -> Handler:
    """Create a launcher from trusted desktop-ID -> fixed argv configuration."""
    if not isinstance(catalog, Mapping) or len(catalog) > _MAX_APPLICATIONS:
        raise ActionError("Application catalog exceeds the supported entry limit")
    trusted: dict[str, tuple[tuple[str, ...], tuple[int, int]]] = {}
    for desktop_id, command in catalog.items():
        if not isinstance(desktop_id, str) or not _DESKTOP_ID.fullmatch(desktop_id):
            raise ActionError("Invalid desktop application ID in trusted catalog")
        if not isinstance(command, (list, tuple)) or not command:
            raise ActionError("Application command must be a non-empty argument list")
        argv = tuple(command)
        if not argv or len(argv) > _MAX_ARGV_ITEMS:
            raise ActionError("Application command exceeds the supported argument count")
        if any(
            not isinstance(part, str) or not part or "\x00" in part
            or len(part) > _MAX_ARG_LENGTH
            for part in argv
        ):
            raise ActionError("Application command contains an invalid argument")
        try:
            argv_size = sum(len(part.encode("utf-8")) for part in argv)
        except UnicodeEncodeError as exc:
            raise ActionError("Application command contains invalid Unicode") from exc
        if argv_size > _MAX_ARGV_BYTES:
            raise ActionError("Application command exceeds the supported argument size")
        if not os.path.isabs(argv[0]):
            raise ActionError("Application executable must be an executable absolute path")
        try:
            executable_info = os.lstat(argv[0])
        except OSError as exc:
            raise ActionError("Application executable is unavailable") from exc
        if not stat.S_ISREG(executable_info.st_mode) or not os.access(argv[0], os.X_OK):
            raise ActionError("Application executable must be an executable regular file")
        trusted[desktop_id] = (argv, (executable_info.st_dev, executable_info.st_ino))

    def launch(arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        if set(arguments) != {"desktop_id"}:
            raise ActionError("app.launch requires only desktop_id")
        desktop_id = arguments["desktop_id"]
        if not isinstance(desktop_id, str) or not _DESKTOP_ID.fullmatch(desktop_id):
            raise ActionError("Invalid desktop application ID")
        entry = trusted.get(desktop_id)
        if entry is None:
            raise ActionError("Application is not in the trusted launch catalog")
        command, expected_identity = entry
        executable_fd = -1
        try:
            executable_fd = os.open(
                command[0],
                os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
            )
            executable_info = os.fstat(executable_fd)
            if not stat.S_ISREG(executable_info.st_mode):
                raise ActionError("Application executable must be an executable regular file")
            if (executable_info.st_dev, executable_info.st_ino) != expected_identity:
                raise ActionError("Application executable changed after catalog creation")
            process = subprocess.Popen(
                list(command),
                executable=f"/proc/self/fd/{executable_fd}",
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                close_fds=True, pass_fds=(executable_fd,),
                start_new_session=True,
            )
        except ActionError:
            raise
        except OSError as exc:
            raise ActionError("Application could not be started") from exc
        finally:
            if executable_fd >= 0:
                os.close(executable_fd)
        return {"desktop_id": desktop_id, "pid": process.pid}

    return launch


def make_theme_setter(setter: ThemeSetter) -> Handler:
    """Validate theme input before calling a trusted desktop settings adapter."""
    def set_theme(arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        if set(arguments) != {"theme"}:
            raise ActionError("settings.theme.set requires only theme")
        theme = arguments["theme"]
        if not isinstance(theme, str) or theme not in {"light", "dark", "system"}:
            raise ActionError("Theme must be light, dark, or system")
        result = setter(theme)
        if not isinstance(result, Mapping):
            raise ActionError("Theme adapter returned an invalid result")
        return dict(result)
    return set_theme


def create_default_broker(
    applications: Mapping[str, Sequence[str]] | None = None,
    theme_setter: ThemeSetter | None = None,
) -> ActionBroker:
    """Create the allowlist; desktop actions require trusted platform adapters."""
    handlers: dict[str, Handler] = {"system.resources.read": read_system_resources}
    if applications is not None:
        handlers["app.launch"] = make_application_launcher(applications)
    if theme_setter is not None:
        handlers["settings.theme.set"] = make_theme_setter(theme_setter)
    return ActionBroker(handlers)
