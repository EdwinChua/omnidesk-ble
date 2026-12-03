# Omnidesk (BLE) for Home Assistant

Unofficial Home Assistant integration for the **Omnidesk Ascent** standing desk, talking to the Ascent controller's own Bluetooth module (the one the Omnidesk Life app uses). No extra hardware is needed if Home Assistant has a Bluetooth adapter or ESPHome Bluetooth proxy in range.

## Entities

| Entity | What it does |
|---|---|
| `sensor.<desk>_height` | Current desk height (cm), pushed live by the desk |
| `light.<desk>_light` | Radiance controller light: RGB colour, brightness, effects *Static*, *Rotating*, *Gradient* |
| `switch.<desk>_light_static` / `_light_rotating` / `_light_gradient` | One switch per light mode, at most one on. Turning the active one off turns the light off. Meant for HomeKit, which has no light effects |
| `button.<desk>_move_up` / `_move_down` | Move for about 1 second |
| `button.<desk>_stop` | Stop moving |
| `button.<desk>_preset_1` / `_preset_2` / `_preset_3` | Go to memory preset 1 / 2 / 3 |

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
| Preset 3 | `F2F2 27 00 27 7E` (standard Jiecang code, confirmed on the Ascent) |
| Light | `F2F2 C0 04 <mode> <R> <G> <B> <chk> 7E`: mode 0 off, 1 static, 2 rotating, 5 gradient |
| Light state query | `F2F2 C0 00 C0 7E` → `F1F1 C0 04 <mode> <R> <G> <B> …` |

Height reports: `F1F1 01 03 <HH HH> 07 <chk> 7E`, where height = `HHHH / 10` cm.

Decoded from an HCI snoop capture of the Omnidesk Life app. Use at your own risk and keep the area around the desk clear while testing.

## DIY: capturing the Bluetooth commands yourself

This is how the protocol above was worked out. Use the same method for features not covered yet (controller brightness, presets 3/4, reminders) or for another desk brand that has a phone app.

### 1. Record the app's Bluetooth traffic (Android)

1. **Turn on Developer options:** Settings → About phone (Samsung: About tablet → Software information) → tap **Build number** 7 times.
2. Developer options → turn on **Enable Bluetooth HCI snoop log**. Pick *Enabled* / *Full* if offered, not *Filtered*.
3. **Turn Bluetooth off and on** so logging starts.
4. Make sure nothing else is connected to the desk (stop or disable this integration in Home Assistant). The desk accepts one connection at a time.
5. Open the desk's app, connect, and do **one action at a time, about 5 seconds apart**. Write down the clock time of each one, e.g.:
   - move up (short press), move down
   - preset 1, preset 2
   - light: static, red, green, white, each effect
   - anything else you want to decode
6. Turn Bluetooth off and on again. Some phones, Samsung included, only flush the log then.

### 2. Get the log off the phone

- Developer options → **Take bug report → Full report**, then share the zip when the notification appears. Or from a computer with USB debugging on: `adb bugreport report.zip`.
- Find the log inside the zip:
  - Samsung: `FS/data/log/bt/btsnoop_hci.log`
  - Pixel / most others: `FS/data/misc/bluetooth/logs/btsnoop_hci.log`
  - Some phones: `/sdcard/btsnoop_hci.log` directly

### 3. Find the desk's traffic

Open `btsnoop_hci.log` in **Wireshark**:

1. Filter with `btatt`.
2. Look for the desk's MAC address in the connection packets, then for:
   - **Write Command (0x52)**: what the app sends. Here: handle `0x000D`, UUID `0xFE61`.
   - **Handle Value Notification (0x1B)**: what the desk replies. Here: handle `0x000F`, UUID `0xFE62`.
3. Line the writes up against the times you wrote down. Each action shows up as a new, distinct value.

Without Wireshark, a small Python script can parse the btsnoop format: a 16-byte header, then records of `orig_len, incl_len, flags, drops, timestamp` followed by the packet. Keep the ACL packets for the desk's connection handle and decode the ATT opcode and value.

### 4. Work out the frame format

- Look for a repeating header and footer. Here every frame is `F2 F2 … 7E` from the app and `F1 F1 … 7E` from the desk.
- Byte 3 is the command and byte 4 the data length.
- Check the checksum against several frames. Here it is `(cmd + len + sum(data)) & 0xFF`.
- Values that change continuously while the desk moves are the height. Here: big-endian tenths of a cm.
- Colour commands usually contain the RGB bytes in the clear (e.g. `FF 00 00` for red), which gives away the layout.

### 5. Test it

Add the new command to `const.py` and wire it into an entity, or send it by hand first from a BLE tool such as **nRF Connect**: connect to the desk, write the hex bytes to `0xFE61` with *write without response*, and watch `0xFE62` for the reply. Keep the desk area clear when trying anything that might move it.
