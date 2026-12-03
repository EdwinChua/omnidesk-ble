# Omnidesk (BLE) for Home Assistant

Unofficial Home Assistant integration for the **Omnidesk Ascent** standing desk, talking to the Ascent controller's own Bluetooth module (the one the Omnidesk Life app uses). No extra hardware is needed if Home Assistant has a Bluetooth adapter or ESPHome Bluetooth proxy in range.

## Entities

| Entity | What it does |
|---|---|
| `sensor.<desk>_height` | Current desk height (cm), pushed live by the desk |
| `light.<desk>_light` | Radiance controller light: RGB colour, brightness, effects *Static*, *Rotating*, *Gradient* |
| `button.<desk>_move_up` / `_move_down` | Move for about 1 second |
| `button.<desk>_stop` | Stop moving |
| `button.<desk>_preset_1` / `_preset_2` | Go to memory preset 1 / 2 |

## Install

1. Home Assistant → Settings → Marketplace → ⋮ → Custom repositories → add this repo as **Integration**.
2. Install **Omnidesk (BLE)** and restart.
3. Close the Omnidesk Life app (the desk takes one connection at a time). The desk is discovered automatically, or add it from Settings → Devices & services.

## Protocol notes

Service `0xFE60`. Commands are written to `0xFE61` (write without response), replies arrive as notifications on `0xFE62`.

Frames are Jiecang-style but the header direction is the reverse of the Uplift BLE adapter:

- app → desk: `F2 F2 <cmd> <len> <data…> <chk> 7E`
- desk → app: `F1 F1 <cmd> <len> <data…> <chk> 7E`
- `chk = (cmd + len + sum(data)) & 0xFF`

| Command | Bytes |
|---|---|
| Wake | `F2F2 FE 00 FE 7E` |
| Move up / down (repeat ~100 ms while held) | `F2F2 01 00 01 7E` / `F2F2 02 00 02 7E` |
| Stop | `F2F2 2B 00 2B 7E` |
| Preset 1 / 2 | `F2F2 05 00 05 7E` / `F2F2 06 00 06 7E` |
| Light | `F2F2 C0 04 <mode> <R> <G> <B> <chk> 7E`: mode 0 off, 1 static, 2 rotating, 5 gradient |
| Light state query | `F2F2 C0 00 C0 7E` → `F1F1 C0 04 <mode> <R> <G> <B> …` |

Height reports: `F1F1 01 03 <HH HH> 07 <chk> 7E`, where height = `HHHH / 10` cm.

Decoded from an HCI snoop capture of the Omnidesk Life app. Use at your own risk and keep the area around the desk clear while testing.
