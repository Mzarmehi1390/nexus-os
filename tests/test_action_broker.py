import json
import unittest

from nexus.intelligence.action_broker import ActionBroker, ActionError, create_default_broker


class ActionBrokerTests(unittest.TestCase):
    def payload(self, action="system.resources.read", arguments=None, **extra):
        data = {"version": 1, "action": action, "arguments": arguments or {}}
        data.update(extra)
        return json.dumps(data)

    def test_read_only_resource_action_is_registered(self):
        result = create_default_broker().dispatch(self.payload())
        self.assertTrue(result["ok"])
        self.assertIn("MemTotal", result["result"]["memory_kib"])

    def test_unknown_action_is_rejected(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload("system.shell.execute"))

    def test_extra_fields_are_rejected(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload(untrusted=True))

    def test_wrong_protocol_version_is_rejected(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload(version=2))

    def test_resource_action_rejects_arguments(self):
        with self.assertRaises(ActionError):
            create_default_broker().dispatch(self.payload(arguments={"path": "/etc/shadow"}))

    def test_no_handler_means_no_execution(self):
        broker = ActionBroker()
        with self.assertRaises(ActionError):
            broker.dispatch(self.payload("app.launch", {"desktop_id": "terminal"}))

    def test_handler_can_be_registered_explicitly(self):
        broker = ActionBroker({"test.echo": lambda args: {"value": args["value"]}})
        result = broker.dispatch(self.payload("test.echo", {"value": "safe"}))
        self.assertEqual(result["result"]["value"], "safe")


if __name__ == "__main__":
    unittest.main()
