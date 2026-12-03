"""Light mode selector.

HomeKit has no light effects, but HA's HomeKit Bridge exposes a select
entity as a set of switches, so this gives the Home app the light modes.
"""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OmnideskConfigEntry
from .const import EFFECT_TO_MODE, LIGHT_MODE_OFF, MODE_TO_EFFECT
from .entity import OmnideskEntity

OPTION_OFF = "Off"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OmnideskConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([OmnideskLightModeSelect(entry.runtime_data)])


class OmnideskLightModeSelect(OmnideskEntity, SelectEntity):
    """Off / Static / Rotating / Gradient for the controller light."""

    _attr_translation_key = "light_mode"
    _attr_icon = "mdi:palette"
    _attr_options = [OPTION_OFF, *EFFECT_TO_MODE]

    def __init__(self, desk) -> None:
        super().__init__(desk, "light_mode")

    @property
    def current_option(self) -> str | None:
        mode = self.desk.light_mode
        if mode is None:
            return None
        if mode == LIGHT_MODE_OFF:
            return OPTION_OFF
        return MODE_TO_EFFECT.get(mode)

    async def async_select_option(self, option: str) -> None:
        mode = LIGHT_MODE_OFF if option == OPTION_OFF else EFFECT_TO_MODE[option]
        await self.desk.async_set_light(mode, self.desk.light_rgb)
