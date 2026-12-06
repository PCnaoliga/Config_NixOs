import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import hdmi_resume as hdmi


class ConnectorTests(unittest.TestCase):
    def test_only_connected_enabled_target_is_selected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertFalse(hdmi.output_ready(root))
            connector = root / "card0-HDMI-A-2"
            connector.mkdir()
            (connector / "status").write_text("connected\n")
            self.assertFalse(hdmi.output_ready(root))
            (connector / "enabled").write_text("disabled\n")
            self.assertFalse(hdmi.output_ready(root))
            (connector / "enabled").write_text("enabled\n")
            self.assertTrue(hdmi.output_ready(root))
            (connector / "status").write_text("disconnected\n")
            self.assertFalse(hdmi.output_ready(root))
            connector.rename(root / "card0-HDMI-A-1")
            self.assertFalse(hdmi.output_ready(root))


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_sequence_only_touches_target_via_dpms(self):
        with (
            patch.object(hdmi, "output_ready", return_value=True),
            patch.object(hdmi, "send", new_callable=AsyncMock, return_value=True) as send,
            patch.object(hdmi.asyncio, "sleep", new_callable=AsyncMock) as sleep,
        ):
            await hdmi.recover()
            self.assertEqual(
                [call.args for call in send.await_args_list],
                [("dpms-off",), ("dpms-on",)],
            )
            self.assertEqual([call.args for call in sleep.await_args_list], [(2,), (2,)])

    async def test_unplugged_or_disabled_output_is_not_touched(self):
        with (
            patch.object(hdmi, "output_ready", return_value=False),
            patch.object(hdmi, "send", new_callable=AsyncMock) as send,
            patch.object(hdmi.asyncio, "sleep", new_callable=AsyncMock),
        ):
            await hdmi.recover()
            send.assert_not_awaited()

    async def test_failed_off_still_attempts_on(self):
        with (
            patch.object(hdmi, "output_ready", return_value=True),
            patch.object(hdmi, "send", new_callable=AsyncMock, side_effect=[False, True]) as send,
            patch.object(hdmi.asyncio, "sleep", new_callable=AsyncMock),
        ):
            await hdmi.recover()
            self.assertEqual(send.await_count, 2)
            self.assertEqual(send.await_args.args, ("dpms-on",))

    async def test_cancel_during_off_interval_still_restores_power(self):
        with (
            patch.object(hdmi, "output_ready", return_value=True),
            patch.object(hdmi, "send", new_callable=AsyncMock, return_value=True) as send,
            patch.object(
                hdmi.asyncio, "sleep", new_callable=AsyncMock,
                side_effect=[None, asyncio.CancelledError()],
            ),
        ):
            with self.assertRaises(asyncio.CancelledError):
                await hdmi.recover()
            self.assertEqual(send.await_args.args, ("dpms-on",))

    async def test_errors_do_not_stop_listener(self):
        with (
            patch.object(hdmi, "recover", new_callable=AsyncMock, side_effect=TimeoutError()),
            self.assertLogs(hdmi.LOG, level="ERROR"),
        ):
            await hdmi.safe_recover()

    async def test_only_sleep_then_resume_triggers_one_recovery(self):
        with patch.object(hdmi, "safe_recover", new_callable=AsyncMock) as recover:
            listener = hdmi.SleepListener()
            listener.prepare_for_sleep(False)
            self.assertIsNone(listener.pending)
            listener.prepare_for_sleep(True)
            self.assertIsNone(listener.pending)
            listener.prepare_for_sleep(False)
            pending = listener.pending
            listener.prepare_for_sleep(False)
            self.assertIs(listener.pending, pending)
            await pending
            recover.assert_awaited_once()
            listener.prepare_for_sleep(True)
            listener.prepare_for_sleep(False)
            await listener.pending
            self.assertEqual(recover.await_count, 2)
            await listener.close()

    async def test_shutdown_cancels_pending_recovery(self):
        started = asyncio.Event()
        finished = asyncio.Event()

        async def waiting_recovery():
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                finished.set()

        with patch.object(hdmi, "safe_recover", side_effect=waiting_recovery):
            listener = hdmi.SleepListener()
            listener.prepare_for_sleep(True)
            listener.prepare_for_sleep(False)
            await started.wait()
            await listener.close()
            self.assertTrue(finished.is_set())


if __name__ == "__main__":
    unittest.main()
