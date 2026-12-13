#!/usr/bin/env python3
"""
Parallel 6-agent code generation swarm targeting erika:8100 (qwen3.6-35b-a3b-awq across 2x RTX 4090s).
Each agent writes a dedicated Python or Luau detail module for Maidan Nezalezhnosti v4.
"""

from __future__ import annotations

import concurrent.futures
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path("/home/erika/repositories/sabrehagen/maidan-kyiv-roblox")
MOD_DIR = ROOT / "modules"
MOD_DIR.mkdir(exist_ok=True)

URL = "http://127.0.0.1:8100/v1/chat/completions"
MODEL = "qwen3.6-35b-a3b-awq"

SHARED_PY_CONTEXT = """
You are writing a clean, self-contained Python 3 module that will be imported by build_maidan.py to generate Roblox .rbxlx XML geometry.
ONLY output valid Python code inside a single ```python ... ``` block. No commentary outside the block.

Available API passed into your build function (b: RbxBuilder, rng: random.Random):
- b.part(name, pos=(x,y,z), size=(sx,sy,sz), color=(r,g,b), material="Concrete", rot=None, shape=SHAPE_BLOCK, transparency=0.0, reflectance=0.0, can_collide=True, cast_shadow=True, children=None)
- b.wedge(name, pos=(x,y,z), size=(sx,sy,sz), color=(r,g,b), material="Slate", rot=None, can_collide=True)
- b.cyl_y(name, pos=(x,y,z), radius=r, height=h, color=(r,g,b), material="Marble", transparency=0.0, reflectance=0.0, can_collide=True, cast_shadow=True)
- b.cyl_z(name, pos=(x,y,z), radius=r, length=l, color=(r,g,b), material="SmoothPlastic")
- b.model(name, children_list) -> str
- b.folder(name, children_list) -> str
- b.point_light(color=(r,g,b), brightness=1.8, light_range=48.0, enabled=False) -> str
- b.spot_light(color=(r,g,b), brightness=3.5, light_range=110.0, angle=60.0, face=1, enabled=False) -> str
- Helper functions imported from build_maidan: rot_xyz(rx=0.0, ry=0.0, rz=0.0), transform_local(origin, yaw, lx, ly, lz), SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER

CRITICAL ROBLOX RULES:
- Valid materials ONLY: "Plastic", "SmoothPlastic", "Neon", "Wood", "WoodPlanks", "Marble", "Slate", "Concrete", "Limestone", "Granite", "Pavement", "Brick", "Cobblestone", "Sandstone", "Foil", "Metal", "Grass", "Fabric", "Snow", "Asphalt", "Ice", "Glass".
- SHAPE_BALL = 0, SHAPE_BLOCK = 1, SHAPE_CYLINDER = 2. Never use non-uniform size with SHAPE_BALL.
- Color RGB values MUST be integers 0..255.
- Every size dimension must be > 0.05.
- World scale: 1 meter = 2.0 studs (human height ~5.2 studs).
- Ground level is Y = 0.0.
- Parts named "LitCapableWindow" will automatically switch to glowing warm Neon at dusk/night.
- All PointLight / SpotLight should have enabled=False by default so overcast daylight stays realistic and evening presets automatically enable them.
"""

AGENTS = [
    {
        "id": "agent1_hotel_arch",
        "file": "mod_hotel_arch.py",
        "lang": "python",
        "prompt": SHARED_PY_CONTEXT + """
TASK: Write `def build_architectural_details(b, rng) -> str:` returning `b.folder("ArchitecturalDetails", items)`.
Add high-craft architectural trim, recessed arches, window mullions/sills, cornices, and rooftop details to the 3 major classical buildings (exact v3 coordinates — do NOT rebuild the main massing, attach crisp protruding/recessed detail directly onto their faces):

1. **Hotel Ukraine** (`origin = (22.0, 36.0, 348.0)`, `yaw = math.pi`, so local `+Z` faces North `-Z` toward Maidan!):
   - Grand Colonnaded Lobby Portico on the podium front (`lz = +22.5..+29.0`, `ly = 0..18.0`, `lx = -26..+26`): granite entry steps, 6 fluted/marble portico columns (`cyl_y`), entablature beam, dark recessed triple arched doorway portals (arched lintels + stone keystones + warm interior vestibule doors).
   - Window sills (`ly - 2.9`) and vertical center mullions on the central tower front windows (`fl in range(12)`, `wy = 23.5 + fl*8.2`, `col in range(10)`, `wx = -33.75 + col*7.5`, `lz = +19.8`) — keep part count reasonable (~180-280 parts total for Hotel) by using continuous horizontal stone sill ledges per floor plus key arched window pediments on floors 1, 5, and 11, plus decorative balcony railings on the center bay.
   - Rooftop details on the crown (`ly = 134..148`): classical stone rooftop balustrade parapet posts along the front (`lz = +17.5`), rooftop mechanical penthouse, and sleek Soviet-era telecommunication mast/spire rising from `ly = 134` to `158` with subtle red aviation beacon (PointLight enabled=False).

2. **Kyiv Conservatory** (`origin = (-98.0, 0.0, 178.0)`, `yaw = 0.14`, `w = 70.0, d = 86.0`):
   - True neoclassical arched doorway fanlights & stone architraves between the 7 North piers (`lz = -41.2`, `ly = 13.5`) and 8 East piers (`lx = +33.2`, `ly = 13.5`), plus classical triangular/segmented stone pediment ornament centered above the North portico (`ly = 45.0, lz = -43.5`) and warm concert-hall tall arched windows (`LitCapableWindow`) recessed behind the Corinthian columns.

3. **Main Post Office Portico** (`X = -146..-72`, `Z = -40.5`, `Y = 0..24`):
   - Arched sandstone spandrels & stone keystones capping each of the 6 grand 2-story portals (`Y = 20..24`), carved entablature frieze, and classical bronze entrance lamps hanging inside the portico arches (PointLight enabled=False).

Keep total parts in this module around 220–360 parts, clean, well-aligned, and zero floating geometry. Import `math`, `random`, and `from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER`.
""",
    },
    {
        "id": "agent2_buses_traffic",
        "file": "mod_buses_traffic.py",
        "lang": "python",
        "prompt": SHARED_PY_CONTEXT + """
TASK: Write `def build_detailed_buses_and_traffic(b, rng) -> str:` returning `b.folder("DetailedKyivTransit", items)`.
Replace/upgrade the static blocky bus at Maidan Bus Station and add live-drivable/animated Kyivpastrans traffic on the open eastern stretch of Khreshchatyk!

1. **Detailed Walkable Kyivpastrans Route 24 City Bus** parked at the Maidan Bus Station bay (`bx = 178.0, by = 0.0, bz = 24.0`, facing `+X`, length = 29.0, width = 8.4, height = 9.8):
   - Model name: `"KyivBus_Route24_Detailed"`
   - Hollow walkable interior! Build separate parts for:
     * Low-floor interior deck (`Y = 1.6`, `CanCollide=True`), rear raised floor, non-slip dark gray aisle, ceiling panel (`Y = 9.1`), left solid wall (`bz - 4.1`), right side wall (`bz + 4.1`) with TWO genuine open passenger doorways (front doorway around `bx + 8.5..+12.0` and middle doorway around `bx - 2.0..+2.0`) facing the Bus Station sidewalk (`+Z` side at `Z = 36..48`!).
     * **Animated Sliding Door Leaves** named `"BusDoor_FrontL"`, `"BusDoor_FrontR"`, `"BusDoor_MidL"`, `"BusDoor_MidR"` (yellow bottom + glass top, `CanCollide=False` so players can walk right in!) — our Luau runtime will slide them open/closed!
     * **Interior Details:** 10 pairs of blue/gray fabric commuter seats with metal frames along the left & right walls, vertical yellow metal grab handrails (`cyl_y`), driver's cabin partition + steering wheel + dashboard, yellow exterior lower panels with Kyiv blue stripe, side windows (`Glass`, `transparency=0.45`), headlights, red taillights, side mirrors, roof HVAC unit, LED destination sign `"BusDestFront"` at front (`bx + 14.6, 8.4, bz`), and 4 detailed wheels with silver hubcaps (`cyl_z`).

2. **Animated Moving Khreshchatyk Transit Fleet** (Model names `"MovingBus_01"`, `"MovingBus_02"`, `"MovingTrolley_01"`):
   - Placed on the open eastern Khreshchatyk Boulevard (`X = 140..420`, strictly east of `X = 126` so they NEVER collide with the Maidan crowd!):
     * `"MovingBus_01"`: Yellow Kyivpastrans Route 114 bus in eastbound lane (`Z = +14.0`, initial `X = 220.0`), facing `+X`, with primary anchor part named `"DriveRoot"` (`Transparency=1, CanCollide=False`) at its center, plus body, windows, wheels, glowing headlights/taillights, roof HVAC.
     * `"MovingBus_02"`: Blue/Yellow Kyivpastrans Route 62 bus in westbound lane (`Z = -14.0`, initial `X = 330.0`), facing `-X`, with `"DriveRoot"` at its center.
     * `"MovingTrolley_01"`: Iconic Kyiv blue-and-white trolleybus in westbound curb lane (`Z = -22.5`, initial `X = 260.0`), facing `-X`, with `"DriveRoot"` and angled twin roof trolley poles reaching up toward `Y = 16.5`!
   - IMPORTANT: Make each moving vehicle a `b.model(...)` containing a `"DriveRoot"` part at `(vx, 0.0, vz)` so Luau can smoothly `PivotTo` / offset every part in the model cleanly along `X`!

Keep total parts around 160–240 parts. Import `math`, `random`, and `from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER`.
""",
    },
    {
        "id": "agent3_underground",
        "file": "mod_underground.py",
        "lang": "python",
        "prompt": SHARED_PY_CONTEXT + """
TASK: Write `def build_underground_metro_and_globus(b, rng) -> str:` returning `b.folder("UndergroundMetroGlobus", items)`.
Create a genuine WALKABLE underground Maidan Metro pedestrian concourse & Globus Underground Mall Atrium directly underneath Maidan Nezalezhnosti!

EXACT COORDINATES (build_maidan.py will leave a matching open stairwell hole in KyivCityGround at X=139..153, Z=41..66 so the player walks right downstairs without obstruction!):
1. **Walkable Metro Stairwell Descent** starting inside the existing Metro "M" pavilion at `(X = 146.0, Y = 0.0, Z = 43.0)` descending South (`+Z`) down to `(X = 146.0, Y = -18.0, Z = 67.0)`:
   - 24 smooth walkable granite steps (`step_w = 11.4`, `step_h = 0.75`, `step_d = 1.05`) from `Y = -0.375` down to `Y = -17.625`, `Z = 43.5` to `67.5`.
   - Left/right tiled marble stairwell walls (`X = 140.0` and `X = 152.0`), center stainless handrail (`cyl_y` posts + sloped rail), illuminated ceiling soffit above the landing.
   - Open entry threshold at `Z = 67.5, Y = -18.0` leading into the underground concourse.

2. **Underground Pedestrian Passage (Perekhid)** running West from `(X = 146, Y = -18, Z = 72)` to `(X = 8, Y = -18, Z = 72)` (width `Z = 64..80`, floor at `Y = -18.0`, ceiling at `Y = -5.5`, clear headroom = 12.5 studs!):
   - Polished cream/gray Kyiv Metro granite floor tiles, classic beige/white ceramic wall tiles with dark granite baseboard, ribbed ceiling with warm fluorescent strip lights (`Neon` strips + PointLights `enabled=True` since it's underground!).
   - Classic Kyiv underground kiosks/shopfronts recessed along the north & south passage walls (bookshop, coffee counter, flower stall, souvenir kiosk with glass fronts and warm interior glow).
   - Illuminated directional hanging sign `"UndergroundSign_Main"` (`X = 112, Y = -8.5, Z = 72`) and `"UndergroundSign_Metro"` (`X = 146, Y = -8.5, Z = 68`).

3. **Globus Underground Mall Atrium** connecting South from the passage (`X = -22..+38, Z = 80..172, floor Y = -18.0, ceiling Y = -3.0`) right beneath the South Plaza & Star Mosaic:
   - Wide open circular/octagonal underground shopping hall centered at `(X = 8.0, Y = -18.0, Z = 126.0)` with:
     * Decorative circular marble floor inlay + central fountain/planter seating island.
     * Support columns ringing the hall (`cyl_y`, warm polished marble + brass bands).
     * 6 lit storefront facades around the perimeter (warm interior neon + glass shop windows + signage boards `"GlobusShop_1"`..`"GlobusShop_6"`).
     * Overhead coffered ceiling with a dramatic **central glass skylight oculus** (`X = 8.0, Y = -3.5, Z = 126.0`, radius `14.0`, `Glass`, `transparency=0.55`) and warm architectural cove uplighting (PointLights `enabled=True`).
   - Second walkable **North Exit Staircase** ascending from `(X = 8.0, Y = -18.0, Z = 80.0)` up toward the South Plaza edge OR a clear Metro ticket-gate vestibule on the east end (`X = 146, Z = 84`, classic Kyiv Metro blue-and-steel turnstiles + `"MetroHallSign"` saying `М  МАЙДАН НЕЗАЛЕЖНОСТІ`).

CRITICAL: Every floor, wall, step, and ceiling in the underground area must be `CanCollide=True` (except glass doors/turnstile beams where players might brush) and must NOT poke above `Y = -1.2` anywhere outside the stairwell walls! Keep total parts around 160–240 parts. Import `math`, `random`, and `from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER`.
""",
    },
    {
        "id": "agent4_streetscape",
        "file": "mod_streetscape.py",
        "lang": "python",
        "prompt": SHARED_PY_CONTEXT + """
TASK: Write `def build_kyiv_streetscape(b, rng) -> str:` returning `b.folder("KyivStreetscape", items)`.
Add iconic Kyiv urban realism across Khreshchatyk Boulevard, Maidan plazas, and the Conservatory lawn:

1. **Kyiv Historic Double-Globe Cast-Iron Streetlamps** (~22 lamps total):
   - Placed along BOTH sidewalks of Khreshchatyk (`Z = -34.0` and `Z = +34.0`, at `X = -180, -130, -80, -30, 20, 70, 125, 175, 225, 275`), plus around the North Plaza perimeter (`(-46, -90), (46, -90), (-46, -155), (46, -155)`) and South Plaza edges (`(-62, 110), (68, 110)`).
   - Each lamp: dark cast-iron stepped base, slender fluted post (`height = 17.0`), ornate twin curved arms at `Y = 16.0`, two frosted glass spherical globes (`SHAPE_BALL`, diameter `1.8`, named `"StreetLampGlobe"` with `LitCapableWindow` or subtle warm PointLight `enabled=False` so dusk/night presets automatically light up the whole boulevard!).

2. **Kyiv Trolleybus Overhead Catenary Poles & Wires** along Khreshchatyk Boulevard:
   - Tall slim steel transit poles along `Z = -32.5` and `Z = +32.5` (`X = -150, -60, 30, 120, 210, 300, 390`), cross-span support wires at `Y = 18.0`, and twin longitudinal dark-metal contact wires running down Khreshchatyk at `Z = -22.5` and `Z = +22.5`, `Y = 17.5` (`CanCollide=False`).

3. **Snow-Dusted Bare Winter Kyiv Chestnut Trees** (~16 trees):
   - Placed along the **Conservatory Winter Lawn** (`X = -114..-72, Z = 54..102`), along the **Khreshchatyk Chestnut Allee** sidewalk (`Z = -38.5` at `X = -160, -105, 140, 200, 260`), and on the **Instytutska Hillside** (`X = 165..220, Z = 185..245`).
   - Built realistically for December winter (NOT green blobs!): gnarled dark-bark trunk (`cyl_y`), 4–5 angled primary limbs, secondary snow-dusted winter twigs (`Wood` + thin `Snow` accent caps), and granite tree-pit curbs on sidewalks.

4. **Kyiv Street Furniture**:
   - Cast-iron & dark-timber park benches (with armrests & backrests) along the North Plaza fountains, Conservatory lawn, and Hotel Ukraine esplanade (`Y = 36.6`).
   - Classic dark-iron sidewalk bollards separating Khreshchatyk curb from the South/North Plaza sidewalks, plus dark-green Kyiv street litter bins near the bus station and metro entrance.

Keep total parts around 220–320 parts. Ensure NO trees or benches block the crowd center (`-60..65, 40..190`) or roadways (`Z = -30..+30`). Import `math`, `random`, and `from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER`.
""",
    },
    {
        "id": "agent5_crowd_pickets",
        "file": "mod_crowd_pickets.py",
        "lang": "python",
        "prompt": SHARED_PY_CONTEXT + """
TASK: Write `def build_animated_picket_and_pitchfork_crowd(b, rng) -> str:` returning `b.folder("AnimatedPicketCrowd", items)`.
The user specifically asked for:
**"the humans need to be pushing up and down pickets, with some pitch forks also"** (peaceful/stylized civic protest props — picket signs & rustic folk/agricultural wooden-handle pitchforks held upright and pumped rhythmically up and down in the air!).

Build ~95 rich, clearly recognizable baked Roblox human figures distributed across the South Star Plaza (in front of the Spire & Yolka), Khreshchatyk Boulevard (in front of the Civic Stage), and North Plaza (avoiding all building/Spire/Yolka/Stage/Spawn exclusion zones!):
- **~65 Picket Sign Holders** (Model name `"PicketHolder_01"`..`"PicketHolder_65"`):
  * Grounded winter-dressed human figure: dark boots/legs, winter coat torso (muted Kyiv winter palette: charcoal, navy, dark olive, burgundy, slate), scarf accent, head (`SHAPE_BALL`, warm skin tone), knit winter beanie/hat, left arm by side.
  * **Animated Pumping Group** — IMPORTANT: Give EVERY part that moves up-and-down together the exact name prefix `"PumpPart"` so Luau can lift and lower them smoothly as a single synchronized rigid assembly without breaking offsets!
    - Right raised forearm/sleeve (`Name="PumpPart_Arm"`) gripping the wooden picket handle
    - Tall wooden picket pole (`Name="PumpPart_Pole"`, `Wood`, height `7.5..9.5` studs)
    - Crisp rectangular picket placard board (`Name="PumpPart_Sign"`, `SmoothPlastic`, size `(4.2, 2.4, 0.18)` or `(3.6, 2.6, 0.18)`, white / Ukraine blue / yellow cardboard with thin wood backing) — ALSO name a few hero boards `"PumpPart_SignBoard"` so Luau attaches crisp Ukrainian civic SurfaceGui slogans (`УКРАЇНА — ЄВРОПА`, `КИЇВ • МАЙДАН`, `ЗА ГІДНІСТЬ`, `МИР • СВОБОДА`, `ВІЛЬНА УКРАЇНА`, `МАЙДАН`, `УКРАЇНА ПОНАД УСЕ`)!

- **~30 Rustic Pitchfork Holders** (Model name `"PitchforkHolder_01"`..`"PitchforkHolder_30"`):
  * Same grounded winter-dressed Ukrainian citizen figure (coat, scarf, head, beanie, legs, left arm).
  * **Animated Pumping Group** (all named `"PumpPart_..."` so Luau pumps the arm + entire pitchfork up and down smoothly in chant cadence!):
    - Raised right gripping arm (`Name="PumpPart_Arm"`)
    - Long rustic wooden shaft (`Name="PumpPart_Shaft"`, `Wood`, `cyl_y`, radius `0.11`, height `8.2..9.6` studs)
    - Horizontal forged-iron crossbar (`Name="PumpPart_Crossbar"`, `Metal`, dark steel `(68, 72, 78)`, width `1.8`, height `0.18`, depth `0.18`) at top of shaft
    - 3 or 4 vertical steel prongs/tines (`Name="PumpPart_Tine"`, `Metal`, height `1.85`, width `0.10`, depth `0.10`) rising cleanly from the crossbar, with a small blue-and-yellow ribbon tied near the neck of some pitchforks (`Name="PumpPart_Ribbon"`).

- **12 Strolling Pedestrians** (Model name `"WalkerNPC_01"`..`"WalkerNPC_12"` placed inside a subfolder `b.folder("StrollingPedestrians", ...)`):
  * Full winter-dressed figure with a transparent `"WalkRoot"` part at ground level `(x, 0, z)` so Luau can smoothly walk them along sidewalk & plaza loops!

EXCLUSION ZONES (never spawn inside):
- Spire: `(x-8)**2 + (z-158)**2 < 460`
- Yolka: `(x+32)**2 + (z-114)**2 < 220`
- Stage: `-76 < x < -36 and -12 < z < 44`
- Conservatory: `x < -60 and z > 125`
- Globus curve: `(x-8)**2 + (z-158)**2 > 52**2 and z > 192`
- North skylight: `-12 < x < 20 and -184 < z < -92`
- North dome: `(x-4)**2 + (z+226)**2 < 820`
- Spawn clearing: `x**2 + (z-42)**2 < 100`
- Also place 10 of the PicketHolders & PitchforkHolders right near the spawn overlook (`X = -24..+26, Z = 55..105`) facing the Stage/Khreshchatyk so the player sees them pumping up and down immediately upon spawning!

Keep total parts around 750–950 parts (clean, lightweight `CanCollide=False` on crowd limbs/props). Import `math`, `random`, and `from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER`.
""",
    },
    {
        "id": "agent6_runtime_lua",
        "file": "mod_runtime_v4.lua",
        "lang": "lua",
        "prompt": """
You are writing a clean, production-grade Roblox Luau ServerScript snippet that will be appended to `MaidanRuntime.server.lua`.
ONLY output valid Luau code inside a single ```lua ... ``` block. No commentary outside the block.

CONTEXT:
The workspace now contains:
1. `workspace:FindFirstChild("AnimatedPicketCrowd")` containing:
   - Models named `"PicketHolder_*"` and `"PitchforkHolder_*"`. Inside each model are BaseParts whose `Name` starts with `"PumpPart"` (e.g., `"PumpPart_Arm"`, `"PumpPart_Pole"`, `"PumpPart_Sign"`, `"PumpPart_SignBoard"`, `"PumpPart_Shaft"`, `"PumpPart_Crossbar"`, `"PumpPart_Tine"`, `"PumpPart_Ribbon"`).
   - Also some parts named `"PumpPart_Sign"` or `"PumpPart_SignBoard"` that should get crisp Ukrainian civic SurfaceGui protest slogans (`УКРАЇНА — ЄВРОПА`, `КИЇВ • МАЙДАН`, `ЗА ГІДНІСТЬ`, `МИР • СВОБОДА`, `ВІЛЬНА УКРАЇНА`, `МАЙДАН`, `НАРОД РАЗОМ`) on BOTH `Enum.NormalId.Front` and `Enum.NormalId.Back`!
   - A subfolder `"StrollingPedestrians"` containing models `"WalkerNPC_*"`, each with a `"WalkRoot"` BasePart.
2. `workspace:FindFirstChild("DetailedKyivTransit")` containing:
   - `"KyivBus_Route24_Detailed"` with sliding door parts named `"BusDoor_FrontL"`, `"BusDoor_FrontR"`, `"BusDoor_MidL"`, `"BusDoor_MidR"`.
   - `"MovingBus_01"`, `"MovingBus_02"`, `"MovingTrolley_01"` each with a `"DriveRoot"` BasePart at its center.
3. `workspace:FindFirstChild("UndergroundMetroGlobus")` containing sign parts named `"UndergroundSign_Main"`, `"UndergroundSign_Metro"`, `"MetroHallSign"`, and `"GlobusShop_1"`..`"GlobusShop_6"`.
4. `workspace:FindFirstChild("KyivStreetscape")` containing `"StreetLampGlobe"` parts (which should also toggle warm Neon on night presets if desired).

TASK — Write clean, zero-error Luau code implementing ALL 5 features:
1. **Picket & Pitchfork Up-and-Down Pumping Animation (`RunService.Heartbeat`)**:
   - Scan `AnimatedPicketCrowd` for every `"PicketHolder_*"` and `"PitchforkHolder_*"` model.
   - Cache all `"PumpPart*"` descendants with their `baseCF = part.CFrame`, plus a per-holder `phase`, `freq` (around `3.2..4.6` rad/s for realistic rhythmic protest chanting!), `amp` (`1.35..2.15` studs vertical travel so the up-and-down pumping is unmistakable from both street level AND Trade Unions balcony!), and spatial wave coordinate `wavePos = (x * 0.015 + z * 0.015)`.
   - On every Heartbeat (using stride=2 rolling update for silky 60 FPS), compute an energetic chant-pump curve:
     * Combine individual rhythmic pumping with a rolling stadium/plaza wave surge: `local surge = 0.65 + 0.35 * math.sin(t * 0.75 - h.wavePos)`
     * `local raw = math.sin(t * h.freq + h.phase)` -> sharp energetic upward thrust (`local thrust = (raw > 0 and math.pow(raw, 0.72) or raw * 0.65)`)
     * `local dy = (thrust * 0.5 + 0.5) * h.amp * surge`
     * Apply vertical world-Y lift `CFrame.new(0, dy, 0) * p.baseCF * CFrame.Angles(0, 0, thrust * 0.055)` so every part of the arm + pole + sign (or arm + shaft + crossbar + tines) moves UP AND DOWN together as one rigid pumping motion!
   - Also spawn ~50 extra runtime picket/pitchfork pumpers in `DenseCrowdSea` or attach SurfaceGui slogans to every `"PumpPart_Sign"` / `"PumpPart_SignBoard"` (alternating crisp white/blue/yellow backgrounds with readable Ukrainian civic text on Front and Back!).

2. **Animated Kyivpastrans Bus Doors (Route 24 at Bus Station)**:
   - Every 10 seconds, smoothly slide `"BusDoor_FrontL"` / `"BusDoor_MidL"` left (`-X` by 1.6 studs) and `"BusDoor_FrontR"` / `"BusDoor_MidR"` right (`+X` by 1.6 studs) over 1.2s, hold open 4.5s, then slide shut smoothly.

3. **Moving Khreshchatyk Transit Fleet**:
   - For `"MovingBus_01"` (eastbound `+X`, wrapping `X = 140 -> 430`), `"MovingBus_02"` (westbound `-X`, wrapping `X = 430 -> 140`), and `"MovingTrolley_01"` (westbound `-X`, wrapping `X = 430 -> 140`):
   - Pre-cache each part's offset relative to `DriveRoot.CFrame:ToObjectSpace(part.CFrame)`.
   - Each Heartbeat, advance `x` smoothly (`speed = 24..30` studs/sec, pausing briefly for 2.5s when passing the bus stop near `X = 188` for Bus 01!) and update every part's CFrame via `newRootCF * relCF`.

4. **Strolling Pedestrians**:
   - Assign each `"WalkerNPC_*"` a closed waypoint loop along open sidewalks (Khreshchatyk north/south curb, North Plaza promenade, Bus Station walkway, and Underground passage!) and smoothly move & face them along the path with a gentle walking bob (`math.abs(math.sin(t * 7)) * 0.22`).

5. **Underground Signage & Subtle Ambient Soundscape**:
   - Attach clean SurfaceGuis to `"UndergroundSign_Main"` (`ПЕРЕХІД  •  ГЛОБУС  •  МЕТРО`), `"UndergroundSign_Metro"` (`← М  МАЙДАН НЕЗАЛЕЖНОСТІ`), `"MetroHallSign"` (`М  МАЙДАН НЕЗАЛЕЖНОСТІ  •  ВХІД`), and `"GlobusShop_1"`..`"GlobusShop_6"` (Kyiv café/bookstore/bakery names like `КАВ'ЯРНЯ`, `КНИГИ`, `ВИПІЧКА`, `СУВЕНІРИ`, `КВІТИ`, `ГЛОБУС`).
   - Add a `TeleportLandmark` handler extension? No, `LANDMARK_SPAWNS` is already in `MaidanRuntime.server.lua` (we'll add `Underground` there directly). Just keep this module self-contained using `local RunService = game:GetService("RunService")` and `pcall` safety so it never errors even if a part is missing!
""",
    },
]


def call_agent(agent: dict) -> dict:
    t0 = time.perf_counter()
    payload = {
        "model": MODEL,
        "temperature": 0.25,
        "max_tokens": 6000,
        "chat_template_kwargs": {"enable_thinking": False},
        "messages": [
            {"role": "system", "content": "You are an expert Roblox 3D procedural geometry and Luau engineer. Output ONLY clean, bug-free, complete code inside a single fenced code block."},
            {"role": "user", "content": agent["prompt"]},
        ],
    }
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = time.perf_counter() - t0
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    comp_toks = usage.get("completion_tokens", 0)
    tps = comp_toks / dt if dt > 0 else 0.0

    # Extract fenced code block
    m = re.search(r"```(?:python|lua|luau)?\s*\n(.*?)```", content, re.DOTALL)
    code = m.group(1).strip() if m else content.strip()
    out_file = MOD_DIR / agent["file"]
    out_file.write_text(code + "\n", encoding="utf-8")
    return {
        "id": agent["id"],
        "file": str(out_file),
        "seconds": round(dt, 2),
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": comp_toks,
        "tps": round(tps, 1),
        "lines": len(code.splitlines()),
    }


def main() -> None:
    t_start = time.perf_counter()
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(AGENTS)) as ex:
        futs = [ex.submit(call_agent, a) for a in AGENTS]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
            print(f"[DONE] {res['id']}: {res['lines']} lines, {res['completion_tokens']} tok in {res['seconds']}s ({res['tps']} tok/s)")

    total_dt = time.perf_counter() - t_start
    total_toks = sum(r["completion_tokens"] for r in results)
    agg_tps = total_toks / total_dt if total_dt > 0 else 0.0
    summary = {
        "model": MODEL,
        "agents": len(AGENTS),
        "wall_seconds": round(total_dt, 2),
        "total_completion_tokens": total_toks,
        "aggregate_tps": round(agg_tps, 1),
        "results": sorted(results, key=lambda r: r["id"]),
    }
    (ROOT / "erika_swarm_v4_stats.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n=== SWARM COMPLETE: {total_toks} tokens in {total_dt:.2f}s ({agg_tps:.1f} aggregate tok/s across 2x RTX 4090) ===")


if __name__ == "__main__":
    main()
