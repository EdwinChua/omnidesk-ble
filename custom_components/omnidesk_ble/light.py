"""Radiance controller light."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import OmnideskConfigEntry
from .const import (
    EFFECT_STATIC,
    EFFECT_TO_MODE,
    LIGHT_MODE_OFF,
    LIGHT_MODE_STATIC,
    MODE_TO_EFFECT,
)
from .entity import OmnideskEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OmnideskConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([OmnideskLight(entry.runtime_data)])


class OmnideskLight(OmnideskEntity, RestoreEntity, LightEntity):
    """The RGB light on the Ascent controller.

    The desk only takes a mode and an RGB value, so brightness is applied
    by scaling the RGB value before it is sent.
    """

    _attr_translation_key = "radiance"
    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = list(EFFECT_TO_MODE)
    _attr_icon = "mdi:led-strip-variant"

    def __init__(self, desk) -> None:
        super().__init__(desk, "light")
        self._rgb: tuple[int, int, int] = desk.light_rgb
        self._brightness = 255
        self._effect = EFFECT_STATIC

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None:
            if rgb := last.attributes.get(ATTR_RGB_COLOR):
                self._rgb = tuple(rgb)
            if (bri := last.attributes.get(ATTR_BRIGHTNESS)) is not None:
                self._brightness = bri
            if (eff := last.attributes.get(ATTR_EFFECT)) in EFFECT_TO_MODE:
                self._effect = eff

    def _handle_update(self) -> None:
        # Take the desk's own report (e.g. after reconnect or app use).
        mode = self.desk.light_mode
        if mode in MODE_TO_EFFECT:
            self._effect = MODE_TO_EFFECT[mode]
        super()._handle_update()

    @property
    def is_on(self) -> bool | None:
        mode = self.desk.light_mode
        return None if mode is None else mode != LIGHT_MODE_OFF

    @property
    def rgb_color(self) -> tuple[int, int, int]:
        return self._rgb

    @property
    def brightness(self) -> int:
        return self._brightness

    @property
    def effect(self) -> str:
        return self._effect

    def _scaled(self) -> tuple[int, int, int]:
        factor = self._brightness / 255
        return tuple(round(c * factor) for c in self._rgb)

    async def async_turn_on(self, **kwargs: Any) -> None:
        if ATTR_RGB_COLOR in kwargs:
            self._rgb = tuple(kwargs[ATTR_RGB_COLOR])
        if ATTR_BRIGHTNESS in kwargs:
            self._brightness = kwargs[ATTR_BRIGHTNESS]
        if ATTR_EFFECT in kwargs and kwargs[ATTR_EFFECT] in EFFECT_TO_MODE:
            self._effect = kwargs[ATTR_EFFECT]
        elif ATTR_RGB_COLOR in kwargs:
            self._effect = EFFECT_STATIC
        mode = EFFECT_TO_MODE.get(self._effect, LIGHT_MODE_STATIC)
        await self.desk.async_set_light(mode, self._scaled())

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.desk.async_set_light(LIGHT_MODE_OFF, self._scaled())
