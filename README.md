# Urdho (ঊর্ধ্ব)

Home Assistant control for standing desks with an **SAJ** control box, over Bluetooth. It talks to the same box as SAJ's *I.E. Control* app.

**Tested:** StandDesk NZ, 2022 (SAJ SC01 box, SH01 handset).
**Likely works:** any desk whose Bluetooth name starts with `SAJ` or `JZN`, or that the I.E. Control app can find. No need to open the box.

## Install

1. HACS → ⋮ → Custom repositories → `https://github.com/upamanyudas/urdho`, type *Integration*.
2. Install **Urdho**, then restart Home Assistant (2026.3 or newer).
3. Close the I.E. Control app. The desk takes one connection at a time.
4. Settings → Devices & services: the desk shows as *Discovered*. Add it.

You need Bluetooth within reach of the desk: an ESPHome Bluetooth proxy, or the HA host's own adapter.

## What you get

| Entity | Does |
|---|---|
| Cover | Up, down, stop, and go to a height (%) |
| Height | Live height in cm |
| Standing | On = stand preset, off = sit preset. Made for HomeKit and Siri |
| Preset 1–3 | Drive to a stored preset |
| Preset 1–3 height | View or edit each preset |
| Save to preset 1–3 | Store the current height |
| Child lock | Lock the handset |
| Connect / Disconnect | Free the desk for the app, then take it back |

Options: choose which presets count as *sit* and *stand*.

## HomeKit

Leave the cover out of HomeKit Bridge, or "close all the blinds" lowers the desk. Use **Standing** instead.

## Licence

MIT
