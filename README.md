<p align="center"><img src="custom_components/urdho/brand/icon.png" width="128" alt="Urdho logo"></p>

# Urdho (ঊর্ধ্ব)

[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![GitHub Release](https://img.shields.io/github/v/release/upamanyudas/urdho)](https://github.com/upamanyudas/urdho/releases)
[![Integration Usage](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&label=integration%20usage&suffix=%20installs&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.urdho.total)](https://analytics.home-assistant.io/custom_integrations.json)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5?logo=home-assistant)](https://www.home-assistant.io)
[![Python Version](https://img.shields.io/badge/python-3.13%20%7C%203.14-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![License](https://img.shields.io/github/license/upamanyudas/urdho)](https://github.com/upamanyudas/urdho/blob/main/LICENSE)
[![Tests](https://img.shields.io/github/actions/workflow/status/upamanyudas/urdho/tests.yaml?label=tests)](https://github.com/upamanyudas/urdho/actions/workflows/tests.yaml)
[![Code Style: Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![GitHub Activity](https://img.shields.io/github/commit-activity/y/upamanyudas/urdho)](https://github.com/upamanyudas/urdho/commits/main)

Home Assistant control for standing desks with an **SAJ** control box, over Bluetooth. It talks to the same box as SAJ's *I.E. Control* app.

**Tested:** StandDesk NZ, 2022 (SAJ SC01 box, SH01 handset).
**Likely works:** any desk whose Bluetooth name starts with `SAJ` or `JZN`, or that the I.E. Control app can find. No need to open the box.

## The name

*Urdho* (ঊর্ধ্ব, said *oor-dho*) is Bengali for **upward**, from the Sanskrit *ūrdhva*. Yoga fans know it from *Urdhva Hastasana*, the upward salute.

It's what the desk does, and what you should do more often: get up.

## Install

1. Close the I.E. Control app. The desk takes one connection at a time.
2. Settings → Marketplace → **Add from link** → `https://github.com/upamanyudas/urdho`.
3. Install **Urdho**. Setup opens straight away, with no restart (Home Assistant 2026.11 or newer).
4. Pick your desk from the list.

On 2026.3–2026.10, use HACS → Custom repositories instead, then restart.

You need Bluetooth within reach of the desk: an ESPHome Bluetooth proxy, or the HA host's own adapter.

## What you get

| Entity | Does |
|---|---|
| Cover | Up, down, stop, and go to a height (%) |
| Height | Live height in cm |
| Standing / Sitting | On goes to that position, off to the other. Made for HomeKit and Siri |
| Preset 1–3 | Drive to a stored preset |
| Preset 1–3 height | View or edit each preset |
| Save to preset 1–3 | Store the current height |
| Child lock | Lock the handset |
| Connect / Disconnect | Free the desk for the app, then take it back |
| Connected | Whether the Bluetooth link is up |

Options: point *Sitting* and *Standing* at a preset or a height. Defaults: preset 1 and preset 2.

## HomeKit

A plain cover shows up as a blind, so "close all the blinds" lowers the desk. Open the cover's settings in HA and set **Show as → Door**. It stays a slider in Home, out of reach of blind commands. Use **Standing** and **Sitting** for Siri.

## Good to know

- If the link drops, Urdho reconnects by itself. It retries every 30 s, and on Home Assistant 2026.5 or newer it also reconnects as soon as the desk advertises again.
- **Safety:** on an SC01, a link that dropped mid-move left the desk running and the handset dead. Urdho sends Stop before it disconnects, and again when it reconnects. If the desk keeps going, unplug it.
- Handset shows ASR? Reset the desk: hold Up + Down until it reaches the bottom and beeps, then let go.
- A weak Bluetooth link drops some replies. Urdho resends them. Put a proxy within a few metres for snappy moves.
- Moves to a height send Stop about 3 cm early. The desk coasts the rest of the way.
- The box may round a stored preset by 1 mm.
- The child lock can't be read back, so its state is whatever HA last set.

## Licence

MIT
