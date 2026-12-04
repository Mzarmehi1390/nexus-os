import json
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from nexus.intelligence.action_broker import ActionBroker, ActionError, create_default_broker


class ActionBrokerTests(unittest.TestCase):
    def payload(self, action="system.resources.read", arguments=None, **extra):
        data = {"version": 1, "action": action, "arguments": arguments or {}}
        data.update(extra)
        return json.dumps(data)

    def test_read_only_resource_action(self):
        result = create_default_broker().dispatch(self.payload())
        self.assertTrue(result["ok"])
        self.assertIn("MemTotal", result["result"]["memory_kib"])

    def test_unknown_action_is_rejected(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload("system.shell.execute"))

    def test_extra_fields_are_rejected(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload(untrusted=True))

    def test_duplicate_json_keys_are_rejected_at_every_object_level(self):
        payloads = (
            '{"version":1,"version":1,"action":"system.resources.read","arguments":{}}',
            '{"version":1,"action":"system.resources.read","action":"app.launch","arguments":{}}',
            '{"version":1,"action":"system.resources.read","arguments":{"x":1,"x":2}}',
        )
        for payload in payloads:
            with self.subTest(payload=payload), self.assertRaises(ActionError):
                create_default_broker().dispatch(payload)

    def test_non_standard_json_numbers_are_rejected(self):
        payload = '{"version":1,"action":"test.echo","arguments":{"value":NaN}}'
        broker = ActionBroker({"test.echo": lambda args: {"value": args["value"]}})
        with self.assertRaises(ActionError):
            broker.dispatch(payload)

    def test_oversized_payload_is_rejected_before_dispatch(self):
        broker = ActionBroker({"test.echo": lambda args: {"called": True}})
        payload = '{"version":1,"action":"test.echo","arguments":{"value":"' + ("x" * (64 * 1024)) + '"}}'
        with self.assertRaisesRegex(ActionError, "maximum allowed size"):
            broker.dispatch(payload)

    def test_non_string_payload_is_rejected(self):
        with self.assertRaisesRegex(ActionError, "JSON string"):
            ActionBroker.parse(None)

    def test_excessively_nested_json_is_rejected(self):
        payload = '{"version":1,"action":"test.echo","arguments":{"value":' + ("[" * 1500) + "0" + ("]" * 1500) + "}}"
        broker = ActionBroker({"test.echo": lambda args: {}})
        with self.assertRaises(ActionError):
            broker.dispatch(payload)

    def test_delimiters_inside_json_strings_do_not_count_toward_nesting(self):
        payload = self.payload("test.echo", {"value": "[" * 100})
        broker = ActionBroker({"test.echo": lambda args: {"value": args["value"]}})
        self.assertEqual(broker.dispatch(payload)["result"]["value"], "[" * 100)

    def test_escaped_quotes_and_backslashes_do_not_break_string_scanning(self):
        payload = self.payload("test.echo", {"value": 'escaped quote: " and bracket: ['})
        broker = ActionBroker({"test.echo": lambda args: {"value": args["value"]}})
        self.assertEqual(broker.dispatch(payload)["result"]["value"], 'escaped quote: " and bracket: [')

    def test_backslash_parity_preserves_json_string_boundaries(self):
        value = "literal backslash: \\\\ followed by quote: " + chr(34) + " and closing bracket: ]"
        payload = self.payload("test.echo", {"value": value})
        broker = ActionBroker({"test.echo": lambda args: {"value": args["value"]}})
        self.assertEqual(broker.dispatch(payload)["result"]["value"], value)

    def test_mismatched_json_delimiters_are_rejected(self):
        for payload in (
            '{"version":1,"action":"test.echo","arguments":{"value":[}}',
            '{"version":1,"action":"test.echo","arguments":{}}]',
            '{"version":1,"action":"test.echo","arguments":{"value":[1}',
        ):
            with self.subTest(payload=payload), self.assertRaises(ActionError):
                ActionBroker.parse(payload)

    def test_unterminated_json_strings_and_containers_are_rejected(self):
        for payload in (
            '{"version":1,"action":"test.echo","arguments":{"value":"unterminated}',
            '{"version":1,"action":"test.echo","arguments":{"value":[1,2}',
        ):
            with self.subTest(payload=payload), self.assertRaises(ActionError):
                ActionBroker.parse(payload)

    def test_json_nesting_limit_accepts_exactly_64_levels(self):
        # The root object and arguments object consume two levels.
        nested_value = "[" * 62 + "0" + "]" * 62
        payload = '{"version":1,"action":"test.echo","arguments":{"value":' + nested_value + "}}"
        broker = ActionBroker({"test.echo": lambda args: {"accepted": True}})
        self.assertTrue(broker.dispatch(payload)["result"]["accepted"])

    def test_json_nesting_limit_rejects_before_dispatch(self):
        payload = '{"version":1,"action":"test.echo","arguments":{"value":' + ("[" * 65) + "0" + ("]" * 65) + "}}"
        broker = ActionBroker({"test.echo": lambda args: {}})
        with self.assertRaisesRegex(ActionError, "nesting depth"):
            broker.dispatch(payload)

    def test_wrong_protocol_version_is_rejected(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload(version=2))

    def test_resource_action_rejects_arguments(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload(arguments={"path": "/etc/passwd"}))

    def test_no_handler_means_no_execution(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload("app.launch", {"desktop_id": "terminal"}))

    def test_handler_exception_is_wrapped_without_exposing_details(self):
        def fail(arguments):
            raise RuntimeError("private adapter detail")

        broker = ActionBroker({"test.echo": fail})
        with self.assertRaisesRegex(ActionError, "handler failed") as caught:
            broker.dispatch(self.payload("test.echo"))
        self.assertNotIn("private adapter detail", str(caught.exception))

    def test_handler_result_rejects_non_json_values(self):
        for value in (object(), float("nan"), float("inf")):
            broker = ActionBroker({"test.echo": lambda args, value=value: {"value": value}})
            with self.subTest(value=repr(value)), self.assertRaisesRegex(ActionError, "non-JSON"):
                broker.dispatch(self.payload("test.echo"))

    def test_handler_result_rejects_non_string_object_keys(self):
        results = (
            {1: "numeric key"},
            {"nested": {1: "numeric nested key"}},
            {1: "integer key", "1": "string key"},
        )
        for result in results:
            broker = ActionBroker({"test.echo": lambda args, result=result: result})
            with self.subTest(result=result), self.assertRaisesRegex(
                ActionError, "object keys must be strings"
            ):
                broker.dispatch(self.payload("test.echo"))

    def test_handler_result_accepts_shared_nested_objects(self):
        shared = {"value": "ok"}
        broker = ActionBroker({
            "test.echo": lambda args: {"first": shared, "second": shared}
        })
        result = broker.dispatch(self.payload("test.echo"))
        self.assertEqual(result["result"]["first"], {"value": "ok"})
        self.assertEqual(result["result"]["second"], {"value": "ok"})

    def test_handler_result_wraps_mapping_iteration_errors(self):
        from collections.abc import Mapping

        class BrokenMapping(Mapping):
            def __getitem__(self, key):
                raise KeyError(key)

            def __iter__(self):
                return iter(())

            def __len__(self):
                return 0

            def items(self):
                raise RuntimeError("private mapping detail")

        broker = ActionBroker({
            "test.echo": lambda args: {"nested": BrokenMapping()}
        })
        with self.assertRaisesRegex(ActionError, "non-JSON") as caught:
            broker.dispatch(self.payload("test.echo"))
        self.assertIsInstance(caught.exception.__cause__, RuntimeError)
        self.assertNotIn("private mapping detail", str(caught.exception))

    def test_handler_result_rejects_invalid_unicode(self):
        broker = ActionBroker({"test.echo": lambda args: {"value": chr(0xD800)}})
        with self.assertRaisesRegex(ActionError, "non-JSON"):
            broker.dispatch(self.payload("test.echo"))

    def test_handler_result_is_bounded(self):
        broker = ActionBroker({"test.echo": lambda args: {"value": "x" * (64 * 1024)}})
        with self.assertRaisesRegex(ActionError, "maximum allowed size"):
            broker.dispatch(self.payload("test.echo"))

    def test_handler_response_size_includes_protocol_envelope(self):
        action_name = "a" * 100
        broker = ActionBroker({action_name: lambda args: {"value": "x" * (64 * 1024 - 100)}})
        with self.assertRaisesRegex(ActionError, "response exceeds"):
            broker.dispatch(self.payload(action_name))

    def test_handler_response_rejects_excessive_json_nesting(self):
        nested = 0
        for _ in range(63):
            nested = [nested]
        broker = ActionBroker({"test.echo": lambda args: {"value": nested}})
        with self.assertRaisesRegex(ActionError, "nesting depth"):
            broker.dispatch(self.payload("test.echo"))

    def test_handler_result_is_normalized_to_json_values(self):
        broker = ActionBroker({"test.echo": lambda args: {"items": (1, 2)}})
        result = broker.dispatch(self.payload("test.echo"))
        self.assertEqual(result["result"], {"items": [1, 2]})

    def test_handler_can_be_registered_explicitly(self):
        broker = ActionBroker({"test.echo": lambda args: {"value": args["value"]}})
        self.assertEqual(broker.dispatch(self.payload("test.echo", {"value": "ok"}))["result"]["value"], "ok")

    def test_registration_rejects_empty_or_non_string_names(self):
        broker = ActionBroker()
        for name in ("", None, 7):
            with self.subTest(name=name), self.assertRaises(ActionError):
                broker.register(name, lambda args: {})

    def test_registration_rejects_non_callable_handlers(self):
        broker = ActionBroker()
        with self.assertRaisesRegex(ActionError, "must be callable"):
            broker.register("test.invalid", None)

    def test_constructor_rejects_non_callable_handlers(self):
        with self.assertRaisesRegex(ActionError, "must be callable"):
            ActionBroker({"test.invalid": None})

    def test_launcher_uses_only_trusted_argv(self):
        executable = os.path.abspath("/bin/echo")
        broker = create_default_broker(applications={"org.nexus.test": [executable, "fixed"]})
        with patch("nexus.intelligence.action_broker.subprocess.Popen") as popen:
            popen.return_value.pid = 42
            result = broker.dispatch(self.payload("app.launch", {"desktop_id": "org.nexus.test"}))
        self.assertEqual(result["result"]["pid"], 42)
        self.assertEqual(popen.call_args.args[0], [executable, "fixed"])
        self.assertTrue(popen.call_args.kwargs["close_fds"])
        fd = popen.call_args.kwargs["pass_fds"][0]
        self.assertEqual(popen.call_args.kwargs["executable"], f"/proc/self/fd/{fd}")
        self.assertFalse(os.path.exists(f"/proc/self/fd/{fd}"))

    def test_launcher_executes_pinned_binary_on_linux(self):
        import tempfile

        if not os.path.exists("/proc/self/fd"):
            self.skipTest("Linux procfs file descriptors are unavailable")
        with tempfile.TemporaryDirectory() as temporary:
            marker = os.path.join(temporary, "binary-ran")
            command = [os.path.realpath(sys.executable), "-c", "from pathlib import Path; Path(%r).write_text('ok')" % marker]
            broker = create_default_broker(applications={"org.nexus.binary": command})
            real_popen = subprocess.Popen
            processes = []

            def launch_and_wait(*args, **kwargs):
                process = real_popen(*args, **kwargs)
                processes.append(process)
                process.wait(timeout=5)
                return process

            with patch("nexus.intelligence.action_broker.subprocess.Popen", side_effect=launch_and_wait):
                broker.dispatch(self.payload("app.launch", {"desktop_id": "org.nexus.binary"}))
            self.assertEqual(processes[0].returncode, 0)
            with open(marker, encoding="utf-8") as stream:
                self.assertEqual(stream.read(), "ok")

    def test_launcher_executes_pinned_shebang_script_on_linux(self):
        import tempfile

        if not os.path.exists("/proc/self/fd"):
            self.skipTest("Linux procfs file descriptors are unavailable")
        with tempfile.TemporaryDirectory() as temporary:
            executable = os.path.join(temporary, "trusted-script")
            marker = os.path.join(temporary, "script-ran")
            with open(executable, "w", encoding="utf-8") as stream:
                stream.write("#!/bin/sh\nprintf nexus-script-ok > %r\n" % marker)
            os.chmod(executable, 0o755)
            broker = create_default_broker(applications={"org.nexus.script": [executable]})
            real_popen = subprocess.Popen
            processes = []

            def launch_and_wait(*args, **kwargs):
                process = real_popen(*args, **kwargs)
                processes.append(process)
                process.wait(timeout=5)
                return process

            with patch("nexus.intelligence.action_broker.subprocess.Popen", side_effect=launch_and_wait):
                broker.dispatch(self.payload("app.launch", {"desktop_id": "org.nexus.script"}))
            self.assertEqual(processes[0].returncode, 0)
            with open(marker, encoding="utf-8") as stream:
                self.assertEqual(stream.read(), "nexus-script-ok")

    def test_launcher_rejects_excessive_catalog_entries(self):
        catalog = {f"org.example.app{i}": ["/bin/echo"] for i in range(4097)}
        with self.assertRaisesRegex(ActionError, "entry limit"):
            create_default_broker(applications=catalog)

    def test_launcher_rejects_excessive_argument_count(self):
        command = ["/bin/echo"] + ["x"] * 64
        with self.assertRaisesRegex(ActionError, "argument count"):
            create_default_broker(applications={"org.example.test": command})

    def test_launcher_rejects_excessive_argument_length(self):
        with self.assertRaisesRegex(ActionError, "invalid argument"):
            create_default_broker(applications={"org.example.test": ["/bin/echo", "x" * 4097]})

    def test_launcher_rejects_excessive_total_argument_size(self):
        command = ["/bin/echo"] + ["x" * 1024] * 16
        with self.assertRaisesRegex(ActionError, "argument size"):
            create_default_broker(applications={"org.example.test": command})

    def test_launcher_rejects_executable_replaced_by_another_regular_file(self):
        import tempfile

        with tempfile.TemporaryDirectory() as temporary:
            executable = os.path.join(temporary, "trusted-app")
            with open(executable, "w", encoding="utf-8") as stream:
                stream.write("#!/bin/sh\nexit 0\n")
            os.chmod(executable, 0o755)
            broker = create_default_broker(
                applications={"org.nexus.test": [executable]}
            )
            replacement = os.path.join(temporary, "replacement-app")
            with open(replacement, "w", encoding="utf-8") as stream:
                stream.write("#!/bin/sh\nexit 99\n")
            os.chmod(replacement, 0o755)
            os.replace(replacement, executable)

            with patch("nexus.intelligence.action_broker.subprocess.Popen") as popen:
                with self.assertRaisesRegex(ActionError, "handler failed") as caught:
                    broker.dispatch(
                        self.payload("app.launch", {"desktop_id": "org.nexus.test"})
                    )

            self.assertIsInstance(caught.exception.__cause__, ActionError)
            self.assertRegex(str(caught.exception.__cause__), "changed after catalog creation")
            popen.assert_not_called()

    def test_launcher_rejects_executable_replaced_by_symlink(self):
        import tempfile

        with tempfile.TemporaryDirectory() as temporary:
            executable = os.path.join(temporary, "trusted-app")
            with open(executable, "w", encoding="utf-8") as stream:
                stream.write("#!/bin/sh\nexit 0\n")
            os.chmod(executable, 0o755)
            broker = create_default_broker(
                applications={"org.nexus.test": [executable]}
            )
            os.unlink(executable)
            os.symlink("/bin/echo", executable)
            with patch("nexus.intelligence.action_broker.subprocess.Popen") as popen:
                with self.assertRaisesRegex(ActionError, "handler failed") as caught:
                    broker.dispatch(
                        self.payload("app.launch", {"desktop_id": "org.nexus.test"})
                    )
            self.assertIsInstance(caught.exception.__cause__, ActionError)
            self.assertRegex(str(caught.exception.__cause__), "could not be started")
            popen.assert_not_called()

    def test_launcher_fails_closed_when_executable_is_replaced_by_non_executable_file(self):
        import tempfile

        with tempfile.TemporaryDirectory() as temporary:
            executable = os.path.join(temporary, "trusted-app")
            marker = os.path.join(temporary, "unexpected-run")
            with open(executable, "w", encoding="utf-8") as stream:
                stream.write("#!/bin/sh\nprintf unexpected > %r\n" % marker)
            os.chmod(executable, 0o755)
            broker = create_default_broker(
                applications={"org.nexus.test": [executable]}
            )
            os.unlink(executable)
            with open(executable, "w", encoding="utf-8") as stream:
                stream.write("this replacement must not execute")
            os.chmod(executable, 0o644)

            with self.assertRaisesRegex(ActionError, "handler failed") as caught:
                broker.dispatch(
                    self.payload("app.launch", {"desktop_id": "org.nexus.test"})
                )

            self.assertIsInstance(caught.exception.__cause__, ActionError)
            self.assertRegex(str(caught.exception.__cause__), "could not be started")
            self.assertFalse(os.path.exists(marker))

    def test_launcher_rejects_unknown_application(self):
        broker = create_default_broker(applications={"org.nexus.test": ["/bin/echo"]})
        with self.assertRaises(ActionError):
            broker.dispatch(self.payload("app.launch", {"desktop_id": "org.other"}))

    def test_launcher_rejects_model_supplied_command(self):
        broker = create_default_broker(applications={"org.nexus.test": ["/bin/echo"]})
        with self.assertRaises(ActionError):
            broker.dispatch(self.payload("app.launch", {"desktop_id": "org.nexus.test", "command": "echo"}))

    def test_catalog_requires_absolute_executable(self):
        with self.assertRaises(ActionError):
            create_default_broker(applications={"org.nexus.test": ["echo"]})

    def test_catalog_rejects_directory_as_executable(self):
        directory = os.path.abspath(os.path.dirname(__file__))
        with self.assertRaisesRegex(ActionError, "executable regular file"):
            create_default_broker(applications={"org.nexus.test": [directory]})

    def test_catalog_rejects_symlink_executable(self):
        import tempfile

        with tempfile.TemporaryDirectory() as temporary:
            executable = os.path.join(temporary, "executable-link")
            os.symlink("/bin/echo", executable)
            with self.assertRaisesRegex(ActionError, "executable regular file"):
                create_default_broker(
                    applications={"org.nexus.test": [executable]}
                )

    def test_catalog_rejects_missing_executable(self):
        missing = os.path.abspath(os.path.join(os.path.dirname(__file__), "missing-nexus-executable"))
        with self.assertRaisesRegex(ActionError, "executable is unavailable"):
            create_default_broker(applications={"org.nexus.test": [missing]})

    def test_catalog_rejects_non_executable_regular_file(self):
        import tempfile

        with tempfile.TemporaryDirectory() as temporary:
            executable = os.path.join(temporary, "not-executable")
            with open(executable, "w", encoding="utf-8") as stream:
                stream.write("not an executable")
            os.chmod(executable, 0o644)
            with self.assertRaisesRegex(ActionError, "executable regular file"):
                create_default_broker(
                    applications={"org.nexus.test": [executable]}
                )

    def test_launcher_rejects_invalid_unicode_in_trusted_arguments(self):
        with self.assertRaisesRegex(ActionError, "invalid Unicode"):
            create_default_broker(
                applications={"org.nexus.test": ["/bin/echo", chr(0xD800)]}
            )

    def test_theme_adapter_receives_validated_theme(self):
        seen = []
        broker = create_default_broker(theme_setter=lambda theme: seen.append(theme) or {"theme": theme})
        result = broker.dispatch(self.payload("settings.theme.set", {"theme": "dark"}))
        self.assertEqual(seen, ["dark"])
        self.assertEqual(result["result"]["theme"], "dark")

    def test_invalid_theme_is_rejected_before_adapter(self):
        seen = []
        broker = create_default_broker(theme_setter=lambda theme: seen.append(theme) or {})
        with self.assertRaises(ActionError):
            broker.dispatch(self.payload("settings.theme.set", {"theme": []}))
        self.assertEqual(seen, [])

    def test_theme_action_requires_desktop_adapter(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload("settings.theme.set", {"theme": "dark"}))


if __name__ == "__main__":
    unittest.main()
