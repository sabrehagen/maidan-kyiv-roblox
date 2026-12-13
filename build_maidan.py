#!/usr/bin/env python3
"""
build_maidan.py (v3 — True 1:1 Satellite-Scale Maidan Nezalezhnosti, Kyiv)

Scale: 1 meter = 2.0 Roblox studs (human height ~5.2 studs).
Map axes match the Google Earth / Maps satellite overhead image directly:
  -X = SW down Khreshchatyk Boulevard
  +X = NE toward European Square
  -Z = NW (Top of satellite: North Plaza, Round Globus Dome, Trade Unions, Main Post Office)
  +Z = SE (Bottom of satellite: South Star Plaza, Independence Spire, Curved Globus, Conservatory, Hotel Ukraine Hill)

Verified Roblox Enum.PartType:
  SHAPE_BALL = 0, SHAPE_BLOCK = 1, SHAPE_CYLINDER = 2
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import List, Optional, Tuple
from xml.sax.saxutils import escape

# ---------------------------------------------------------------------------
# Verified Roblox Enums
# ---------------------------------------------------------------------------
MAT = {
    "Plastic": 256,
    "SmoothPlastic": 272,
    "Neon": 288,
    "Wood": 512,
    "WoodPlanks": 528,
    "Marble": 784,
    "Slate": 800,
    "Concrete": 816,
    "Limestone": 820,
    "Granite": 832,
    "Pavement": 836,
    "Brick": 848,
    "Cobblestone": 880,
    "Sandstone": 912,
    "Foil": 1072,
    "Metal": 1088,
    "Grass": 1280,
    "Fabric": 1312,
    "Snow": 1328,
    "Asphalt": 1376,
    "Ice": 1536,
    "Glass": 1568,
}

SHAPE_BALL = 0
SHAPE_BLOCK = 1
SHAPE_CYLINDER = 2


def pack_color3uint8(r: int, g: int, b: int) -> int:
    return (0xFF << 24) | (max(0, min(255, int(r))) << 16) | (max(0, min(255, int(g))) << 8) | max(0, min(255, int(b)))


def rot_xyz(rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> Tuple[float, ...]:
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    ax = ((1.0, 0.0, 0.0), (0.0, cx, -sx), (0.0, sx, cx))
    ay = ((cy, 0.0, sy), (0.0, 1.0, 0.0), (-sy, 0.0, cy))
    az = ((cz, -sz, 0.0), (sz, cz, 0.0), (0.0, 0.0, 1.0))

    def mm(a, b):
        return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))

    m = mm(mm(ay, ax), az)
    return (m[0][0], m[0][1], m[0][2], m[1][0], m[1][1], m[1][2], m[2][0], m[2][1], m[2][2])


def look_at_rot(pos: Tuple[float, float, float], target: Tuple[float, float, float]) -> Tuple[float, ...]:
    fx, fy, fz = target[0] - pos[0], target[1] - pos[1], target[2] - pos[2]
    flen = math.sqrt(fx * fx + fy * fy + fz * fz)
    zx, zy, zz = -fx / flen, -fy / flen, -fz / flen
    rx, ry, rz = zz, 0.0, -zx
    rlen = math.sqrt(rx * rx + rz * rz)
    if rlen < 1e-6:
        rx, ry, rz = 1.0, 0.0, 0.0
    else:
        rx, ry, rz = rx / rlen, 0.0, rz / rlen
    ux = zy * rz - zz * ry
    uy = zz * rx - zx * rz
    uz = zx * ry - zy * rx
    return (rx, ux, zx, ry, uy, zy, rz, uz, zz)


def cframe_xml(x: float, y: float, z: float, rot: Tuple[float, ...] = (1, 0, 0, 0, 1, 0, 0, 0, 1)) -> str:
    return (
        f'<CoordinateFrame name="CFrame">'
        f"<X>{x:.4f}</X><Y>{y:.4f}</Y><Z>{z:.4f}</Z>"
        f"<R00>{rot[0]:.6f}</R00><R01>{rot[1]:.6f}</R01><R02>{rot[2]:.6f}</R02>"
        f"<R10>{rot[3]:.6f}</R10><R11>{rot[4]:.6f}</R11><R12>{rot[5]:.6f}</R12>"
        f"<R20>{rot[6]:.6f}</R20><R21>{rot[7]:.6f}</R21><R22>{rot[8]:.6f}</R22>"
        f"</CoordinateFrame>"
    )


def color3_xml(prop_name: str, r: int, g: int, b: int) -> str:
    return f'<Color3 name="{prop_name}"><R>{r/255.0:.5f}</R><G>{g/255.0:.5f}</G><B>{b/255.0:.5f}</B></Color3>'


def transform_local(origin: Tuple[float, float, float], yaw: float, lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
    c, s = math.cos(yaw), math.sin(yaw)
    return (origin[0] + lx * c + lz * s, origin[1] + ly, origin[2] - lx * s + lz * c)


class RbxBuilder:
    def __init__(self) -> None:
        self._ref = 0
        self.part_count = 0
        self.light_count = 0

    def next_ref(self) -> str:
        self._ref += 1
        return f"RBX{self._ref:06d}"

    def item(self, cls: str, props: List[str], children: Optional[List[str]] = None) -> str:
        return f'<Item class="{cls}" referent="{self.next_ref()}"><Properties>{"".join(props)}</Properties>{"".join(children or [])}</Item>'

    def folder(self, name: str, children: List[str]) -> str:
        return self.item("Folder", [f'<string name="Name">{escape(name)}</string>'], children)

    def model(self, name: str, children: List[str]) -> str:
        return self.item("Model", [f'<string name="Name">{escape(name)}</string>'], children)

    def point_light(self, color: Tuple[int, int, int], brightness: float = 1.8, light_range: float = 48.0, enabled: bool = False) -> str:
        self.light_count += 1
        return self.item(
            "PointLight",
            [
                '<string name="Name">PointLight</string>',
                color3_xml("Color", *color),
                f'<float name="Brightness">{brightness:.3f}</float>',
                f'<float name="Range">{light_range:.2f}</float>',
                '<bool name="Shadows">true</bool>',
                f'<bool name="Enabled">{"true" if enabled else "false"}</bool>',
            ],
        )

    def spot_light(self, color: Tuple[int, int, int], brightness: float = 3.5, light_range: float = 110.0, angle: float = 60.0, face: int = 1, enabled: bool = False) -> str:
        self.light_count += 1
        return self.item(
            "SpotLight",
            [
                '<string name="Name">SpotLight</string>',
                color3_xml("Color", *color),
                f'<float name="Brightness">{brightness:.3f}</float>',
                f'<float name="Range">{light_range:.2f}</float>',
                f'<float name="Angle">{angle:.2f}</float>',
                f'<token name="Face">{face}</token>',
                '<bool name="Shadows">true</bool>',
                f'<bool name="Enabled">{"true" if enabled else "false"}</bool>',
            ],
        )

    def part(
        self,
        name: str,
        pos: Tuple[float, float, float],
        size: Tuple[float, float, float],
        color: Tuple[int, int, int],
        material: str = "Concrete",
        rot: Optional[Tuple[float, ...]] = None,
        shape: int = SHAPE_BLOCK,
        transparency: float = 0.0,
        reflectance: float = 0.0,
        can_collide: bool = True,
        cast_shadow: bool = True,
        children: Optional[List[str]] = None,
        cls: str = "Part",
    ) -> str:
        self.part_count += 1
        r = rot if rot is not None else (1, 0, 0, 0, 1, 0, 0, 0, 1)
        props = [
            f'<string name="Name">{escape(name)}</string>',
            '<bool name="Anchored">true</bool>',
            f'<bool name="CanCollide">{"true" if can_collide else "false"}</bool>',
            f'<bool name="CastShadow">{"true" if cast_shadow else "false"}</bool>',
            cframe_xml(pos[0], pos[1], pos[2], r),
            f'<Vector3 name="size"><X>{max(0.05, size[0]):.4f}</X><Y>{max(0.05, size[1]):.4f}</Y><Z>{max(0.05, size[2]):.4f}</Z></Vector3>',
            f'<Color3uint8 name="Color3uint8">{pack_color3uint8(*color)}</Color3uint8>',
            f'<token name="Material">{MAT[material]}</token>',
            f'<float name="Transparency">{transparency:.4f}</float>',
            f'<float name="Reflectance">{reflectance:.4f}</float>',
            '<token name="TopSurface">0</token>',
            '<token name="BottomSurface">0</token>',
        ]
        if cls == "Part":
            props.append(f'<token name="shape">{shape}</token>')
        return self.item(cls, props, children)

    def wedge(
        self,
        name: str,
        pos: Tuple[float, float, float],
        size: Tuple[float, float, float],
        color: Tuple[int, int, int],
        material: str = "Slate",
        rot: Optional[Tuple[float, ...]] = None,
        can_collide: bool = True,
    ) -> str:
        return self.part(name, pos, size, color, material, rot=rot, can_collide=can_collide, cls="WedgePart")

    def cyl_y(
        self,
        name: str,
        pos: Tuple[float, float, float],
        radius: float,
        height: float,
        color: Tuple[int, int, int],
        material: str = "Marble",
        transparency: float = 0.0,
        reflectance: float = 0.0,
        can_collide: bool = True,
        cast_shadow: bool = True,
    ) -> str:
        d = radius * 2.0
        return self.part(
            name, pos, (height, d, d), color, material,
            rot=rot_xyz(0.0, 0.0, math.pi / 2.0), shape=SHAPE_CYLINDER,
            transparency=transparency, reflectance=reflectance,
            can_collide=can_collide, cast_shadow=cast_shadow,
        )

    def cyl_z(
        self,
        name: str,
        pos: Tuple[float, float, float],
        radius: float,
        length: float,
        color: Tuple[int, int, int],
        material: str = "SmoothPlastic",
    ) -> str:
        d = radius * 2.0
        return self.part(
            name, pos, (length, d, d), color, material,
            rot=rot_xyz(0.0, math.pi / 2.0, 0.0), shape=SHAPE_CYLINDER,
        )

    def script(self, cls: str, name: str, source: str) -> str:
        safe = source.replace("]]>", "]]]]><![CDATA[>")
        return self.item(
            cls,
            [
                f'<string name="Name">{escape(name)}</string>',
                f'<ProtectedString name="Source"><![CDATA[{safe}]]></ProtectedString>',
                '<bool name="Disabled">false</bool>',
            ],
        )


# ---------------------------------------------------------------------------
# Realistic Overcast Kyiv Palette
# ---------------------------------------------------------------------------
C_ASPHALT = (58, 60, 66)
C_PLAZA_STONE = (132, 134, 138)
C_PLAZA_LIGHT = (168, 168, 166)
C_PLAZA_DARK = (92, 95, 100)
C_SNOW = (212, 216, 222)
C_LAWN_WINTER = (78, 88, 72)

C_HOTEL_STONE = (158, 148, 134)
C_HOTEL_PIER = (178, 168, 154)
C_HOTEL_DARK = (114, 106, 98)
C_HOTEL_CORNICE = (196, 188, 176)

C_GLOBUS_GLASS = (176, 190, 198)
C_GLOBUS_RIB = (112, 120, 128)
C_WATER_ICE = (114, 132, 146)

C_MARBLE = (226, 226, 222)
C_MARBLE_SHADE = (192, 192, 188)
C_ARCH_DARK = (44, 48, 54)
C_BRONZE = (54, 48, 38)
C_GOLD = (214, 176, 62)

C_CONS_WHITE = (232, 230, 224)
C_CONS_ROOF = (196, 200, 204)

C_TRADE_WHITE = (214, 216, 220)
C_TRADE_RIB = (188, 192, 198)

C_POST_STONE = (154, 144, 132)
C_POST_TRIM = (178, 170, 158)
C_SLATE_ROOF = (94, 98, 106)
C_TERRACOTTA_ROOF = (138, 92, 78)

C_KYIV_OCHRE = (178, 164, 142)
C_KYIV_CREAM = (198, 192, 180)
C_WINDOW_DAY = (46, 52, 60)

C_TENT_OLIVE = (88, 96, 66)
C_TENT_KHAKI = (178, 166, 136)
C_TENT_WHITE = (224, 220, 212)
C_TENT_GREEN = (54, 68, 46)

C_STAGE_BLACK = (34, 36, 40)
C_STAGE_TRUSS = (148, 152, 158)
C_UA_BLUE = (12, 84, 174)
C_UA_YELLOW = (238, 204, 28)
C_EU_BLUE = (14, 48, 138)
C_BUS_YELLOW = (232, 186, 30)
C_BUS_BLUE = (24, 72, 142)


# ---------------------------------------------------------------------------
# 1. Exact Satellite Street Grid: Khreshchatyk + Cross Street + North/South Plazas
# ---------------------------------------------------------------------------
def build_roads_and_plazas(b: RbxBuilder) -> str:
    items: List[str] = []

    # Flush East Sidewalk slab along Bus Station & Metro Entrance (X=85..380, Z=31..72, split around Metro stairwell X=140..152, Z=42.8..68.5)
    items.append(b.part("EastSidewalk_W", (112.5, -0.35, 51.5), (55.0, 0.9, 41.0), C_PLAZA_STONE, "Pavement"))
    items.append(b.part("EastSidewalk_E", (266.0, -0.35, 51.5), (228.0, 0.9, 41.0), C_PLAZA_STONE, "Pavement"))
    items.append(b.part("EastSidewalk_MetroFront", (146.0, -0.35, 36.9), (12.0, 0.9, 11.8), C_PLAZA_STONE, "Pavement"))
    items.append(b.part("EastSidewalk_MetroBack", (146.0, -0.35, 70.25), (12.0, 0.9, 3.5), C_PLAZA_STONE, "Pavement"))

    # Wide city base ground split around Metro stairwell shaft (X=139.5..152.5, Z=42.5..68.0) so players walk straight underground!
    items.append(b.part("KyivCityGround_W", (-330.25, -3.5, 40), (939.5, 5, 1600), C_PLAZA_DARK, "Concrete"))
    items.append(b.part("KyivCityGround_E", (476.25, -3.5, 40), (647.5, 5, 1600), C_PLAZA_DARK, "Concrete"))
    items.append(b.part("KyivCityGround_N", (146.0, -3.5, -358.75), (13.0, 5, 802.5), C_PLAZA_DARK, "Concrete"))
    items.append(b.part("KyivCityGround_S", (146.0, -3.5, 454.0), (13.0, 5, 772.0), C_PLAZA_DARK, "Concrete"))

    # --- Khreshchatyk Boulevard (8 lanes, 64 studs wide, Z=0 straight on E side, gentle SW curve on W side!) ---
    # East & central straight section (X = -80 .. +460, Z = 0)
    items.append(b.part("KhreshchatykEastMain", (190, -0.5, 0), (540, 1, 62), C_ASPHALT, "Asphalt"))
    # Gently curving SW section (X = -80 .. -460, curving smoothly toward +Z just like satellite!)
    for ci in range(6):
        t = (ci + 0.5) / 6.0
        cx = -80.0 - t * 360.0
        cz = 48.0 * (t ** 1.65)
        slope = 48.0 * 1.65 * (t ** 0.65) / 360.0
        yaw = +math.atan(slope)
        items.append(b.part(f"KhreshchatykCurve_{ci}", (cx, -0.5, cz), (70, 1, 62), C_ASPHALT, "Asphalt", rot=rot_xyz(0, yaw, 0)))

    # Road markings (double center line + lane dashes + crosswalks at main Maidan intersection!)
    items.append(b.part("KhreshCenterLine", (190, 0.04, 0), (520, 0.08, 0.8), (210, 212, 214), "SmoothPlastic", can_collide=False))
    for lx in range(-60, 420, 24):
        for lz in (-18, -9, 9, 18):
            items.append(b.part("LaneDash", (lx, 0.04, lz), (10, 0.08, 0.35), (186, 190, 194), "SmoothPlastic", can_collide=False))
    # Crosswalks around the X=+72 intersection
    for wz in range(-26, 28, 5):
        items.append(b.part("CrosswalkW", (42, 0.05, wz), (10, 0.08, 2.2), (218, 220, 222), "SmoothPlastic", can_collide=False))
        items.append(b.part("CrosswalkE", (102, 0.05, wz), (10, 0.08, 2.2), (218, 220, 222), "SmoothPlastic", can_collide=False))

    # --- Perpendicular Vertical Cross-Street (Mykhailivska North -> Alley of Heroes / Instytutska South) ---
    # North branch at X = +72 (between North Plaza and Trade Unions Building)
    items.append(b.part("MykhailivskaNorth", (72, -0.48, -165), (36, 1, 280), C_ASPHALT, "Asphalt"))
    # South branch angling slightly east-southeast (X = +72 at Z=0 -> X = +126 at Z=+310, matching satellite!)
    items.append(b.part("InstytutskaSouth", (96, -0.48, 168), (34, 1, 300), C_ASPHALT, "Asphalt", rot=rot_xyz(0, -0.17, 0)))

    # --- NORTH PLAZA (Top center of satellite: X = -62 .. +54, Z = -268 .. -31) ---
    items.append(b.part("NorthPlazaPaving", (-4, -0.35, -142), (116, 1, 224), C_PLAZA_STONE, "Pavement"))
    # Curved semicircular north apse crowning the North Plaza
    items.append(b.cyl_y("NorthPlazaApse", (0, -0.34, -226), 54.0, 1.0, C_PLAZA_LIGHT, "Pavement"))
    # Iconic long central skylight / fountain strip (clearly visible down center of North Plaza!)
    items.append(b.part("NorthCentralSkylightRim", (4, 0.6, -138), (16, 1.4, 78), C_PLAZA_DARK, "Granite"))
    items.append(b.part("NorthCentralSkylightGlass", (4, 1.4, -138), (12, 0.8, 74), C_GLOBUS_GLASS, "Glass", transparency=0.2, reflectance=0.35))
    # 6 matching round fountains/planters flanking the central strip (3 left, 3 right — exact satellite feature!)
    for fz in (-164, -138, -112):
        for fx in (-16, 24):
            items.append(b.cyl_y("NorthSideFountainRim", (fx, 0.55, fz), 8.2, 1.2, C_PLAZA_LIGHT, "Granite"))
            items.append(b.cyl_y("NorthSideFountainInner", (fx, 0.85, fz), 6.6, 0.8, C_WATER_ICE, "Ice"))
    # Iconic LARGE ROUND NORTH GLOBUS DOME at (X = +4, Z = -226, radius = 24!)
    items.append(b.cyl_y("NorthGlobusBase", (4, 1.0, -226), 25.0, 2.0, C_PLAZA_DARK, "Granite"))
    for ri, (rr, ry, rh) in enumerate([(23.5, 3.0, 2.8), (19.5, 5.6, 2.6), (14.0, 8.0, 2.2), (7.5, 9.8, 1.6)]):
        items.append(b.cyl_y(f"NorthGlobusDome_{ri}", (4, ry, -226), rr, rh, C_GLOBUS_GLASS, "Glass", transparency=0.22, reflectance=0.45))
        items.append(b.cyl_y(f"NorthGlobusRib_{ri}", (4, ry + rh / 2.0, -226), rr + 0.25, 0.35, C_GLOBUS_RIB, "Metal"))

    # --- SOUTH MONUMENTAL PLAZA (Bottom center of satellite: X = -92 .. +82, Z = +31 .. +235) ---
    items.append(b.part("SouthPlazaBase", (-4, -0.35, 134), (178, 1, 206), C_PLAZA_STONE, "Cobblestone"))
    # Iconic CIRCULAR STAR-MOSAIC PAVEMENT centered directly under the Independence Monument (X=+8, Z=+158)!
    items.append(b.cyl_y("StarPlazaOuterRing", (8, -0.22, 158), 58.0, 1.0, C_PLAZA_DARK, "Granite"))
    items.append(b.cyl_y("StarPlazaMidRing", (8, -0.18, 158), 53.0, 1.0, C_PLAZA_STONE, "Granite"))
    # 8-pointed light-granite star rays radiating around the Independence Monument (visible on satellite!)
    for si in range(4):
        ang = si * (math.pi / 4.0)
        items.append(b.part(f"StarRay_{si}", (8, -0.12, 158), (104.0, 0.95, 10.5), C_PLAZA_LIGHT, "Granite", rot=rot_xyz(0, ang, 0), can_collide=False))
    items.append(b.cyl_y("StarPlazaCenterDisc", (8, -0.08, 158), 22.0, 0.95, C_PLAZA_LIGHT, "Granite"))

    # Small green/winter lawn park terrace in front of Conservatory (visible in satellite SW of intersection!)
    items.append(b.part("ConservatoryLawn", (-92, -0.15, 78), (58, 1.0, 62), C_LAWN_WINTER, "Grass"))
    items.append(b.cyl_y("ConservatoryFountain", (-50, 0.4, 84), 8.5, 1.1, C_PLAZA_DARK, "Granite"))

    # --- TERRACED HILLSIDE RISING BEHIND SOUTH PLAZA TO HOTEL UKRAINE (Z = +235 .. +420, Y = 0 -> 36) ---
    # Sloped hillside behind Globus & Floral Clock (bottom of satellite!)
    items.append(b.part("InstytutskaHillEast", (225, 12.0, 265), (220, 24, 150), C_LAWN_WINTER, "Grass"))
    items.append(b.part("HotelHillPlateau", (28, 18.0, 365), (360, 36, 170), (96, 94, 90), "Concrete"))
    items.append(b.part("HotelHillFrontWall", (28, 18.0, 280), (320, 36, 4.0), C_HOTEL_DARK, "Granite"))
    items.append(b.part("HotelHillEsplanade", (28, 36.2, 305), (260, 0.8, 52), C_PLAZA_LIGHT, "Granite"))

    # Iconic KYIV FLORAL CLOCK embedded in the hillside slope (visible white circle in bottom-right of satellite!)
    fc_x, fc_z = 148.0, 224.0
    items.append(b.cyl_y("FloralClockRim", (fc_x, 4.0, fc_z), 12.5, 2.0, C_PLAZA_LIGHT, "Marble"))
    items.append(b.cyl_y("FloralClockDial", (fc_x, 4.8, fc_z), 10.5, 1.0, C_SNOW, "Snow"))
    items.append(b.part("FloralClockHand1", (fc_x + 3.0, 5.5, fc_z), (7.5, 0.4, 0.9), C_BRONZE, "Metal"))
    items.append(b.part("FloralClockHand2", (fc_x, 5.5, fc_z - 2.5), (0.8, 0.4, 6.0), C_BRONZE, "Metal"))

    # Iconic Pedestrian Footbridge crossing over Instytutska Street at bottom-right (X=+112, Z=+252)!
    items.append(b.part("InstytutskaFootbridgeDeck", (112, 24.0, 252), (82, 2.2, 10.0), C_PLAZA_LIGHT, "Concrete", rot=rot_xyz(0, 0.14, 0)))
    items.append(b.part("FootbridgeRailN", (112, 26.8, 247.3), (82, 3.2, 0.6), C_GLOBUS_RIB, "Metal", rot=rot_xyz(0, 0.14, 0)))
    items.append(b.part("FootbridgeRailS", (112, 26.8, 256.7), (82, 3.2, 0.6), C_GLOBUS_RIB, "Metal", rot=rot_xyz(0, 0.14, 0)))

    # Climbable grand granite staircase from South Plaza up to Hotel Ukraine plateau
    for st in range(36):
        items.append(b.part(f"HotelClimbStep_{st}", (82, (st + 1) * 0.5, 214 + st * 1.9), (14, st + 1.0, 2.2), C_PLAZA_LIGHT, "Granite"))

    return b.folder("RoadsAndPlazas", items)


# ---------------------------------------------------------------------------
# 2. Independence Monument / Spire (Монумент Незалежності) — True 1:1 Scale (124 studs = 62m)
# ---------------------------------------------------------------------------
def build_independence_spire(b: RbxBuilder) -> str:
    items: List[str] = []
    cx, cz = 8.0, 158.0

    # Stepped circular marble & granite pedestal
    items.append(b.cyl_y("SpireStep1", (cx, 0.9, cz), 16.5, 1.8, C_PLAZA_DARK, "Granite"))
    items.append(b.cyl_y("SpireStep2", (cx, 2.2, cz), 14.0, 1.2, C_MARBLE_SHADE, "Marble"))

    # Baroque-classical white marble temple base (Y = 2.8 .. 22.0)
    items.append(b.part("SpirePavilionCore", (cx, 12.2, cz), (15.0, 18.8, 15.0), C_MARBLE, "Marble"))
    for dx, dz, sx, sz in [(0, 7.6, 6.4, 0.7), (0, -7.6, 6.4, 0.7), (7.6, 0, 0.7, 6.4), (-7.6, 0, 0.7, 6.4)]:
        items.append(b.part("PavilionArchRecess", (cx + dx, 11.2, cz + dz), (sx, 12.2, sz), C_ARCH_DARK, "Slate"))
    for sx in (-1, 1):
        for sz in (-1, 1):
            for ox, oz in ((7.9, 5.4), (5.4, 7.9)):
                items.append(b.cyl_y("PavilionCol", (cx + sx * ox, 11.8, cz + sz * oz), 0.75, 17.6, C_MARBLE, "Marble"))
    items.append(b.part("PavilionCornice", (cx, 22.0, cz), (19.0, 2.2, 19.0), C_MARBLE, "Marble"))
    items.append(b.part("PavilionGoldTrim", (cx, 23.4, cz), (17.2, 0.85, 17.2), C_GOLD, "Metal", reflectance=0.35))
    items.append(b.part("PavilionBaroqueDome", (cx, 24.4, cz), (13.5, 13.5, 13.5), (128, 130, 136), "Slate", shape=SHAPE_BALL))
    items.append(b.cyl_y("SpireBaseDrum", (cx, 30.2, cz), 4.5, 3.2, C_MARBLE_SHADE, "Marble"))

    # Tall slender white fluted triumphal column (Y = 32 .. 108)
    for y0, y1, rad in [(32.0, 58.0, 3.3), (58.0, 84.0, 3.0), (84.0, 108.0, 2.7)]:
        h = y1 - y0
        ym = (y0 + y1) / 2.0
        items.append(b.cyl_y("SpireShaft", (cx, ym, cz), rad, h, C_MARBLE, "Marble"))
        for fi in range(8):
            ang = fi * math.pi / 4.0
            items.append(
                b.part(
                    "SpireFlute",
                    (cx + math.cos(ang) * rad, ym, cz + math.sin(ang) * rad),
                    (0.32, h - 0.5, 0.38),
                    C_MARBLE_SHADE,
                    "Marble",
                    rot=rot_xyz(0, -ang, 0),
                    can_collide=False,
                )
            )

    # Flared Gilded Corinthian Capital (Y = 108 .. 115)
    items.append(b.cyl_y("CapitalLower", (cx, 109.2, cz), 3.4, 2.6, C_GOLD, "Metal", reflectance=0.4))
    items.append(b.part("CapitalAbacus", (cx, 111.8, cz), (8.4, 2.8, 8.4), C_GOLD, "Metal", reflectance=0.45))
    items.append(b.cyl_y("CapitalCrown", (cx, 114.2, cz), 2.8, 2.2, C_GOLD, "Metal", reflectance=0.45))

    # Dark Bronze Berehynia Statue with gilded viburnum wreath (Y = 115 .. 131)
    items.append(b.cyl_y("BerehyniaRobe", (cx, 119.5, cz), 1.6, 8.4, C_BRONZE, "Metal", reflectance=0.25))
    items.append(b.part("BerehyniaTorso", (cx, 124.2, cz), (2.4, 3.4, 1.8), C_BRONZE, "Metal"))
    items.append(b.part("BerehyniaHead", (cx, 127.0, cz), (1.7, 1.7, 1.7), C_BRONZE, "Metal", shape=SHAPE_BALL))
    items.append(b.part("BerehyniaArmL", (cx - 3.2, 127.6, cz), (1.1, 6.2, 1.0), C_BRONZE, "Metal", rot=rot_xyz(0, 0, 0.58)))
    items.append(b.part("BerehyniaArmR", (cx + 3.2, 127.6, cz), (1.1, 6.2, 1.0), C_BRONZE, "Metal", rot=rot_xyz(0, 0, -0.58)))
    items.append(b.part("BerehyniaWreath", (cx, 130.8, cz), (8.8, 1.2, 1.0), C_GOLD, "Metal", reflectance=0.5))

    # Evening uplights (auto-enabled in BlueHour/Dusk/Night presets)
    for ux, uz in [(cx - 7, cz - 7), (cx + 7, cz - 7)]:
        items.append(
            b.part(
                "SpireUplight",
                (ux, 23.0, uz),
                (1.0, 0.4, 1.0),
                C_GOLD,
                "Metal",
                can_collide=False,
                children=[b.spot_light((255, 224, 162), brightness=4.2, light_range=120.0, angle=58.0, face=1, enabled=False)],
            )
        )

    return b.model("IndependenceSpire", items)


# ---------------------------------------------------------------------------
# 3. Curved Concave Globus Glass Amphitheater & Dome (Directly behind Spire!)
# ---------------------------------------------------------------------------
def build_south_globus_amphitheater(b: RbxBuilder) -> str:
    items: List[str] = []
    # Matches the unmistakable concave semicircular curved glass & stone amphitheater at bottom-center of satellite!
    arc_cx, arc_cz = 8.0, 158.0  # Concentric with the Independence Monument star plaza!
    arc_r = 74.0

    # 9 curved sloped-glass segments sweeping from angle -42° to +42° behind the Spire (+Z side)
    num_seg = 9
    for i in range(num_seg):
        frac = (i / (num_seg - 1)) * 2.0 - 1.0  # -1 .. +1
        ang = frac * 0.72  # ~ +/- 41 degrees
        sx = arc_cx + math.sin(ang) * arc_r
        sz = arc_cz + math.cos(ang) * arc_r
        # Face inward toward the Spire (-Z direction at ang=0)
        yaw = ang
        # Sloped silver-white glazed roof rising backward away from plaza toward Hotel Ukraine hill!
        slope_rot = rot_xyz(-0.48, yaw, 0.0)
        items.append(b.part(f"GlobusArcGlass_{i}", (sx, 14.0, sz), (19.5, 1.2, 42.0), C_GLOBUS_GLASS, "Glass", rot=slope_rot, transparency=0.16, reflectance=0.38))
        items.append(b.part(f"GlobusArcBack_{i}", (sx, 12.6, sz), (19.0, 1.2, 40.0), (148, 156, 162), "Concrete", rot=slope_rot))
        items.append(b.part(f"GlobusArcRib_{i}", (sx, 14.6, sz), (0.6, 1.0, 42.4), C_GLOBUS_RIB, "Metal", rot=slope_rot))
        # Curved stone front parapet wall at base of glass wall
        fx = arc_cx + math.sin(ang) * (arc_r - 17.0)
        fz = arc_cz + math.cos(ang) * (arc_r - 17.0)
        items.append(b.part(f"GlobusFrontWall_{i}", (fx, 3.8, fz), (16.5, 7.6, 2.4), C_PLAZA_DARK, "Granite", rot=rot_xyz(0, yaw, 0)))

    # Twin corner cylindrical pavilion towers flanking the curved Globus arc (clearly visible on satellite!)
    for side in (-1, 1):
        ang = side * 0.78
        tx = arc_cx + math.sin(ang) * (arc_r - 12.0)
        tz = arc_cz + math.cos(ang) * (arc_r - 12.0)
        items.append(b.cyl_y("GlobusCornerTurret", (tx, 14.0, tz), 8.2, 28.0, C_MARBLE_SHADE, "Limestone"))
        items.append(b.cyl_y("GlobusTurretCap", (tx, 29.0, tz), 9.0, 2.2, C_GLOBUS_RIB, "Metal"))

    # South Globus Circular Glass Dome perched directly behind the curved amphitheater (visible at bottom-center of satellite!)
    dx, dz = 10.0, 256.0
    items.append(b.cyl_y("SouthGlobusDomeBase", (dx, 24.0, dz), 22.0, 6.0, C_PLAZA_LIGHT, "Granite"))
    for ri, (rr, ry, rh) in enumerate([(20.5, 28.5, 3.0), (16.5, 31.2, 2.6), (11.0, 33.4, 2.2)]):
        items.append(b.cyl_y(f"SouthGlobusDome_{ri}", (dx, ry, dz), rr, rh, C_GLOBUS_GLASS, "Glass", transparency=0.2, reflectance=0.42))
        items.append(b.cyl_y(f"SouthGlobusRib_{ri}", (dx, ry + rh / 2.0, dz), rr + 0.2, 0.35, C_GLOBUS_RIB, "Metal"))

    return b.model("SouthGlobusAmphitheater", items)


# ---------------------------------------------------------------------------
# 4. Hotel Ukraine (Готель «Україна») — Crowning the Hilltop at (X=+22, Z=+350, Y=36)
# ---------------------------------------------------------------------------
def build_hotel_ukraine(b: RbxBuilder, rng: random.Random) -> str:
    items: List[str] = []
    origin = (22.0, 36.0, 348.0)
    # Facing straight North (-Z) overlooking the Independence Spire and entire Maidan!
    yaw = math.pi  # Local +Z points to world -Z (toward Maidan!)
    rot = rot_xyz(0.0, yaw, 0.0)

    def loc(lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
        return transform_local(origin, yaw, lx, ly, lz)

    # Heavy granite base podium (Y=0..18 local)
    items.append(b.part("HotelPodium", loc(0, 9.0, 0), (156, 18, 44), C_HOTEL_DARK, "Granite", rot=rot))
    # Broad 14-story central slab (Y=18..126 local -> world top Y=162!)
    items.append(b.part("HotelCenterSlab", loc(0, 72.0, 0), (88, 108, 38), C_HOTEL_STONE, "Limestone", rot=rot))

    # Flanking 10-story stepped wings
    for side, wx in (("West", -60.0), ("East", 60.0)):
        items.append(b.part(f"HotelWing{side}", loc(wx, 57.0, 4.0), (34, 80, 36), C_HOTEL_STONE, "Limestone", rot=rot))
        items.append(b.part(f"WingCornice{side}", loc(wx, 98.0, 4.0), (36.5, 2.5, 38.5), C_HOTEL_CORNICE, "Concrete", rot=rot))
        items.append(b.part(f"WingParapet{side}", loc(wx, 101.2, 4.0), (35.0, 3.8, 37.0), C_HOTEL_DARK, "Slate", rot=rot))
        for bi in range(5):
            px = wx - 13.0 + bi * 6.5
            items.append(b.part("WingPier", loc(px, 57.0, 22.6), (1.5, 80, 1.5), C_HOTEL_PIER, "Limestone", rot=rot))
        for fl in range(9):
            wy = 23.0 + fl * 8.0
            for col in range(4):
                wx_win = wx - 9.75 + col * 6.5
                wname = "LitCapableWindow" if rng.random() < 0.42 else "HotelWindow"
                items.append(b.part(wname, loc(wx_win, wy, 22.4), (3.8, 5.0, 0.6), C_WINDOW_DAY, "Glass", rot=rot, reflectance=0.22, can_collide=False))

    # Central vertical ribs, horizontal cornices & 12×10 windows
    for bi in range(11):
        px = -37.5 + bi * 7.5
        items.append(b.part("HotelVertPier", loc(px, 72.0, 19.8), (1.8, 108, 1.8), C_HOTEL_PIER, "Limestone", rot=rot))
    for cy in (18.5, 52.0, 104.0, 126.5):
        items.append(b.part("HotelBeltCornice", loc(0, cy, 0.8), (92, 2.6, 41.5), C_HOTEL_CORNICE, "Concrete", rot=rot))
    for fl in range(12):
        wy = 23.5 + fl * 8.2
        for col in range(10):
            wx_win = -33.75 + col * 7.5
            wname = "LitCapableWindow" if rng.random() < 0.45 else "HotelWindow"
            items.append(b.part(wname, loc(wx_win, wy, 19.4), (4.4, 5.2, 0.6), C_WINDOW_DAY, "Glass", rot=rot, reflectance=0.22, can_collide=False))

    # Rooftop overhanging crown & Ukrainian/English signage facing Maidan (-Z = local +Z)
    items.append(b.part("HotelRoofCrown", loc(0, 130.5, 0), (84, 6.5, 34), C_HOTEL_DARK, "Slate", rot=rot))
    items.append(b.part("HotelUkraineSignCenter", loc(0, 129.5, 20.6), (54, 6.8, 0.9), (52, 62, 74), "Metal", rot=rot))
    items.append(b.part("HotelUkraineSignLeft", loc(-60, 101.2, 23.0), (22, 4.0, 0.8), (52, 62, 74), "Metal", rot=rot))
    items.append(b.part("HotelUkraineSignRight", loc(60, 101.2, 23.0), (22, 4.0, 0.8), (52, 62, 74), "Metal", rot=rot))

    return b.model("HotelUkraine", items)


# ---------------------------------------------------------------------------
# 5. Kyiv Conservatory (National Music Academy) — Exact SW Footprint at (X=-96, Z=+178)
# ---------------------------------------------------------------------------
def build_kyiv_conservatory(b: RbxBuilder) -> str:
    items: List[str] = []
    # Exact satellite position & slight ~8° angle facing the square (+X / -Z)!
    origin = (-98.0, 0.0, 178.0)
    yaw = 0.14
    rot = rot_xyz(0.0, yaw, 0.0)
    w, d = 70.0, 86.0

    def loc(lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
        return transform_local(origin, yaw, lx, ly, lz)

    # Main bright ivory-white neoclassical palace
    items.append(b.part("ConsGroundCore", loc(-2, 8.0, 0), (w - 4, 16.0, d - 4), C_ARCH_DARK, "Slate", rot=rot))
    # 7 dark arched portals along BOTH the North (-Z, facing Khreshchatyk) and East (+X, facing Spire) facades!
    for pi in range(7):
        px = -w / 2.0 + 4.0 + pi * ((w - 8.0) / 6.0)
        items.append(b.part("ConsNorthPier", loc(px, 8.0, -d / 2.0 + 1.8), (3.4, 16.0, 4.0), C_CONS_WHITE, "Limestone", rot=rot))
    for pi in range(8):
        pz = -d / 2.0 + 4.0 + pi * ((d - 8.0) / 7.0)
        items.append(b.part("ConsEastPier", loc(w / 2.0 - 1.8, 8.0, pz), (4.0, 16.0, 3.4), C_CONS_WHITE, "Limestone", rot=rot))

    items.append(b.part("ConsBelt", loc(0, 16.8, 0), (w + 1.5, 2.2, d + 1.5), C_CONS_WHITE, "Limestone", rot=rot))
    items.append(b.part("ConsUpperCore", loc(-2, 29.0, 2), (w - 6, 23.0, d - 6), (208, 206, 200), "Limestone", rot=rot))

    # Tall slender white Corinthian columns wrapping both the North (-Z) and East (+X) facades!
    for ci in range(12):
        cx_col = -w / 2.0 + 5.0 + ci * ((w - 10.0) / 11.0)
        items.append(b.cyl_y("ConsColN", loc(cx_col, 28.5, -d / 2.0 + 0.5), 0.78, 22.0, C_CONS_WHITE, "Marble"))
    for ci in range(14):
        cz_col = -d / 2.0 + 5.0 + ci * ((d - 10.0) / 13.0)
        items.append(b.cyl_y("ConsColE", loc(w / 2.0 - 0.5, 28.5, cz_col), 0.78, 22.0, C_CONS_WHITE, "Marble"))

    items.append(b.part("ConsEntablature", loc(0, 42.2, 0), (w + 2.5, 3.6, d + 2.5), C_CONS_WHITE, "Limestone", rot=rot))
    # Pale gray-white hipped pitched roof (clearly visible on satellite!)
    items.append(b.wedge("ConsRoofW", loc(-w / 4.0, 48.0, 0), (d + 1.0, 8.4, w / 2.0 + 1.0), C_CONS_ROOF, "Slate", rot=rot_xyz(0, yaw + math.pi / 2.0, 0)))
    items.append(b.wedge("ConsRoofE", loc(w / 4.0, 48.0, 0), (d + 1.0, 8.4, w / 2.0 + 1.0), C_CONS_ROOF, "Slate", rot=rot_xyz(0, yaw - math.pi / 2.0, 0)))
    # Lower L-wing extending SW behind Conservatory (matches exact satellite footprint!)
    items.append(b.part("ConsSouthAnnex", loc(-46, 18.0, 22), (38, 36, 48), C_CONS_WHITE, "Limestone", rot=rot))
    items.append(b.part("ConservatorySign", loc(0, 16.8, -d / 2.0 - 1.1), (48, 2.2, 0.4), (48, 52, 58), "Metal", rot=rot))

    return b.model("KyivConservatory", items)


# ---------------------------------------------------------------------------
# 6. Trade Unions Building + Clock Tower — Exact L-Shaped NE Corner (Top-Right of Satellite!)
# ---------------------------------------------------------------------------
def build_trade_unions(b: RbxBuilder, rng: random.Random) -> str:
    items: List[str] = []

    # Wing 1: Facing West along Mykhailivska Street (X = +116, Z = -126, length = 148)
    items.append(b.part("TradeWingWest", (118, 34.0, -126), (34, 68, 150), C_TRADE_WHITE, "Concrete"))
    items.append(b.part("TradeWingWestRoof", (118, 69.2, -126), (36, 2.4, 152), C_TRADE_RIB, "Concrete"))
    # Vertical white modernist fins & ribbon windows facing the North Plaza (-X)
    for fz in range(-194, -52, 8):
        items.append(b.part("TradeFinW", (100.4, 34.0, fz), (1.3, 68, 0.9), C_TRADE_WHITE, "Concrete"))
    for fl in range(6):
        fy = 16.0 + fl * 8.6
        items.append(b.part("TradeGlassW", (100.9, fy, -126), (0.4, 4.4, 140), C_WINDOW_DAY, "Glass"))

    # Wing 2: Turning 90° East along Khreshchatyk (X = +194, Z = -64, length = 148)
    items.append(b.part("TradeWingSouth", (192, 34.0, -64), (144, 68, 34), C_TRADE_WHITE, "Concrete"))
    items.append(b.part("TradeWingSouthRoof", (192, 69.2, -64), (146, 2.4, 36), C_TRADE_RIB, "Concrete"))
    for fx in range(122, 262, 8):
        items.append(b.part("TradeFinS", (fx, 34.0, -46.4), (0.9, 68, 1.3), C_TRADE_WHITE, "Concrete"))
    for fl in range(6):
        fy = 16.0 + fl * 8.6
        items.append(b.part("TradeGlassS", (192, fy, -46.9), (138, 4.4, 0.4), C_WINDOW_DAY, "Glass"))

    # Iconic Corner Clock Tower right at the SW corner (X = +104, Z = -50, height = 98!)
    cx, cz = 104.0, -50.0
    items.append(b.part("ClockTowerShaft", (cx, 48.0, cz), (16, 96, 16), C_TRADE_WHITE, "Concrete"))
    items.append(b.part("ClockTowerCap", (cx, 97.2, cz), (17.5, 2.4, 17.5), C_TRADE_RIB, "Concrete"))
    items.append(
        b.part(
            "TradeUnionsClockFace",
            (cx, 84.0, cz),
            (16.8, 14.0, 16.8),
            (18, 22, 30),
            "SmoothPlastic",
            children=[b.point_light((255, 214, 92), brightness=2.0, light_range=55.0, enabled=False)],
        )
    )

    return b.model("TradeUnionsBuilding", items)


# ---------------------------------------------------------------------------
# 7. Main Post Office (NW Corner) & Curved Khreshchatyk Stalinist Arcade (Left of Satellite!)
# ---------------------------------------------------------------------------
def build_post_office_and_west_khreshchatyk(b: RbxBuilder, rng: random.Random) -> str:
    items: List[str] = []

    # L-Shaped Main Post Office at NW corner (X = -102, Z = -96) matching exact satellite shape!
    # East wing facing North Plaza (+X)
    items.append(b.part("PostOfficeEastWing", (-92, 30.0, -108), (38, 60, 118), C_POST_STONE, "Sandstone"))
    items.append(b.part("PostOfficeEastRoof", (-92, 62.0, -108), (40, 4.0, 120), C_SLATE_ROOF, "Slate"))
    # Terracotta-roofed historic block extending West at top-left of Post Office (visible on satellite!)
    items.append(b.part("PostOfficeNorthWing", (-156, 26.0, -168), (112, 52, 42), C_POST_STONE, "Sandstone"))
    items.append(b.part("PostOfficeNorthRoof", (-156, 54.0, -168), (115, 4.0, 45), C_TERRACOTTA_ROOF, "Slate"))

    # Monumental South Portico of Main Post Office facing Khreshchatyk (+Z) with giant 2-story dark arches
    items.append(b.part("PostPorticoBack", (-112, 12.0, -52), (82, 24, 24), C_ARCH_DARK, "Slate"))
    for px in range(-146, -72, 12):
        items.append(b.part("PostPorticoPier", (px, 12.0, -40.5), (3.8, 24, 4.4), C_POST_STONE, "Granite"))
    items.append(b.part("PostPorticoUpper", (-112, 42.0, -52), (84, 36, 28), C_POST_STONE, "Sandstone"))
    items.append(b.part("PostPorticoCornice", (-112, 61.5, -52), (88, 3.0, 32), C_POST_TRIM, "Limestone"))
    items.append(b.part("PostOfficeSign", (-112, 24.5, -38.0), (36, 3.0, 0.6), (42, 46, 54), "Metal"))

    # Curving Stalinist-baroque Khreshchatyk Arcade sweeping West-Southwest (exact satellite curve!)
    for bi in range(6):
        t = (bi + 0.5) / 6.0
        bx = -152.0 - t * 280.0
        bz = -48.0 + 44.0 * (t ** 1.6)
        slope = 44.0 * 1.6 * (t ** 0.6) / 280.0
        yaw = +math.atan(slope)
        rot = rot_xyz(0, yaw, 0)
        bw, bh, bd = 54.0, 56.0, 34.0

        def loc(lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
            return transform_local((bx, 0.0, bz), yaw, lx, ly, lz)

        items.append(b.part(f"KhreshArcadeGround_{bi}", loc(0, 11.0, -2), (bw - 2, 22, bd - 6), C_ARCH_DARK, "Slate", rot=rot))
        for px in (-20, -7, 7, 20):
            items.append(b.part("KhreshPier", loc(px, 11.0, bd / 2 - 2), (3.6, 22, 4.0), C_POST_STONE, "Granite", rot=rot))
        items.append(b.part(f"KhreshArcadeUpper_{bi}", loc(0, 39.0, 0), (bw + 2, 34, bd), C_POST_STONE, "Sandstone", rot=rot))
        items.append(b.part(f"KhreshArcadeCornice_{bi}", loc(0, 57.2, 0), (bw + 4, 2.6, bd + 2.5), C_POST_TRIM, "Limestone", rot=rot))
        items.append(b.part(f"KhreshArcadeRoof_{bi}", loc(0, 60.0, 0), (bw, 3.2, bd - 2), C_SLATE_ROOF, "Slate", rot=rot))
        for fl in range(3):
            wy = 28.0 + fl * 9.0
            for wx in (-18, -6, 6, 18):
                wname = "LitCapableWindow" if rng.random() < 0.35 else "KhreshWin"
                items.append(b.part(wname, loc(wx, wy, bd / 2 + 0.25), (4.2, 5.2, 0.5), C_WINDOW_DAY, "Glass", rot=rot, can_collide=False))

    # South-side Khreshchatyk historic blocks opposite the curved arcade (bottom-left of satellite!)
    for bi in range(4):
        bx = -205.0 - bi * 64.0
        bz = 112.0 + bi * 16.0
        srot = rot_xyz(0, +0.22, 0)
        items.append(b.part(f"SouthKhreshBlock_{bi}", (bx, 25.0, bz), (64, 50, 38), C_KYIV_OCHRE, "Sandstone", rot=srot))
        items.append(b.part(f"SouthKhreshRoof_{bi}", (bx, 51.5, bz), (66, 3.2, 40), C_TERRACOTTA_ROOF, "Slate", rot=srot))
        for fl in range(3):
            for wx in (-20, -7, 7, 20):
                p = transform_local((bx, 0, bz), +0.22, wx, 14.0 + fl * 11.0, -19.2)
                items.append(b.part("SouthKhreshWin", p, (4.4, 5.4, 0.5), C_WINDOW_DAY, "Glass", rot=srot, can_collide=False))
    # Iconic Stalinist Corner Spire Building down Khreshchatyk (visible down center-right of protest photo!)
    items.append(b.part("KhreshSpireTowerBase", (-270, 28.0, 48), (44, 56, 40), C_KYIV_OCHRE, "Sandstone"))
    for fl in range(4):
        for wz in (-12, -4, 4, 12):
            items.append(b.part("SpireTowerWin", (-247.7, 12.0 + fl * 11.0, 48 + wz), (0.5, 5.2, 4.0), C_WINDOW_DAY, "Glass", can_collide=False))
    items.append(b.part("KhreshSpireTurret1", (-270, 66.0, 48), (18, 20, 18), C_POST_TRIM, "Limestone"))
    items.append(b.cyl_y("KhreshSpireNeedle", (-270, 88.0, 48), 0.8, 24.0, C_SLATE_ROOF, "Metal"))

    return b.model("MainPostOfficeAndKhreshchatyk", items)


# ---------------------------------------------------------------------------
# 8. Adjacent Building East ("Museum of Jellyfish" block) + Bus Station + Kyiv Buses
# ---------------------------------------------------------------------------
def build_east_adjacent_and_bus_station(b: RbxBuilder, rng: random.Random) -> str:
    items: List[str] = []

    # --- Adjacent Building East of Cross-Street (Khreshchatyk 7/11 / Museum of Jellyfish block in satellite!) ---
    ax, az = 246.0, 108.0
    items.append(b.part("AdjacentEastBuilding", (ax, 27.0, az), (144, 54, 42), C_KYIV_CREAM, "Limestone"))
    items.append(b.part("AdjacentEastCornice", (ax, 55.2, az), (148, 2.6, 45), C_POST_TRIM, "Limestone"))
    items.append(b.part("AdjacentEastRoof", (ax, 58.0, az), (144, 3.2, 42), C_SLATE_ROOF, "Slate"))
    for fl in range(4):
        wy = 12.0 + fl * 10.5
        for wx in range(-62, 66, 12):
            wname = "LitCapableWindow" if rng.random() < 0.4 else "AdjWin"
            items.append(b.part(wname, (ax + wx, wy, az - 21.3), (4.8, 5.6, 0.5), C_WINDOW_DAY, "Glass", can_collide=False))

    # East flanking Trade Unions continuation block (top-right of satellite!)
    items.append(b.part("EastNorthBlock", (325, 28.0, -76), (112, 56, 46), C_KYIV_OCHRE, "Limestone"))
    items.append(b.part("EastNorthRoof", (325, 57.5, -76), (115, 3.2, 48), C_SLATE_ROOF, "Slate"))

    # --- Maidan Bus Station Pavilion right along South Khreshchatyk curb (X = +188, Z = +42) ---
    sx, sz = 188.0, 42.0
    shelter = [
        b.part("BusPlatform", (sx, 0.25, sz), (40, 0.7, 12), C_PLAZA_LIGHT, "Granite"),
        b.part("ShelterBackGlass", (sx, 4.8, sz + 4.4), (34, 8.6, 0.35), (156, 174, 186), "Glass", transparency=0.4),
        b.part("ShelterCanopy", (sx, 9.6, sz + 0.5), (38, 0.7, 9.5), (62, 68, 76), "Metal"),
        b.part("ShelterCanopySnow", (sx, 10.1, sz + 0.5), (37.5, 0.28, 9.0), C_SNOW, "Snow"),
        b.part(
            "BusStationSign",
            (sx, 10.8, sz - 4.0),
            (30, 2.2, 0.5),
            C_BUS_BLUE,
            "SmoothPlastic",
            children=[b.point_light((225, 236, 255), brightness=1.8, light_range=38.0, enabled=False)],
        ),
        b.part("BusTimetableBoard", (sx + 10.5, 5.0, sz + 3.6), (7.0, 5.2, 0.45), (228, 230, 234), "SmoothPlastic"),
        b.part("BenchSeat1", (sx - 8.0, 1.7, sz + 2.2), (8.0, 0.45, 2.0), (122, 92, 64), "WoodPlanks"),
        b.part("BenchSeat2", (sx + 2.0, 1.7, sz + 2.2), (6.5, 0.45, 2.0), (122, 92, 64), "WoodPlanks"),
    ]
    for px in (sx - 16, sx - 5, sx + 5, sx + 16):
        shelter.append(b.part("ShelterPost", (px, 4.8, sz + 4.0), (0.55, 9.2, 0.55), (48, 52, 58), "Metal"))
    items.append(b.model("MaidanBusStation", shelter))

    # Metro "M" Entrance Pavilion right at the Khreshchatyk/Instytutska transit hub (X = +146, Z = +46)
    mx, mz = 146.0, 46.0
    metro = [
        b.part("MetroCanopy", (mx, 8.8, mz), (14, 0.8, 12), (46, 78, 60), "Metal"),
        b.part("MetroWallW", (mx - 6.2, 4.2, mz), (0.8, 8.4, 11), C_PLAZA_DARK, "Granite"),
        b.part("MetroWallE", (mx + 6.2, 4.2, mz), (0.8, 8.4, 11), C_PLAZA_DARK, "Granite"),
        b.part("MetroSignBoard", (mx, 10.0, mz - 6.1), (13.4, 2.0, 0.5), (22, 92, 56), "SmoothPlastic"),
        b.part("MetroPylon", (mx - 8.5, 6.5, mz - 5.5), (0.7, 13.0, 0.7), (48, 52, 58), "Metal"),
        b.part("MetroM", (mx - 8.5, 14.4, mz - 5.5), (3.0, 3.2, 0.6), (34, 186, 98), "SmoothPlastic"),
    ]
    items.append(b.model("MetroEntrance", metro))

    # Walkable Route 24 bus & moving Khreshchatyk transit fleet are now built by modules/mod_buses_traffic.py
    return b.folder("EastAdjacentAndBusStation", items)


# ---------------------------------------------------------------------------
# 9. Iconic Yolka Tree, Black-Truss Civic Stage, Canvas Warming Tents & Flagpoles
# ---------------------------------------------------------------------------
def build_gathering_props(b: RbxBuilder) -> str:
    items: List[str] = []

    # Iconic Conical Maidan "Yolka" Frame on the South Plaza between Spire & Khreshchatyk (X=-32, Z=+114)
    yx, yz = -32.0, 114.0
    yolka = [b.cyl_y("YolkaMast", (yx, 29.0, yz), 0.65, 58.0, C_STAGE_TRUSS, "Metal")]
    for ti, (ty, rad, h, col) in enumerate([
        (5.5, 8.8, 8.0, (44, 66, 52)),
        (13.0, 7.5, 7.4, C_UA_BLUE),
        (20.0, 6.2, 7.0, (224, 224, 228)),
        (27.0, 5.0, 7.0, C_UA_YELLOW),
        (34.0, 3.9, 6.8, C_UA_BLUE),
        (40.5, 2.8, 6.2, (42, 72, 52)),
        (46.5, 1.8, 5.6, C_UA_YELLOW),
        (52.0, 0.9, 5.0, C_UA_BLUE),
    ]):
        yolka.append(b.cyl_y(f"YolkaTier_{ti}", (yx, ty, yz), rad, h, col, "Fabric"))
        yolka.append(b.cyl_y(f"YolkaRing_{ti}", (yx, ty + h / 2.0, yz), rad + 0.25, 0.45, C_STAGE_TRUSS, "Metal"))
    yolka.append(b.part("YolkaBanner", (yx, 20.0, yz), (11.4, 12.5, 11.4), C_UA_BLUE, "SmoothPlastic"))
    items.append(b.model("MaidanYolkaTree", yolka))

    # Realistic Matte-Black Steel-Truss Civic Stage facing East/South across the crowd (X=-56, Z=+16)
    sx, sz = -56.0, 16.0
    stage = [
        b.part("StageDeck", (sx, 2.6, sz), (20, 5.2, 34), C_STAGE_BLACK, "Metal"),
        b.part("StageBackWall", (sx - 8.5, 14.5, sz), (2.2, 19.0, 32), C_STAGE_BLACK, "Metal"),
        b.part("StageSideN", (sx, 14.0, sz - 15.5), (18, 18.0, 1.6), (116, 120, 126), "Metal"),
        b.part("StageSideS", (sx, 14.0, sz + 15.5), (18, 18.0, 1.6), (116, 120, 126), "Metal"),
        b.part("StageRoof", (sx, 25.0, sz), (22, 2.2, 36), C_STAGE_BLACK, "Metal"),
        b.part("ScaffN1", (sx - 6, 12.5, sz - 21), (1.0, 25, 1.0), C_STAGE_TRUSS, "Metal"),
        b.part("ScaffN2", (sx + 5, 12.5, sz - 21), (1.0, 25, 1.0), C_STAGE_TRUSS, "Metal"),
        b.part("ScaffS1", (sx - 6, 12.5, sz + 21), (1.0, 25, 1.0), C_STAGE_TRUSS, "Metal"),
        b.part("ScaffS2", (sx + 5, 12.5, sz + 21), (1.0, 25, 1.0), C_STAGE_TRUSS, "Metal"),
        b.part(
            "StageBannerMain",
            (sx - 6.8, 14.5, sz),
            (0.6, 13.0, 26.0),
            C_UA_BLUE,
            "SmoothPlastic",
            children=[b.point_light((195, 220, 255), brightness=2.4, light_range=60.0, enabled=False)],
        ),
        # White support truck beside stage
        b.part("StageTruckBox", (sx - 20, 5.2, sz - 24), (17.5, 7.6, 8.2), (212, 210, 204), "Metal"),
        b.part("StageTruckCab", (sx - 9, 4.0, sz - 24), (6.0, 5.6, 7.6), (222, 220, 214), "SmoothPlastic"),
    ]
    items.append(b.model("MaidanCivicStage", stage))

    # Realistic Pitched-Roof Olive/Khaki/White Canvas Warming Tents across North & South Plazas
    tent_specs = [
        (42, 48, 16, 11, C_TENT_OLIVE, 0.15),
        (56, 74, 15, 11, C_TENT_WHITE, -0.1),
        (68, 98, 14, 10, C_TENT_GREEN, 0.2),
        (28, -56, 15, 11, C_TENT_KHAKI, 0.05),
        (-36, -64, 14, 10, C_TENT_OLIVE, -0.1),
        (-48, 154, 14, 10, C_TENT_WHITE, 0.2),
        (54, 164, 13, 9.5, C_TENT_KHAKI, -0.15),
    ]
    for ti, (tx, tz, tw, td, col, yaw) in enumerate(tent_specs):
        rot = rot_xyz(0, yaw, 0)
        rot_opp = rot_xyz(0, yaw + math.pi, 0)
        t_parts = [
            b.part("TentWalls", (tx, 2.8, tz), (tw, 5.6, td), col, "Fabric", rot=rot),
            b.wedge("TentRoofA", transform_local((tx, 0, tz), yaw, 0, 7.6, -td / 4.0), (tw + 0.6, 4.2, td / 2.0 + 0.4), col, "Fabric", rot=rot),
            b.wedge("TentRoofB", transform_local((tx, 0, tz), yaw, 0, 7.6, td / 4.0), (tw + 0.6, 4.2, td / 2.0 + 0.4), col, "Fabric", rot=rot_opp),
        ]
        items.append(b.model(f"CivicTent_{ti + 1}", t_parts))

    # Tall Flagpoles
    for fi, (fx, fz) in enumerate([(34, 112), (-18, 48), (38, -44)]):
        items.append(
            b.model(
                f"SquareFlagpole_{fi + 1}",
                [
                    b.cyl_y("FlagMast", (fx, 22.0, fz), 0.26, 44.0, C_STAGE_TRUSS, "Metal"),
                    b.part("PlazaFlagTop", (fx + 4.4, 41.2, fz), (8.6, 2.4, 0.14), C_UA_BLUE, "Fabric", can_collide=False),
                    b.part("PlazaFlagBottom", (fx + 4.4, 38.8, fz), (8.6, 2.4, 0.14), C_UA_YELLOW, "Fabric", can_collide=False),
                ],
            )
        )

    return b.folder("CivicGatheringProps", items)


# ---------------------------------------------------------------------------
# 10. Crowd Packed Across South Plaza, Khreshchatyk & North Plaza (~1,200 baked + ~1,500 runtime)
# ---------------------------------------------------------------------------
def build_baked_crowd(b: RbxBuilder, rng: random.Random) -> str:
    coat_palette = [
        (22, 24, 28), (34, 38, 44), (46, 48, 54), (28, 32, 38),
        (52, 54, 60), (38, 34, 34), (30, 40, 52), (58, 44, 42),
        (42, 50, 44), (24, 28, 34), (72, 70, 68), (18, 56, 112),
    ]
    hat_palette = [
        (28, 30, 36), (48, 46, 44), (82, 72, 64), (112, 46, 48),
        (24, 54, 96), (176, 172, 166), (42, 56, 46),
    ]
    skin_tones = [(222, 192, 168), (212, 180, 156), (230, 202, 178)]

    def is_blocked(x: float, z: float) -> bool:
        if (x - 8) ** 2 + (z - 158) ** 2 < 400:
            return True  # Spire base
        if (x + 32) ** 2 + (z - 114) ** 2 < 180:
            return True  # Yolka tree
        if -72 < x < -40 and -8 < z < 40:
            return True  # Civic Stage
        if x < -62 and z > 128:
            return True  # Conservatory
        if (x - 8) ** 2 + (z - 158) ** 2 > 54 ** 2 and z > 195:
            return True  # Curved Globus wall
        if -8 < x < 16 and -180 < z < -96:
            return True  # North central skylight
        if (x - 4) ** 2 + (z + 226) ** 2 < 780:
            return True  # North round Globus dome
        if x ** 2 + (z - 42) ** 2 < 64:
            return True  # Spawn clearing
        return False

    # 12 Interactive Hero Citizens at key landmarks
    hero_spots = [
        (8, 0, 128, 0.0, True),       # Independence Spire
        (-56, 0, 134, 1.2, False),    # By Conservatory
        (-20, 0, 102, 0.4, True),     # By Yolka
        (-28, 0, 18, -1.5, True),     # Facing Civic Stage
        (166, 0, 38, 0.2, False),     # Maidan Bus Station
        (22, 36, 294, math.pi, True), # Hotel Ukraine Esplanade
        (-86, 0, -28, 0.3, False),    # Main Post Office Portico
        (82, 0, -48, -0.5, True),     # Trade Unions Corner
        (36, 0, 38, -0.3, False),     # Warming Tents
        (-24, 0, -82, 0.1, True),     # North Plaza Fountains
        (4, 0, -196, 0.0, False),     # North Globus Dome
        (20, 0, 10, 0.5, True),       # Khreshchatyk Center
    ]
    hero_items: List[str] = []
    for idx, (hx, hy, hz, yaw, has_flag) in enumerate(hero_spots):
        rot = rot_xyz(0, yaw, 0)
        parts = [
            b.part("Legs", (hx, hy + 1.1, hz), (1.7, 2.2, 0.9), (32, 34, 40), "Fabric", rot=rot),
            b.part("Torso", (hx, hy + 3.3, hz), (2.1, 2.3, 1.1), rng.choice(coat_palette), "Fabric", rot=rot),
            b.part("Head", (hx, hy + 5.1, hz), (1.2, 1.2, 1.2), rng.choice(skin_tones), "SmoothPlastic", shape=SHAPE_BALL, can_collide=False),
            b.part("Beanie", (hx, hy + 5.38, hz), (1.24, 1.24, 1.24), rng.choice(hat_palette), "Fabric", shape=SHAPE_BALL, can_collide=False),
        ]
        if has_flag:
            parts.append(b.cyl_y("FlagPole", (hx + 1.2, hy + 6.5, hz), 0.08, 9.5, C_STAGE_TRUSS, "Metal", can_collide=False))
            parts.append(b.part("FlagTop", (hx + 3.0, hy + 10.2, hz), (3.6, 1.05, 0.09), C_UA_BLUE, "Fabric", rot=rot, can_collide=False))
            parts.append(b.part("FlagBottom", (hx + 3.0, hy + 9.15, hz), (3.6, 1.05, 0.09), C_UA_YELLOW, "Fabric", rot=rot, can_collide=False))
        hero_items.append(b.model(f"InteractiveCitizen_{idx + 1:02d}", parts))

    # Baked Dense Crowd Sea (~1,150 figures across South Plaza, Khreshchatyk & North Plaza!)
    sea_items: List[str] = []
    zones = [
        (520, -68, 72, 34, 198, 0.18),   # Dense South Star Plaza (around Spire & Yolka)
        (360, -145, 118, -32, 34, 0.18), # Crowd packing Khreshchatyk Boulevard!
        (240, -54, 52, -196, -34, 0.14), # North Plaza around fountains & dome
        (100, -230, -145, -24, 48, 0.12),# Crowd stretching SW down Khreshchatyk!
    ]
    for count, x0, x1, z0, z1, flag_prob in zones:
        for _ in range(count):
            x = rng.uniform(x0, x1)
            z = rng.uniform(z0, z1)
            if is_blocked(x, z):
                continue
            h = rng.uniform(4.6, 5.4)
            yaw = rng.uniform(0, math.pi * 2)
            rot = rot_xyz(0, yaw, 0)
            sea_items.append(b.part("CrowdBody", (x, h * 0.39, z), (2.0, h * 0.78, 1.2), rng.choice(coat_palette), "Fabric", rot=rot, can_collide=False, cast_shadow=False))
            sea_items.append(b.part("CrowdHead", (x, h * 0.88, z), (1.18, 1.18, 1.18), rng.choice(hat_palette), "SmoothPlastic", shape=SHAPE_BALL, can_collide=False, cast_shadow=False))
            if rng.random() < flag_prob:
                ph = rng.uniform(8.5, 13.5)
                sea_items.append(b.cyl_y("FlagPole", (x + 0.5, ph / 2.0 + 1.5, z), 0.07, ph, C_STAGE_TRUSS, "Metal", can_collide=False, cast_shadow=False))
                rf = rng.random()
                ty = ph + 0.8
                if rf < 0.65:
                    sea_items.append(b.part("FlagTop", (x + 2.2, ty, z), (3.6, 1.05, 0.09), C_UA_BLUE, "Fabric", rot=rot, can_collide=False, cast_shadow=False))
                    sea_items.append(b.part("FlagBottom", (x + 2.2, ty - 1.05, z), (3.6, 1.05, 0.09), C_UA_YELLOW, "Fabric", rot=rot, can_collide=False, cast_shadow=False))
                elif rf < 0.90:
                    sea_items.append(b.part("FlagTop", (x + 2.1, ty - 0.5, z), (3.4, 2.0, 0.09), C_EU_BLUE, "Fabric", rot=rot, can_collide=False, cast_shadow=False))
                else:
                    sea_items.append(b.part("FlagTop", (x + 2.0, ty - 0.5, z), (3.2, 1.9, 0.09), (222, 222, 226), "Fabric", rot=rot, can_collide=False, cast_shadow=False))

    return b.folder("HeroCrowd", hero_items) + b.folder("BakedCrowdSea", sea_items)


# ---------------------------------------------------------------------------
# Assemble Complete .rbxlx
# ---------------------------------------------------------------------------
def build_place_xml(root_dir: Path) -> Tuple[str, int, int]:
    b = RbxBuilder()
    rng = random.Random(20131208)

    server_src = (root_dir / "src/ServerScriptService/MaidanRuntime.server.lua").read_text(encoding="utf-8")
    v4_lua = root_dir / "modules/mod_runtime_v4.lua"
    if v4_lua.exists():
        server_src = server_src + "\n\n" + v4_lua.read_text(encoding="utf-8")
    client_src = (root_dir / "src/StarterPlayer/StarterPlayerScripts/MaidanHUD.client.lua").read_text(encoding="utf-8")

    # Import v4 parallel detail modules authored on erika:8100 (qwen3.6-35b-a3b-awq)
    from modules.mod_hotel_arch import build_architectural_details
    from modules.mod_buses_traffic import build_detailed_buses_and_traffic
    from modules.mod_underground import build_underground_metro_and_globus
    from modules.mod_streetscape import build_kyiv_streetscape
    from modules.mod_crowd_pickets import build_animated_picket_and_pitchfork_crowd

    # Startup Studio Camera: Trade Unions Balcony looking SW across Maidan (matches the protest photo!)
    cam_pos = (96.0, 82.0, -44.0)
    cam_target = (-42.0, 26.0, 152.0)
    cam_rot = look_at_rot(cam_pos, cam_target)
    cam_ref = b.next_ref()
    camera_item = (
        f'<Item class="Camera" referent="{cam_ref}"><Properties>'
        '<string name="Name">Camera</string>'
        f"{cframe_xml(*cam_pos, cam_rot)}"
        '<float name="FieldOfView">72</float>'
        "</Properties></Item>"
    )

    terrain_item = b.item(
        "Terrain",
        ['<string name="Name">Terrain</string>'],
        [
            b.item(
                "Clouds",
                [
                    '<string name="Name">KyivOvercastClouds</string>',
                    '<bool name="Enabled">true</bool>',
                    '<float name="Cover">0.90</float>',
                    '<float name="Density">0.82</float>',
                    color3_xml("Color", 194, 198, 204),
                ],
            )
        ],
    )

    spawn_loc = b.item(
        "SpawnLocation",
        [
            '<string name="Name">MaidanSpawn</string>',
            '<bool name="Anchored">true</bool>',
            '<bool name="CanCollide">true</bool>',
            '<bool name="Neutral">true</bool>',
            '<float name="Duration">0</float>',
            '<float name="Transparency">1</float>',
            cframe_xml(0.0, 0.6, 42.0),
            '<Vector3 name="size"><X>10</X><Y>1</Y><Z>10</Z></Vector3>',
        ],
    )

    workspace_children = [
        camera_item,
        terrain_item,
        spawn_loc,
        build_roads_and_plazas(b),
        build_independence_spire(b),
        build_south_globus_amphitheater(b),
        build_hotel_ukraine(b, rng),
        build_kyiv_conservatory(b),
        build_trade_unions(b, rng),
        build_post_office_and_west_khreshchatyk(b, rng),
        build_east_adjacent_and_bus_station(b, rng),
        build_gathering_props(b),
        build_baked_crowd(b, rng),
        build_architectural_details(b, rng),
        build_detailed_buses_and_traffic(b, rng),
        build_underground_metro_and_globus(b, rng),
        build_kyiv_streetscape(b, rng),
        build_animated_picket_and_pitchfork_crowd(b, rng),
    ]

    workspace_item = b.item(
        "Workspace",
        [
            '<string name="Name">Workspace</string>',
            f'<Ref name="CurrentCamera">{cam_ref}</Ref>',
            '<bool name="StreamingEnabled">false</bool>',
        ],
        workspace_children,
    )

    lighting_item = b.item(
        "Lighting",
        [
            '<string name="Name">Lighting</string>',
            '<token name="Technology">4</token>',
            '<float name="ClockTime">13.6</float>',
            '<float name="Brightness">1.85</float>',
            '<float name="GeographicLatitude">50.45</float>',
            '<bool name="GlobalShadows">true</bool>',
            '<float name="EnvironmentDiffuseScale">0.85</float>',
            '<float name="EnvironmentSpecularScale">0.65</float>',
            '<float name="ExposureCompensation">-0.05</float>',
            color3_xml("Ambient", 118, 122, 128),
            color3_xml("OutdoorAmbient", 142, 148, 156),
            color3_xml("ColorShift_Top", 198, 204, 212),
            color3_xml("ColorShift_Bottom", 110, 112, 116),
        ],
        [
            b.item(
                "Atmosphere",
                [
                    '<string name="Name">KyivOvercastAtmosphere</string>',
                    '<float name="Density">0.32</float>',
                    '<float name="Offset">0.25</float>',
                    '<float name="Glare">0.0</float>',
                    '<float name="Haze">2.2</float>',
                    color3_xml("Color", 186, 190, 196),
                    color3_xml("Decay", 132, 138, 146),
                ],
            ),
            b.item(
                "BloomEffect",
                [
                    '<string name="Name">SubtleBloom</string>',
                    '<bool name="Enabled">true</bool>',
                    '<float name="Intensity">0.12</float>',
                    '<float name="Size">24</float>',
                    '<float name="Threshold">1.9</float>',
                ],
            ),
            b.item(
                "ColorCorrectionEffect",
                [
                    '<string name="Name">PhotorealWinterGrade</string>',
                    '<bool name="Enabled">true</bool>',
                    '<float name="Brightness">0.0</float>',
                    '<float name="Contrast">0.10</float>',
                    '<float name="Saturation">-0.14</float>',
                    color3_xml("TintColor", 248, 250, 255),
                ],
            ),
        ],
    )

    replicated_storage = b.item("ReplicatedStorage", ['<string name="Name">ReplicatedStorage</string>'], [b.folder("MaidanRemotes", [])])
    server_script_service = b.item("ServerScriptService", ['<string name="Name">ServerScriptService</string>'], [b.script("Script", "MaidanRuntime", server_src)])
    starter_player = b.item(
        "StarterPlayer",
        ['<string name="Name">StarterPlayer</string>'],
        [
            b.item("StarterPlayerScripts", ['<string name="Name">StarterPlayerScripts</string>'], [b.script("LocalScript", "MaidanHUD", client_src)]),
            b.item("StarterCharacterScripts", ['<string name="Name">StarterCharacterScripts</string>'], []),
        ],
    )
    starter_gui = b.item("StarterGui", ['<string name="Name">StarterGui</string>'], [])

    xml_doc = (
        '<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">'
        "<External>null</External><External>nil</External>"
        f"{workspace_item}{lighting_item}{replicated_storage}{server_script_service}{starter_player}{starter_gui}"
        "</roblox>\n"
    )
    return xml_doc, b.part_count, b.light_count


def main() -> None:
    root_dir = Path(__file__).resolve().parent
    out_path = root_dir / "maidan-kyiv.rbxlx"
    xml_doc, part_count, light_count = build_place_xml(root_dir)
    out_path.write_text(xml_doc, encoding="utf-8")
    print(f"Generated {out_path} ({out_path.stat().st_size / 1024.0:.1f} KiB) | Parts={part_count} | Lights={light_count}")


if __name__ == "__main__":
    main()
