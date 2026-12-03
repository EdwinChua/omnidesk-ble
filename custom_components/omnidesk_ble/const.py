"""Constants for the Omnidesk BLE integration."""

DOMAIN = "omnidesk_ble"

SERVICE_UUID = "0000fe60-0000-1000-8000-00805f9b34fb"
CHAR_WRITE = "0000fe61-0000-1000-8000-00805f9b34fb"
CHAR_NOTIFY = "0000fe62-0000-1000-8000-00805f9b34fb"
CHAR_NOTIFY_2 = "0000fe63-0000-1000-8000-00805f9b34fb"

# App -> desk frames start with F2 F2, desk -> app frames with F1 F1.
# (This is the reverse of the Uplift / generic Jiecang BLE adapters.)
TX_HEADER = b"\xf2\xf2"
RX_HEADER = b"\xf1\xf1"
FOOTER = 0x7E

# Commands (app -> desk)
CMD_MOVE_UP = 0x01
CMD_MOVE_DOWN = 0x02
CMD_PRESET_1 = 0x05
CMD_PRESET_2 = 0x06
CMD_PRESET_3 = 0x27  # standard Jiecang code, not yet seen in an app capture
CMD_STOP = 0x2B
CMD_LIGHT = 0xC0
CMD_WAKE = 0xFE

# Replies (desk -> app)
RX_HEIGHT = 0x01
RX_LIGHT = 0xC0

# Radiance light modes (byte after the length in a C0 frame)
LIGHT_MODE_OFF = 0x00
LIGHT_MODE_STATIC = 0x01
LIGHT_MODE_ROTATING = 0x02
LIGHT_MODE_GRADIENT = 0x05

EFFECT_STATIC = "Static"
EFFECT_ROTATING = "Rotating"
EFFECT_GRADIENT = "Gradient"

EFFECT_TO_MODE = {
    EFFECT_STATIC: LIGHT_MODE_STATIC,
    EFFECT_ROTATING: LIGHT_MODE_ROTATING,
    EFFECT_GRADIENT: LIGHT_MODE_GRADIENT,
}
MODE_TO_EFFECT = {mode: effect for effect, mode in EFFECT_TO_MODE.items()}

# How long a single "move up/down" button press drives the desk for.
NUDGE_SECONDS = 1.0
# The app repeats a held up/down command roughly every 100 ms.
REPEAT_INTERVAL = 0.1
