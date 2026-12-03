"""Desk movement buttons."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OmnideskConfigEntry
from .const import CMD_PRESET_1, CMD_PRESET_2, CMD_PRESET_3, NUDGE_SECONDS
from .desk import OmnideskDesk
from .entity import OmnideskEntity


@dataclass(frozen=True, kw_only=True)
class OmnideskButtonDescription(ButtonEntityDescription):
    press: Callable[[OmnideskDesk], Awaitable[None]]


BUTTONS = (
    OmnideskButtonDescription(
        key="move_up",
        translation_key="move_up",
        icon="mdi:arrow-up-bold",
        press=lambda d: d.async_move(up=True, seconds=NUDGE_SECONDS),
    ),
    OmnideskButtonDescription(
        key="move_down",
        translation_key="move_down",
        icon="mdi:arrow-down-bold",
        press=lambda d: d.async_move(up=False, seconds=NUDGE_SECONDS),
    ),
    OmnideskButtonDescription(
        key="stop",
        translation_key="stop",
        icon="mdi:stop",
        press=lambda d: d.async_stop_movement(),
    ),
    OmnideskButtonDescription(
        key="preset_1",
        translation_key="preset_1",
        icon="mdi:numeric-1-box",
        press=lambda d: d.async_send(CMD_PRESET_1),
    ),
    OmnideskButtonDescription(
        key="preset_2",
        translation_key="preset_2",
        icon="mdi:numeric-2-box",
        press=lambda d: d.async_send(CMD_PRESET_2),
    ),
    OmnideskButtonDescription(
        key="preset_3",
        translation_key="preset_3",
        icon="mdi:numeric-3-box",
        press=lambda d: d.async_send(CMD_PRESET_3),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OmnideskConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(
        OmnideskButton(entry.runtime_data, desc) for desc in BUTTONS
    )


class OmnideskButton(OmnideskEntity, ButtonEntity):
    entity_description: OmnideskButtonDescription

    def __init__(self, desk: OmnideskDesk, desc: OmnideskButtonDescription) -> None:
        super().__init__(desk, desc.key)
        self.entity_description = desc

    async def async_press(self) -> None:
        await self.entity_description.press(self.desk)
