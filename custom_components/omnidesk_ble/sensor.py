"""Desk height sensor."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OmnideskConfigEntry
from .entity import OmnideskEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OmnideskConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([OmnideskHeightSensor(entry.runtime_data)])


class OmnideskHeightSensor(OmnideskEntity, SensorEntity):
    """Current desk height in centimetres."""

    _attr_translation_key = "height"
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfLength.CENTIMETERS
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:desk"

    def __init__(self, desk) -> None:
        super().__init__(desk, "height")

    @property
    def native_value(self) -> float | None:
        return self.desk.height_cm
