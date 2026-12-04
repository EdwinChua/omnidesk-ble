"""Connection manager for an Omnidesk Ascent desk."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import logging

from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    establish_connection,
)

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant, callback

from .const import (
    CHAR_NOTIFY,
    CHAR_NOTIFY_2,
    CHAR_WRITE,
    CMD_LIGHT,
    CMD_MOVE_DOWN,
    CMD_MOVE_UP,
    CMD_STOP,
    CMD_WAKE,
    LIGHT_MODE_OFF,
    REPEAT_INTERVAL,
    RX_HEIGHT,
    RX_LIGHT,
)
from .protocol import Frame, FrameParser, build_frame

_LOGGER = logging.getLogger(__name__)

RECONNECT_DELAYS = (5, 10, 30, 60, 120)
# Seeing the desk advertise starts a reconnect at once, but no more often than this.
ADVERT_RETRY_MIN_INTERVAL = 10


class OmnideskDesk:
    """Keeps a BLE connection to the desk and tracks its state."""

    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        self.hass = hass
        self.address = address
        self.name = name

        self.height_cm: float | None = None
        self.light_mode: int | None = None
        self.light_rgb: tuple[int, int, int] = (255, 255, 255)

        self._client: BleakClientWithServiceCache | None = None
        self._parser = FrameParser()
        self._lock = asyncio.Lock()
        self._listeners: set[Callable[[], None]] = set()
        self._reconnect_task: asyncio.Task | None = None
        self._move_task: asyncio.Task | None = None
        self._closing = False
        self._attempt = 0
        self._reconnect_waiting = False
        self._last_attempt: float | None = None
        self._unsub_advert: Callable[[], None] | None = None

    # ----- listeners -------------------------------------------------

    @property
    def connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    @callback
    def async_add_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.add(update)

        def _remove() -> None:
            self._listeners.discard(update)

        return _remove

    @callback
    def _notify_listeners(self) -> None:
        for update in list(self._listeners):
            update()

    # ----- connection ------------------------------------------------

    def _ble_device(self) -> BLEDevice | None:
        return bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )

    async def async_start(self) -> None:
        """Connect in the background; keep retrying if it fails."""
        self._closing = False
        # Reconnect as soon as any adapter or proxy hears the desk advertise,
        # instead of waiting for the next timed retry.
        self._unsub_advert = bluetooth.async_register_callback(
            self.hass,
            self._on_advertisement,
            bluetooth.BluetoothCallbackMatcher(address=self.address, connectable=True),
            bluetooth.BluetoothScanningMode.PASSIVE,
        )
        self._schedule_reconnect(immediate=True)

    async def async_stop(self) -> None:
        self._closing = True
        if self._unsub_advert is not None:
            self._unsub_advert()
            self._unsub_advert = None
        for task in (self._reconnect_task, self._move_task):
            if task and not task.done():
                task.cancel()
        if self._client is not None:
            try:
                await self._client.disconnect()
            except BleakError:
                pass
        self._client = None

    def _schedule_reconnect(self, immediate: bool = False) -> None:
        if self._closing:
            return
        if self._reconnect_task and not self._reconnect_task.done():
            return
        delay = 0 if immediate else RECONNECT_DELAYS[
            min(self._attempt, len(RECONNECT_DELAYS) - 1)
        ]
        self._reconnect_task = self.hass.async_create_background_task(
            self._reconnect(delay), f"omnidesk_ble reconnect {self.address}"
        )

    @callback
    def _on_advertisement(
        self,
        _service_info: bluetooth.BluetoothServiceInfoBleak,
        _change: bluetooth.BluetoothChange,
    ) -> None:
        """The desk was heard: if disconnected, retry now instead of later."""
        if self._closing or self.connected:
            return
        if self._reconnect_task and not self._reconnect_task.done():
            if not self._reconnect_waiting:
                return  # a connection attempt is already running
        now = self.hass.loop.time()
        if (
            self._last_attempt is not None
            and now - self._last_attempt < ADVERT_RETRY_MIN_INTERVAL
        ):
            return
        if self._reconnect_task and not self._reconnect_task.done():
            self._reconnect_task.cancel()
        self._reconnect_task = None
        _LOGGER.debug("%s advertised, reconnecting now", self.address)
        self._schedule_reconnect(immediate=True)

    async def _reconnect(self, delay: float) -> None:
        if delay:
            self._reconnect_waiting = True
            try:
                await asyncio.sleep(delay)
            finally:
                self._reconnect_waiting = False
        self._last_attempt = self.hass.loop.time()
        try:
            await self._ensure_connected()
        except (BleakError, TimeoutError, asyncio.TimeoutError) as err:
            self._attempt += 1
            _LOGGER.debug("Connect to %s failed: %s", self.address, err)
            self._reconnect_task = None
            self._schedule_reconnect()

    async def _ensure_connected(self) -> None:
        async with self._lock:
            if self.connected:
                return
            device = self._ble_device()
            if device is None:
                raise BleakError(f"{self.address} not seen by any Bluetooth adapter")
            _LOGGER.debug("Connecting to %s", self.address)
            client = await establish_connection(
                BleakClientWithServiceCache,
                device,
                self.name,
                disconnected_callback=self._on_disconnect,
                ble_device_callback=self._ble_device,
                max_attempts=3,
            )
            self._client = client
            self._parser = FrameParser()
            await client.start_notify(CHAR_NOTIFY, self._on_notify)
            try:
                await client.start_notify(CHAR_NOTIFY_2, self._on_notify)
            except BleakError:
                _LOGGER.debug("Secondary notify characteristic not available")
            self._attempt = 0
            _LOGGER.debug("Connected to %s", self.address)
        # Same opening sequence as the Omnidesk Life app.
        await self._write(build_frame(CMD_WAKE))
        await asyncio.sleep(0.2)
        await self._write(build_frame(CMD_WAKE))
        await asyncio.sleep(0.2)
        await self._write(build_frame(CMD_LIGHT))  # ask for light state
        self._notify_listeners()

    @callback
    def _on_disconnect(self, _client: BleakClientWithServiceCache) -> None:
        _LOGGER.debug("Disconnected from %s", self.address)
        self._client = None
        self._notify_listeners()
        self._schedule_reconnect()

    # ----- incoming --------------------------------------------------

    @callback
    def _on_notify(self, _char, data: bytearray) -> None:
        changed = False
        for frame in self._parser.feed(bytes(data)):
            changed |= self._handle_frame(frame)
        if changed:
            self._notify_listeners()

    def _handle_frame(self, frame: Frame) -> bool:
        if frame.cmd == RX_HEIGHT and len(frame.data) >= 2:
            height = int.from_bytes(frame.data[0:2], "big") / 10
            if height != self.height_cm:
                self.height_cm = height
                return True
            return False
        if frame.cmd == RX_LIGHT and len(frame.data) >= 4:
            mode = frame.data[0]
            rgb = (frame.data[1], frame.data[2], frame.data[3])
            changed = mode != self.light_mode
            self.light_mode = mode
            if mode != LIGHT_MODE_OFF and rgb != (0, 0, 0):
                changed |= rgb != self.light_rgb
                self.light_rgb = rgb
            return changed
        return False

    # ----- outgoing --------------------------------------------------

    async def _write(self, frame: bytes) -> None:
        if not self.connected:
            await self._ensure_connected()
        assert self._client is not None
        _LOGGER.debug("TX %s", frame.hex())
        await self._client.write_gatt_char(CHAR_WRITE, frame, response=False)

    async def async_send(self, cmd: int, data: bytes = b"") -> None:
        await self._write(build_frame(cmd, data))

    async def async_move(self, up: bool, seconds: float) -> None:
        """Drive the desk up or down for a while, then stop."""
        if self._move_task and not self._move_task.done():
            self._move_task.cancel()
        self._move_task = asyncio.current_task()
        cmd = CMD_MOVE_UP if up else CMD_MOVE_DOWN
        frame = build_frame(cmd)
        loop = asyncio.get_running_loop()
        end = loop.time() + seconds
        try:
            while loop.time() < end:
                await self._write(frame)
                await asyncio.sleep(REPEAT_INTERVAL)
        finally:
            await self._write(build_frame(CMD_STOP))

    async def async_stop_movement(self) -> None:
        if self._move_task and not self._move_task.done():
            self._move_task.cancel()
        await self.async_send(CMD_STOP)

    async def async_set_light(self, mode: int, rgb: tuple[int, int, int]) -> None:
        await self.async_send(CMD_LIGHT, bytes([mode, *rgb]))
        self.light_mode = mode
        if mode != LIGHT_MODE_OFF and rgb != (0, 0, 0):
            self.light_rgb = rgb
        self._notify_listeners()
