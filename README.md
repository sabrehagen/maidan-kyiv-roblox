# Maidan Nezalezhnosti (Kyiv) — Roblox Studio Place (`v4`)

A 1:1 satellite-scale (`1 meter = 2 studs`) Roblox Studio recreation of **Maidan Nezalezhnosti (Independence Square), Kyiv** during the winter 2013–2014 civic gathering, built with **parallel multi-agent code generation on `erika:8100`** (`qwen3.6-35b-a3b-awq` across 2× RTX 4090 48 GB GPUs).

![Trade Unions Balcony View](previews/v4_balcony.png)
![Crowd with Animated Pickets & Pitchforks](previews/v4_pickets_crowd.png)
![Walkable Route 24 Bus, Moving Khreshchatyk Transit & Metro](previews/v4_bus_metro.png)

## Quick Open (Roblox Studio)
- **Ready-to-open place file:** [`maidan-kyiv.rbxlx`](maidan-kyiv.rbxlx) (**6,405 baked 3D parts**, **78 lights**)
- Double-click `maidan-kyiv.rbxlx` in Roblox Studio and press **F5 (Play)**.
- Use the right-hand HUD for **Trade Unions Photo Angle**, **Satellite Overhead Map**, **Aerial Drone Orbit**, **4 Lighting Moods** (*Overcast Photo*, *Blue Hour*, *Golden Dusk*, *Kyiv Night*), and **10 Landmark Teleports** (including **Underground Metro** & **Globus Mall Atrium**).

## Generated Assets & `erika:8100` Multi-Agent Run
All v4 detail modules were fanned out concurrently to **`erika:8100` (`qwen3.6-35b-a3b-awq`)** — generating **32,958 tokens in 60.1s (548.3 aggregate tok/s across 2× RTX 4090s)**, followed by a targeted 4-agent compact pass (**110–122 tok/s/stream**) and code review/integration:

| Asset | Purpose |
|---|---|
| [`maidan-kyiv.rbxlx`](maidan-kyiv.rbxlx) | Complete self-contained Roblox Studio place (6,405 parts) |
| [`build_maidan.py`](build_maidan.py) | Master 1:1 satellite-scale place assembler |
| [`erika_design_specs.json`](erika_design_specs.json) | 4-way parallel `erika:8100` run (3.76s, ~418 tok/s): Kyiv winter palette, architecture, flags & citizen dialogue |
| [`erika_swarm_v4.py`](erika_swarm_v4.py) & [`erika_swarm_v4_stats.json`](erika_swarm_v4_stats.json) | 6-agent parallel code-gen orchestrator & benchmark telemetry |
| [`modules/mod_hotel_arch.py`](modules/mod_hotel_arch.py) | Agent 1: Hotel Ukraine colonnaded portico, window sills/mullions, rooftop balustrade & spire; Conservatory arched portals & pediment; Post Office arches & lamps |
| [`modules/mod_buses_traffic.py`](modules/mod_buses_traffic.py) | Agent 2: Walkable interior Kyivpastrans Route 24 bus with animated sliding doors + moving Khreshchatyk buses & trolleybus |
| [`modules/mod_underground.py`](modules/mod_underground.py) | Agent 3: Walkable underground Metro stairs, pedestrian concourse (*perekhid*) & lit Globus Underground Mall atrium |
| [`modules/mod_streetscape.py`](modules/mod_streetscape.py) | Agent 4: Kyiv historic double-globe streetlamps, trolleybus catenary poles/wires, snow-dusted winter chestnut trees & street furniture |
| [`modules/mod_crowd_pickets.py`](modules/mod_crowd_pickets.py) | Agent 5: 65 picket sign holders, 30 rustic pitchfork holders (animated pumping up & down) & 12 strolling pedestrians |
| [`modules/mod_runtime_v4.lua`](modules/mod_runtime_v4.lua) | Agent 6: Luau runtime for rhythmic picket/pitchfork chant-wave pumping, sliding bus doors, moving transit fleet, walkers & underground signage |
| [`src/ServerScriptService/MaidanRuntime.server.lua`](src/ServerScriptService/MaidanRuntime.server.lua) | Core runtime: lighting presets, snow flurries, ~1,440 runtime crowd sea, interactive citizens (with optional live `erika:8100` LLM toggle) |
| [`src/StarterPlayer/StarterPlayerScripts/MaidanHUD.client.lua`](src/StarterPlayer/StarterPlayerScripts/MaidanHUD.client.lua) | Explorer HUD (cameras, teleports, lighting moods, citizen dialogue) |
| [`previews/`](previews/) | Rendered 3D camera verification PNGs |
