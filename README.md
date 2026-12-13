# Maidan Nezalezhnosti (Kyiv) — Roblox Studio Experience

Self-contained Roblox Studio place (`.rbxlx`) depicting **Maidan Nezalezhnosti (Independence Square), Kyiv, Ukraine** during the peaceful winter civic gatherings of 2013–2014.

## Included Landmarks & Features
- **Hotel Ukraine (Готель «Україна»)** crowning Instytutska Hill with stepped classical tower, wings, warm lit hotel windows, rooftop spire, and glowing sign.
- **Independence Monument / Spire (Монумент Незалежності)** with arched white marble colonnade, tall fluted column, uplights, and gilded Berehynia statue holding a viburnum branch.
- **Adjacent Landmarks:**
  - **Kyiv Conservatory (National Music Academy)** with corner rotunda and Corinthian portico.
  - **Trade Unions Building (Будинок профспілок)** with white vertical concrete fins and glowing 4-sided **Corner Clock Tower**.
  - **Main Post Office (Головпоштамт)** & Khreshchatyk skyline facades.
  - **Globus Underground Mall** glowing glass domes on the plaza.
- **Bus Station & Transit Hub:** Sheltered Kyiv bus stop (`Автобусна зупинка • Майдан Незалежності`), route timetable board, coffee/pastry kiosk, glowing green **"M"** Maidan metro entrance, and **two Kyiv city buses** (Route 24 yellow Kyivpastrans bus parked in the bay + blue-and-yellow bus on Khreshchatyk).
- **Peaceful Crowd & Atmosphere:** 126 stylized winter citizens in coats, scarves, and beanies waving Ukrainian flags and civic placards around the plaza, stage, warming/tea tents, bus station, and Hotel Ukraine terrace — with **12 interactive citizens (`E`)**, snowfall particles, Future Lighting presets, landmark teleport HUD, and an aerial drone orbit camera.

## Opening in Roblox Studio
1. Copy `maidan-kyiv.rbxlx` to your Windows/Mac machine.
2. Double-click `maidan-kyiv.rbxlx` to open it in **Roblox Studio** (the entire 3D square is baked directly into the file so you see it immediately in Edit Mode).
3. Press **F5 (Play)** for falling snow, glowing Ukrainian signage, live clock tower, waving flags, landmark teleports, aerial drone camera, lighting presets, and citizen conversations.

## Optional: Live Local AI Citizen Dialogue (`erika:8100`)
In Studio, open `ServerScriptService/MaidanRuntime`, enable **Game Settings → Security → Allow HTTP Requests**, and set:
```lua
local USE_LOCAL_LLM = true
local ERIKA_URL = "http://<erika-lan-or-tailscale-ip>:8100/v1/chat/completions"
```

## Regenerating
```bash
python3 build_maidan.py
```
