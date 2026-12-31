"""Unit tests for GarminClient datetime parsing and formatting."""

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from src.garmin_client import GarminClient, format_local_datetime, parse_activity_datetime


class TestGarminClientUtils(unittest.TestCase):
    def test_parse_iso_string(self):
        dt = parse_activity_datetime("2026-10-12T14:30:00Z")
        self.assertIsNotNone(dt)
        self.assertEqual(dt.year, 2026)
        self.assertEqual(dt.month, 10)
        self.assertEqual(dt.day, 12)
        self.assertEqual(dt.hour, 14)
        self.assertEqual(dt.minute, 30)
        self.assertEqual(dt.tzinfo, timezone.utc)

    def test_parse_numeric_epoch(self):
        # 1700000000 = 2023-11-14T22:13:20Z
        dt = parse_activity_datetime(1700000000)
        self.assertIsNotNone(dt)
        self.assertEqual(dt.year, 2023)

        # Milliseconds
        dt_ms = parse_activity_datetime(1700000000000)
        self.assertIsNotNone(dt_ms)
        self.assertEqual(dt_ms.year, 2023)

    def test_parse_dict_datetime(self):
        dt = parse_activity_datetime({"iso": "2026-10-18T10:00:00Z"})
        self.assertIsNotNone(dt)
        self.assertEqual(dt.year, 2026)
        self.assertEqual(dt.month, 10)
        self.assertEqual(dt.day, 18)

    def test_format_local_datetime(self):
        res = format_local_datetime("2026-10-12T14:30:00Z")
        self.assertTrue(len(res) > 0)
        self.assertNotIn("T", res)


class TestGarminClientAuth(unittest.TestCase):
    def test_authenticate_dumps_tokens_via_modern_client(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            token_dir = Path(tmpdir)
            expected_file = str(token_dir / "garmin_tokens.json")

            cached_stub = SimpleNamespace(login=MagicMock(side_effect=Exception("no cache")))
            creds_stub = SimpleNamespace(
                login=MagicMock(),
                client=SimpleNamespace(dump=MagicMock()),
            )

            def garmin_factory(*args):
                return creds_stub if args else cached_stub

            with patch("garminconnect.Garmin", side_effect=garmin_factory):
                client = GarminClient(username="u@example.com", password="pw", token_dir=token_dir)
                self.assertTrue(client.authenticate())

            creds_stub.login.assert_called_once()
            creds_stub.client.dump.assert_called_once_with(expected_file)

    def test_authenticate_dumps_tokens_via_legacy_garth(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            token_dir = Path(tmpdir)
            expected_file = str(token_dir / "garmin_tokens.json")

            cached_stub = SimpleNamespace(login=MagicMock(side_effect=Exception("no cache")))
            creds_stub = SimpleNamespace(
                login=MagicMock(),
                garth=SimpleNamespace(dump=MagicMock()),
            )

            def garmin_factory(*args):
                return creds_stub if args else cached_stub

            with patch("garminconnect.Garmin", side_effect=garmin_factory):
                client = GarminClient(username="u@example.com", password="pw", token_dir=token_dir)
                self.assertTrue(client.authenticate())

            creds_stub.login.assert_called_once()
            creds_stub.garth.dump.assert_called_once_with(expected_file)

    def test_authenticate_falls_back_on_legacy_cached_token(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            token_dir = Path(tmpdir)
            token_file = token_dir / "garmin_tokens.json"
            token_file.write_text('{"oauth1_token": "legacy"}')

            cached_stub = SimpleNamespace(
                login=MagicMock(side_effect=Exception("incompatible legacy token format")),
                client=SimpleNamespace(
                    load=MagicMock(side_effect=Exception("invalid format")),
                ),
            )
            creds_stub = SimpleNamespace(
                login=MagicMock(),
                client=SimpleNamespace(dump=MagicMock()),
            )

            def garmin_factory(*args):
                return creds_stub if args else cached_stub

            with patch("garminconnect.Garmin", side_effect=garmin_factory):
                client = GarminClient(username="u@example.com", password="pw", token_dir=token_dir)
                self.assertTrue(client.authenticate())

            cached_stub.login.assert_called_once()
            creds_stub.login.assert_called_once()
            creds_stub.client.dump.assert_called_once_with(str(token_file))


if __name__ == "__main__":
    unittest.main()
