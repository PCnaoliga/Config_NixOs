"""Recover the tested HDMI output after login1 announces a completed sleep."""

import asyncio
import logging
import signal
from pathlib import Path

from dbus_next import BusType
from dbus_next.aio import MessageBus


OUTPUT = "HDMI-A-2"
LOG = logging.getLogger("hdmi-resume")


def output_ready(root=Path("/sys/class/drm")):
    """Do not wake an unplugged or administratively disabled connector."""
    for connector in root.glob(f"card*-{OUTPUT}"):
        try:
            if (
                (connector / "status").read_text().strip() == "connected"
                and (connector / "enabled").read_text().strip() == "enabled"
            ):
                return True
        except OSError:
            # Hot-unplug can race the reads.
            continue
    return False


async def send(action):
    """Bound IPC execution and reap the child even if recovery is cancelled."""
    process = await asyncio.create_subprocess_exec(
        "umbriel", "msg", action, OUTPUT,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        _, stderr = await asyncio.wait_for(process.communicate(), timeout=5)
    except BaseException:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
        await process.wait()
        raise
    if process.returncode:
        LOG.warning("%s failed: %s", action, stderr.decode(errors="replace").strip())
        return False
    return True


async def recover():
    await asyncio.sleep(2)
    if not output_ready():
        LOG.info("%s disconnected/disabled; skipping recovery", OUTPUT)
        return
    LOG.info("Restoring %s after resume", OUTPUT)
    # Always try to turn it back on, even if IPC fails or the task is cancelled.
    try:
        if await send("dpms-off"):
            await asyncio.sleep(2)
    finally:
        restored = await send("dpms-on")
    if restored:
        LOG.info("DPMS recovery sequence completed for %s", OUTPUT)


async def safe_recover():
    try:
        await recover()
    except (OSError, asyncio.TimeoutError):
        LOG.exception("HDMI recovery failed; listener remains active")


class SleepListener:
    def __init__(self):
        self.saw_sleep = False
        self.pending = None

    def prepare_for_sleep(self, sleeping):
        if sleeping:
            self.saw_sleep = True
            if self.pending is not None:
                self.pending.cancel()
        elif self.saw_sleep:
            self.saw_sleep = False
            if self.pending is None or self.pending.done():
                self.pending = asyncio.create_task(safe_recover())

    async def close(self):
        if self.pending is not None:
            self.pending.cancel()
            await asyncio.gather(self.pending, return_exceptions=True)


async def main():
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
    listener = SleepListener()
    stopping = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(signum, stopping.set)
    waiters = []
    try:
        name = "org.freedesktop.login1"
        path = "/org/freedesktop/login1"
        introspection = await bus.introspect(name, path)
        manager = bus.get_proxy_object(name, path, introspection).get_interface(
            "org.freedesktop.login1.Manager"
        )
        manager.on_prepare_for_sleep(listener.prepare_for_sleep)
        LOG.info("Listening for resume; no DPMS changes at startup")
        disconnected = asyncio.create_task(bus.wait_for_disconnect())
        waiters = [disconnected, asyncio.create_task(stopping.wait())]
        await asyncio.wait(waiters, return_when=asyncio.FIRST_COMPLETED)
        if disconnected.done() and not stopping.is_set():
            await disconnected
            raise ConnectionError("System D-Bus disconnected")
    finally:
        await listener.close()
        for waiter in waiters:
            waiter.cancel()
        await asyncio.gather(*waiters, return_exceptions=True)
        bus.disconnect()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    asyncio.run(main())
