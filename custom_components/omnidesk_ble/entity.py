"""Base entity for Omnidesk BLE."""

from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .desk import OmnideskDesk


class OmnideskEntity(Entity):
    """Shared device info, availability and update wiring."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, desk: OmnideskDesk, key: str) -> None:
        self.desk = desk
        self._attr_unique_id = f"{desk.address}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, desk.address)},
            connections={(CONNECTION_BLUETOOTH, desk.address)},
            manufacturer="Omnidesk",
            model="Ascent",
            name=desk.name,
        )

    @property
    def available(self) -> bool:
        return self.desk.connected

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.desk.async_add_listener(self._handle_update))

    def _handle_update(self) -> None:
        self.async_write_ha_state()
