import os
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch
from dataclasses import replace

from core.command_admission import DurableReplayLedger, admit_signed_command
from core.command_security import SignedCommand, sign

KEY = b"test-device-secret-32-byte-minimum-abc"


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp.name, "replay.sqlite")
        self.ledger = DurableReplayLedger(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def command(self, action="get_battery", args=None, issued_at=1000, command_id="id-1"):
        cmd = SignedCommand(command_id, issued_at, action, {} if args is None else args, "")
        return replace(cmd, signature=sign(cmd, KEY))

    def check(self, cmd=None, **kwargs):
        return admit_signed_command(
            self.command() if cmd is None else cmd,
            device_id=kwargs.pop("device_id", "pixel-caiman"),
            device_key=kwargs.pop("device_key", KEY),
            transport_authenticated=kwargs.pop("transport_authenticated", True),
            ledger=kwargs.pop("ledger", self.ledger),
            now=kwargs.pop("now", 1001),
        )

    def test_ledger_connections_closed_after_init_and_reservations(self):
        real_connect = sqlite3.connect
        connections = []

        class TrackedConnection(sqlite3.Connection):
            was_closed = False

            def close(self):
                self.was_closed = True
                return super().close()

        def tracked_connect(*args, **kwargs):
            db = real_connect(*args, factory=TrackedConnection, **kwargs)
            connections.append(db)
            return db

        with patch("core.command_admission.sqlite3.connect", side_effect=tracked_connect):
            ledger = DurableReplayLedger(self.path)
            self.assertTrue(ledger.reserve("device", "id", 1000))
            self.assertFalse(ledger.reserve("device", "id", 1000))
        self.assertEqual(len(connections), 3)
        self.assertTrue(all(db.was_closed for db in connections))

    def test_commit_failure_before_and_after_preserves_error(self):
        for after in (False, True):
            with self.subTest(after=after):
                command_id = "fault-" + str(after)
                original = sqlite3.OperationalError("commit acknowledgement failure")
                class FaultConnection(sqlite3.Connection):
                    closed = False
                    def execute(self, sql, *args):
                        if sql == "COMMIT":
                            if after:
                                super().execute(sql, *args)
                            raise original
                        return super().execute(sql, *args)
                    def close(self):
                        self.closed = True
                        super().close()
                db = sqlite3.connect(self.path, isolation_level=None,
                                     factory=FaultConnection)
                with patch.object(self.ledger, "_connect", return_value=db):
                    with self.assertRaises(sqlite3.OperationalError) as caught:
                        self.ledger.reserve("device", command_id, 1000)
                self.assertTrue(db.closed)
                reopened = DurableReplayLedger(self.path)
                self.assertEqual(reopened.reserve("device", command_id, 1000),
                                 not after)
                self.assertFalse(reopened.reserve("device", command_id, 1000))
                self.assertIs(caught.exception, original)

    def test_valid_battery_command(self):
        self.assertEqual(self.check().reason, "ADMITTED_NO_EXECUTION")

    def test_replay_blocked(self):
        self.assertTrue(self.check().admitted)
        self.assertFalse(self.check().admitted)

    def test_replay_survives_restart(self):
        self.assertTrue(self.check().admitted)
        self.assertFalse(self.check(ledger=DurableReplayLedger(self.path)).admitted)

    def test_untrusted_transport(self):
        self.assertEqual(self.check(transport_authenticated=False).reason, "UNAUTHENTICATED")

    def test_device_key_mismatch(self):
        self.assertEqual(self.check(device_key=b"z" * 32).reason, "BAD_SIGNATURE")

    def test_tampering(self):
        self.assertEqual(self.check(replace(self.command(), action="root_shell")).reason, "BAD_SIGNATURE")

    def test_unknown_action(self):
        self.assertFalse(self.check(self.command(action="root_shell")).admitted)

    def test_expired(self):
        self.assertEqual(self.check(now=2000).reason, "EXPIRED_OR_FUTURE")

    def test_future(self):
        self.assertEqual(self.check(self.command(issued_at=2000)).reason, "EXPIRED_OR_FUTURE")

    def test_invalid_device(self):
        self.assertEqual(self.check(device_id="../other").reason, "INVALID_DEVICE")

    def test_nan_payload_rejected(self):
        self.assertEqual(self.check(self.command(args={"bad": float("nan")})).reason, "INVALID_PAYLOAD")

    def test_non_string_json_object_key_rejected(self):
        cmd = self.command(args={"nested": {1: "not-a-json-object-key"}})
        self.assertEqual(self.check(cmd).reason, "INVALID_PAYLOAD")

    def test_python_tuple_rejected_as_non_json_container(self):
        cmd = self.command(args={"items": ("one", "two")})
        self.assertEqual(self.check(cmd).reason, "INVALID_PAYLOAD")

    def test_excessive_json_depth_rejected(self):
        nested = "leaf"
        for _ in range(33):
            nested = {"child": nested}
        cmd = self.command(args={"nested": nested})
        self.assertEqual(self.check(cmd).reason, "INVALID_PAYLOAD")

    def test_excessive_json_node_count_rejected(self):
        cmd = self.command(args={"items": ["x"] * 4096})
        self.assertEqual(self.check(cmd).reason, "INVALID_PAYLOAD")

    def test_excessive_json_text_budget_rejected(self):
        cmd = self.command(args={"padding": "x" * 16385})
        self.assertEqual(self.check(cmd).reason, "INVALID_PAYLOAD")

    def test_oversized_action_name_rejected(self):
        cmd = self.command(action="x" * 129)
        self.assertEqual(self.check(cmd).reason, "INVALID_PAYLOAD")

    def test_valid_nested_json_values_are_accepted(self):
        cmd = self.command(args={"items": ["one", {"enabled": True, "count": 2, "ratio": 1.5, "empty": None}]})
        self.assertTrue(self.check(cmd).admitted)

    def test_large_payload_rejected(self):
        self.assertEqual(self.check(self.command(args={"padding": "x" * 9000})).reason, "PAYLOAD_TOO_LARGE")

    def test_missing_package_rejected(self):
        self.assertFalse(self.check(self.command(action="open_app", args={})).admitted)

    def test_valid_app_package(self):
        self.assertTrue(self.check(self.command(action="open_app", args={"packageName": "com.android.settings"})).admitted)

    def test_capacity_fail_closed(self):
        small = DurableReplayLedger(os.path.join(self.temp.name, "small.sqlite"), max_entries=1)
        self.assertTrue(self.check(ledger=small).admitted)
        self.assertEqual(self.check(self.command(command_id="id-2"), ledger=small).reason, "REPLAY_OR_CAPACITY")

    def test_concurrent_replay_only_one_wins(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.check(), range(8)))
        self.assertEqual(sum(result.admitted for result in results), 1)

    def test_separate_devices_have_separate_replay_namespaces(self):
        self.assertTrue(self.check().admitted)
        other_key = b"another-independent-device-key-32-bytes"
        other = self.command()
        other = replace(other, signature=sign(other, other_key))
        self.assertTrue(self.check(other, device_id="pixel-two", device_key=other_key).admitted)

    def test_database_unavailable_fails_closed(self):
        self.ledger.path = os.path.join(self.temp.name, "missing", "db.sqlite")
        self.assertEqual(self.check().reason, "LEDGER_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
