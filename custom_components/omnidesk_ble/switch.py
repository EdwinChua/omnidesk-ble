"""One switch per light mode.

HomeKit has no light effects, and HomeKit Bridge does not keep a select
entity's switches in sync, so each mode is its own switch. At most one is
on: turning one on picks that mode, turning the active one off turns the
light off.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OmnideskConfigEntry
from .const import EFFECT_TO_MODE, LIGHT_MODE_OFF
from .desk import OmnideskDesk
from .entity import OmnideskEntity

ICONS = {
    "Static": "mdi:lightbulb",
    "Rotating": "mdi:rotate-right",
    "Gradient": "mdi:gradient-horizontal",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OmnideskConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(
        OmnideskModeSwitch(entry.runtime_data, effect, mode)
        for effect, mode in EFFECT_TO_MODE.items()
    )


class OmnideskModeSwitch(OmnideskEntity, SwitchEntity):
    """Light mode switch (Static / Rotating / Gradient)."""

    def __init__(self, desk: OmnideskDesk, effect: str, mode: int) -> None:
        key = f"light_{effect.lower()}"
        super().__init__(desk, key)
        self._mode = mode
        self._attr_translation_key = key
        self._attr_icon = ICONS.get(effect)

    @property
    def is_on(self) -> bool | None:
        if self.desk.light_mode is None:
            return None
        return self.desk.light_mode == self._mode

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.desk.async_set_light(self._mode, self.desk.light_rgb)

    async def async_turn_off(self, **kwargs: Any) -> None:
        # Only the active mode turns the light off; turning off a mode
        # that is not active leaves the light alone.
        if self.desk.light_mode == self._mode:
            await self.desk.async_set_light(LIGHT_MODE_OFF, self.desk.light_rgb)
