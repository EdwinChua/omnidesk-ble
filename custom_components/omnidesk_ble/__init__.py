"""Omnidesk Ascent standing desk over Bluetooth LE."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME, Platform
from homeassistant.core import HomeAssistant

from .desk import OmnideskDesk

PLATFORMS = [Platform.BUTTON, Platform.LIGHT, Platform.SENSOR, Platform.SWITCH]

type OmnideskConfigEntry = ConfigEntry[OmnideskDesk]


async def async_setup_entry(hass: HomeAssistant, entry: OmnideskConfigEntry) -> bool:
    desk = OmnideskDesk(
        hass, entry.data[CONF_ADDRESS], entry.data.get(CONF_NAME, entry.title)
    )
    entry.runtime_data = desk
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await desk.async_start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OmnideskConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_stop()
    return unloaded
