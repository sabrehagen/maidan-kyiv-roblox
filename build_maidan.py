#!/usr/bin/env python3
"""
build_maidan.py (v2 — Photo-Accurate Overcast Kyiv Edition)
Generates maidan-kyiv.rbxlx matching the real-world architectural composition,
muted weathered stone palette, overcast winter sky, and dense crowd scale of
Maidan Nezalezhnosti (Independence Square), Kyiv, Ukraine (Winter 2013-2014).

Coordinate system aligned directly to the iconic Trade Unions Overlook photo:
  Camera: (X=+10, Y=86, Z=+178) looking toward (X=-22, Y=28, Z=-75)
  - Top-Left:     Hotel Ukraine (Готель «Україна») on Instytutska Hill
  - Left-Mid:     Massive Sloped Glass Roof & Dome of Globus Mall
  - Left-Center:  Independence Monument / Spire (Монумент Незалежності)
  - Center-Left:  Kyiv Conservatory (white arches + Corinthian colonnade + hipped roof)
  - Dead Center:  Iconic Conical Christmas Tree Frame ("Yolka" / «Йолка»)
  - Center-Right: Khreshchatyk Boulevard + Stalinist Corner Spire Building + Kyiv Skyline
  - Right Edge:   Grand Curved Stalinist Arcade & Main Post Office (Головпоштамт)
  - Bottom-Right: Industrial Black-Truss Civic Stage + Support Truck + Small Glass Dome
  - Bottom-Left:  Kyivpastrans Bus Station, Metro "M" Entrance, Kyiv City Bus + Tent Clusters
  - Square Floor: Baked crowd of ~650 figures + ~1,400 runtime crowd sea (~2,000 total!) + 300+ flags
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import List, Optional, Tuple
from xml.sax.saxutils import escape

# ---------------------------------------------------------------------------
# Verified Roblox Enum.Material Integer Tokens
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

# Verified against Roblox Enum.PartType: Ball=0, Block=1, Cylinder=2
SHAPE_BALL = 0
SHAPE_BLOCK = 1
SHAPE_CYLINDER = 2


def pack_color3uint8(r: int, g: int, b: int) -> int:
    r = max(0, min(255, int(r)))
    g = max(0, min(255, int(g)))
    b = max(0, min(255, int(b)))
    return (0xFF << 24) | (r << 16) | (g << 8) | b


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
    return (
        f'<Color3 name="{prop_name}">'
        f"<R>{r / 255.0:.5f}</R><G>{g / 255.0:.5f}</G><B>{b / 255.0:.5f}</B>"
        f"</Color3>"
    )


def transform_local(
    origin: Tuple[float, float, float], yaw: float, lx: float, ly: float, lz: float
) -> Tuple[float, float, float]:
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
        ref = self.next_ref()
        return f'<Item class="{cls}" referent="{ref}"><Properties>{"".join(props)}</Properties>{"".join(children or [])}</Item>'

    def folder(self, name: str, children: List[str]) -> str:
        return self.item("Folder", [f'<string name="Name">{escape(name)}</string>'], children)

    def model(self, name: str, children: List[str]) -> str:
        return self.item("Model", [f'<string name="Name">{escape(name)}</string>'], children)

    def point_light(self, color: Tuple[int, int, int], brightness: float = 1.6, light_range: float = 42.0, enabled: bool = False) -> str:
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

    def spot_light(self, color: Tuple[int, int, int], brightness: float = 3.0, light_range: float = 90.0, angle: float = 60.0, face: int = 1, enabled: bool = False) -> str:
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
        transparency: float = 0.0,
        reflectance: float = 0.0,
        can_collide: bool = True,
    ) -> str:
        return self.part(
            name=name, pos=pos, size=size, color=color, material=material,
            rot=rot, transparency=transparency, reflectance=reflectance,
            can_collide=can_collide, cls="WedgePart",
        )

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
            name=name, pos=pos, size=(height, d, d), color=color, material=material,
            rot=rot_xyz(0.0, 0.0, math.pi / 2.0), shape=SHAPE_CYLINDER,
            transparency=transparency, reflectance=reflectance,
            can_collide=can_collide, cast_shadow=cast_shadow,
        )

    def cyl_x(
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
            name=name, pos=pos, size=(length, d, d), color=color, material=material,
            shape=SHAPE_CYLINDER,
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
# Realistic Overcast Kyiv Architectural Palette (matched to photo + erika specs)
# ---------------------------------------------------------------------------
C_PAVING_DARK = (72, 74, 78)
C_PAVING_MID = (92, 95, 100)
C_ASPHALT = (56, 58, 64)
C_SNOW_DAMP = (208, 212, 218)

# Hotel Ukraine (warm weathered taupe-tan Stalinist stone from photo)
C_HOTEL_STONE = (156, 146, 134)
C_HOTEL_PIER = (176, 166, 152)
C_HOTEL_DARK = (112, 104, 96)
C_HOTEL_CORNICE = (194, 186, 174)

# Globus Glass Wall (cool silver-white frosted/reflective glass & aluminum ribs)
C_GLOBUS_GLASS = (188, 198, 204)
C_GLOBUS_RIB = (118, 126, 134)

# Independence Monument (bright weathered white marble, dark arched recesses, dark bronze + gold Berehynia)
C_MARBLE = (224, 224, 220)
C_MARBLE_SHADE = (192, 192, 188)
C_MONUMENT_DOME = (128, 130, 136)
C_ARCH_RECESS = (44, 48, 54)
C_BRONZE = (54, 48, 38)
C_GOLD = (212, 174, 62)

# Kyiv Conservatory (crisp bright ivory-white neoclassical)
C_CONS_WHITE = (228, 226, 220)
C_CONS_TRIM = (206, 204, 198)
C_CONS_ROOF = (200, 202, 206)

# Curved Main Post Office & Khreshchatyk Stalinist Facade (warm weathered gray-taupe stone)
C_POST_STONE = (148, 140, 130)
C_POST_TRIM = (174, 166, 156)
C_POST_DARK = (106, 100, 92)
C_SLATE_ROOF = (86, 92, 98)

# Background Khreshchatyk & Spire Building
C_KYIV_OCHRE = (176, 162, 140)
C_KYIV_CREAM = (196, 190, 178)
C_KYIV_MIST = (164, 170, 178)
C_WINDOW_DAY = (46, 52, 60)

# Tents (from erika:8100 palette!)
C_TENT_OLIVE = (88, 96, 66)
C_TENT_KHAKI = (178, 166, 136)
C_TENT_WHITE = (224, 220, 212)
C_TENT_GREEN = (54, 68, 46)

# Stage & Transit
C_STAGE_BLACK = (34, 36, 40)
C_STAGE_TRUSS = (146, 150, 156)
C_UA_BLUE = (12, 84, 174)
C_UA_YELLOW = (238, 204, 28)
C_EU_BLUE = (14, 48, 138)
C_BUS_YELLOW = (226, 182, 34)
C_BUS_BLUE = (24, 72, 142)


# ---------------------------------------------------------------------------
# 1. Ground, Plaza, Hillside & Khreshchatyk Avenue
# ---------------------------------------------------------------------------
def build_ground_and_hill(b: RbxBuilder) -> str:
    items: List[str] = []

    # Vast overcast Kyiv ground base
    items.append(b.part("KyivBaseGround", (0, -3.0, -40), (1400, 4, 1400), C_PAVING_DARK, "Concrete"))

    # Maidan Nezalezhnosti wet winter granite/cobblestone plaza
    items.append(b.part("MaidanPlaza", (-12, -0.5, 22), (260, 1, 260), C_PAVING_MID, "Cobblestone"))
    # Khreshchatyk Boulevard sweeping from foreground (+Z) straight into background (-Z)
    items.append(b.part("KhreshchatykBoulevard", (28, -0.45, -90), (88, 1, 460), C_ASPHALT, "Asphalt"))
    # Sidewalk aprons along Conservatory & Post Office
    items.append(b.part("SidewalkRight", (96, -0.35, -10), (46, 1, 320), C_PAVING_MID, "Pavement"))
    items.append(b.part("SidewalkLeft", (-112, -0.35, 35), (56, 1, 240), C_PAVING_MID, "Pavement"))

    # Light winter snow patches on rooftops/terraces/margins (matches overcast wet Kyiv ground)
    for sx, sz, sw, sd in [(-125, -45, 44, 52), (-148, 20, 34, 38), (112, -95, 26, 45)]:
        items.append(b.part("SnowMargin", (sx, 0.1, sz), (sw, 0.25, sd), C_SNOW_DAMP, "Snow", can_collide=False))

    # Instytutska Hillside rising on the LEFT-REAR behind Globus up to Hotel Ukraine (Y = 0 .. 28)
    hill_origin = (-196.0, 0.0, -82.0)
    hill_yaw = 0.24
    hill_rot = rot_xyz(0.0, hill_yaw, 0.0)
    items.append(b.part("InstytutskaHillPlateau", transform_local(hill_origin, hill_yaw, 0, 14.0, -24), (210, 28, 110), (92, 90, 86), "Concrete", rot=hill_rot))
    items.append(b.part("HillRetainingWall", transform_local(hill_origin, hill_yaw, 0, 14.0, 30.0), (208, 28, 3.0), C_HOTEL_DARK, "Granite", rot=hill_rot))
    items.append(b.part("HillTerraceCap", transform_local(hill_origin, hill_yaw, 0, 28.4, 30.0), (210, 1.0, 4.0), C_PAVING_MID, "Granite", rot=hill_rot))
    # Left-side European Square / October Palace hill slope sealing the left horizon!
    items.append(b.part("LeftParkHill", (-195, 11.0, 38), (110, 22, 130), (88, 86, 82), "Concrete"))
    items.append(b.part("OctoberPalaceBg", (-205, 38.0, 36), (62, 34, 78), C_KYIV_CREAM, "Limestone"))
    items.append(b.part("OctoberPalaceRoof", (-205, 56.5, 36), (65, 3.5, 81), C_SLATE_ROOF, "Slate"))
    items.append(b.part("LeftFlankBldg", (-188, 24.0, 118), (64, 48, 66), C_POST_STONE, "Sandstone"))
    items.append(b.part("LeftFlankRoof", (-188, 49.5, 118), (67, 3.2, 69), C_SLATE_ROOF, "Slate"))
    # Climbable hillside staircase leading up to Hotel Ukraine terrace
    for st in range(28):
        p = transform_local((-152.0, 0.0, -40.0), hill_yaw, 0, (st + 1) * 0.5, 28.0 - st * 1.15)
        items.append(b.part(f"HotelStair_{st}", p, (12.0, st + 1.0, 1.4), C_PAVING_MID, "Granite", rot=hill_rot))

    # Bare winter trees along the hillside & Khreshchatyk edge (matching dark winter tree crowns in photo)
    for ti, (tx, ty, tz, rad) in enumerate([
        (-136, 20, -68, 9.0), (-120, 16, -78, 8.0), (-154, 28, -42, 8.0),
        (-152, 22, 18, 9.5), (-148, 22, 46, 9.0),
        (-28, 0, -96, 6.0), (14, 0, -108, 6.5), (56, 0, -118, 6.0),
    ]):
        items.append(b.cyl_y(f"WinterTreeTrunk_{ti}", (tx, ty + 4.5, tz), 0.7, 9.0, (58, 52, 46), "Wood"))
        items.append(b.part(f"WinterTreeCrown_{ti}", (tx, ty + 11.5, tz), (rad * 1.8, rad * 1.8, rad * 1.8), (68, 64, 58), "Slate", shape=SHAPE_BALL, transparency=0.12))

    return b.folder("GroundAndHillside", items)


# ---------------------------------------------------------------------------
# 2. Hotel Ukraine (Готель «Україна») — Top-Left Monumental Stalinist Landmark
# ---------------------------------------------------------------------------
def build_hotel_ukraine(b: RbxBuilder, rng: random.Random) -> str:
    items: List[str] = []
    # Positioned slightly further left so the Independence Spire rises cleanly against the gray sky to its right!
    origin = (-212.0, 28.0, -92.0)
    yaw = 0.24  # Angled naturally facing Maidan square just like the photo
    rot = rot_xyz(0.0, yaw, 0.0)

    def loc(lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
        return transform_local(origin, yaw, lx, ly, lz)

    # Heavy granite base podium (Y = 0..16 local)
    items.append(b.part("HotelPodium", loc(0, 8.0, 0), (146, 16, 40), C_HOTEL_DARK, "Granite", rot=rot))
    # Main broad 13-story Central Slab (Y = 16..116 local -> total top Y=144)
    items.append(b.part("HotelCenterSlab", loc(0, 66.0, 0), (84, 100, 36), C_HOTEL_STONE, "Limestone", rot=rot))
    # Flanking symmetrical 10-story Wings stepping forward slightly
    for side, wx in (("Left", -57.0), ("Right", 57.0)):
        items.append(b.part(f"HotelWing{side}", loc(wx, 53.0, 4.0), (32, 76, 34), C_HOTEL_STONE, "Limestone", rot=rot))
        # Wing cornice & dark mansard trim
        items.append(b.part(f"WingCornice{side}", loc(wx, 92.0, 4.0), (34.5, 2.4, 36.5), C_HOTEL_CORNICE, "Concrete", rot=rot))
        items.append(b.part(f"WingParapet{side}", loc(wx, 95.0, 4.0), (33.0, 3.6, 35.0), C_HOTEL_DARK, "Slate", rot=rot))
        # Vertical piers & 4 columns of recessed dark windows per wing
        for bi in range(5):
            px = wx - 12.0 + bi * 6.0
            items.append(b.part("WingPier", loc(px, 53.0, 21.6), (1.4, 76, 1.4), C_HOTEL_PIER, "Limestone", rot=rot))
        for fl in range(9):
            wy = 21.5 + fl * 7.6
            for col in range(4):
                wx_win = wx - 9.0 + col * 6.0
                wname = "LitCapableWindow" if rng.random() < 0.42 else "HotelWindow"
                items.append(b.part(wname, loc(wx_win, wy, 21.35), (3.5, 4.7, 0.6), C_WINDOW_DAY, "Glass", rot=rot, reflectance=0.22, can_collide=False))

    # Central Slab Continuous Vertical Piers (classic Hotel Ukraine vertical ribbing!)
    for bi in range(11):
        px = -35.0 + bi * 7.0
        items.append(b.part("HotelVertPier", loc(px, 66.0, 18.8), (1.7, 100, 1.8), C_HOTEL_PIER, "Limestone", rot=rot))

    # Horizontal cornice ledges across central facade
    for cy in (16.5, 48.0, 98.0, 116.5):
        items.append(b.part("HotelBeltCornice", loc(0, cy, 0.8), (88, 2.5, 39.5), C_HOTEL_CORNICE, "Concrete", rot=rot))

    # 12 stories × 10 bays of crisp dark overcast windows on the central slab
    for fl in range(12):
        wy = 21.5 + fl * 7.6
        for col in range(10):
            wx_win = -31.5 + col * 7.0
            wname = "LitCapableWindow" if rng.random() < 0.45 else "HotelWindow"
            items.append(b.part(wname, loc(wx_win, wy, 18.4), (4.2, 4.9, 0.6), C_WINDOW_DAY, "Glass", rot=rot, reflectance=0.22, can_collide=False))

    # Iconic Overhanging Roof Crown & Rooftop Signage ("УКРАЇНА" center, "ГОТЕЛЬ" / "HOTEL" on wings)
    items.append(b.part("HotelRoofCrown", loc(0, 120.5, 0), (80, 6.2, 32), C_HOTEL_DARK, "Slate", rot=rot))
    items.append(b.part("HotelUkraineSignCenter", loc(0, 119.5, 19.6), (50, 6.4, 0.9), (52, 62, 74), "Metal", rot=rot))
    items.append(b.part("HotelUkraineSignLeft", loc(-57, 95.2, 22.0), (22, 3.8, 0.8), (52, 62, 74), "Metal", rot=rot))
    items.append(b.part("HotelUkraineSignRight", loc(57, 95.2, 22.0), (22, 3.8, 0.8), (52, 62, 74), "Metal", rot=rot))

    return b.model("HotelUkraine", items)


# ---------------------------------------------------------------------------
# 3. Massive Sloped Glass Wall & Dome of Globus Mall (Right behind the Spire!)
# ---------------------------------------------------------------------------
def build_globus_glass_wall(b: RbxBuilder) -> str:
    items: List[str] = []
    origin = (-132.0, 0.0, -34.0)
    yaw = 0.24

    # Sweeping sloped glazed glass roof rising cleanly from the plaza floor (Y=0) up to the hillside (Y=27)!
    # Positive +rx pitches the -Z back edge UP and the +Z front edge DOWN toward the plaza!
    slope_rot = rot_xyz(+0.54, yaw, 0.0)
    # Main continuous silver-white frosted/reflective glass curtain
    items.append(
        b.part(
            "GlobusSlopedGlass",
            transform_local(origin, yaw, 0, 14.0, 4.0),
            (126, 1.2, 52),
            C_GLOBUS_GLASS,
            "Glass",
            rot=slope_rot,
            transparency=0.14,
            reflectance=0.35,
        )
    )
    # Solid silver-gray backing directly beneath glass so it catches bright overcast sky cleanly
    items.append(
        b.part(
            "GlobusBacking",
            transform_local(origin, yaw, 0, 12.6, 3.2),
            (124, 1.2, 50),
            (152, 160, 166),
            "Concrete",
            rot=slope_rot,
        )
    )
    # Side masonry cheek wall closing the front edge of the Globus pavilion
    items.append(b.part("GlobusBaseWall", transform_local(origin, yaw, 0, 4.5, 25.0), (126, 9.0, 3.0), C_HOTEL_DARK, "Granite", rot=rot_xyz(0, yaw, 0)))
    # Aluminum structural glazing mullions (vertical & horizontal ribs matching the photo!)
    for rx in range(-58, 62, 8):
        items.append(b.part("GlobusVertRib", transform_local(origin, yaw, rx, 14.5, 4.3), (0.55, 0.9, 52.2), C_GLOBUS_RIB, "Metal", rot=slope_rot))
    for rz_off in (-18, -9, 0, 9, 18):
        items.append(b.part("GlobusHorizRib", transform_local(origin, yaw, 0, 14.5 - rz_off * 0.51, 4.3 + rz_off * 0.85), (126.2, 0.7, 0.5), C_GLOBUS_RIB, "Metal", rot=slope_rot))

    # Upper Globus glass dome peeking above the sloped roof (stepped faceted glazed dome)
    dome_pos = transform_local(origin, yaw, -24.0, 29.0, -14.0)
    items.append(b.cyl_y("GlobusUpperDomeBase", dome_pos, 18.0, 3.0, C_GLOBUS_RIB, "Metal"))
    for ri, (rr, ry, rh) in enumerate([(17.0, 2.5, 3.0), (13.8, 5.2, 2.8), (9.2, 7.6, 2.2)]):
        items.append(b.cyl_y(f"GlobusUpperDome_{ri}", (dome_pos[0], dome_pos[1] + ry, dome_pos[2]), rr, rh, C_GLOBUS_GLASS, "Glass", transparency=0.2, reflectance=0.4))
        items.append(b.cyl_y(f"GlobusUpperRib_{ri}", (dome_pos[0], dome_pos[1] + ry + rh / 2.0, dome_pos[2]), rr + 0.2, 0.35, C_GLOBUS_RIB, "Metal"))

    # Small foreground-right Globus glass dome (visible in bottom-right corner of photo!)
    sd_x, sd_z = 84.0, 118.0
    items.append(b.cyl_y("GlobusSmallRim", (sd_x, 1.2, sd_z), 12.5, 2.4, C_PAVING_DARK, "Granite"))
    for ri, (rr, ry, rh) in enumerate([(11.2, 3.4, 2.4), (8.8, 5.6, 2.2), (5.5, 7.5, 1.8)]):
        items.append(b.cyl_y(f"GlobusSmallDome_{ri}", (sd_x, ry, sd_z), rr, rh, C_GLOBUS_GLASS, "Glass", transparency=0.22, reflectance=0.4))
        items.append(b.cyl_y(f"GlobusSmallRib_{ri}", (sd_x, ry + rh / 2.0, sd_z), rr + 0.18, 0.3, C_GLOBUS_RIB, "Metal"))

    return b.model("GlobusGlassComplex", items)


# ---------------------------------------------------------------------------
# 4. Independence Monument / Spire (Монумент Незалежності)
# ---------------------------------------------------------------------------
def build_independence_spire(b: RbxBuilder) -> str:
    items: List[str] = []
    cx, cz = -92.0, -8.0

    # Stepped granite circular/octagonal base
    items.append(b.cyl_y("SpireStep1", (cx, 0.9, cz), 15.5, 1.8, C_PAVING_DARK, "Granite"))
    items.append(b.cyl_y("SpireStep2", (cx, 2.2, cz), 13.2, 1.2, C_MARBLE_SHADE, "Marble"))

    # Baroque-classical white marble temple pavilion base (Y = 2.8 .. 20.5)
    items.append(b.part("SpirePavilionCore", (cx, 11.5, cz), (14.5, 17.5, 14.5), C_MARBLE, "Marble"))
    # Dark recessed portal arches on all 4 faces
    for dx, dz, sx, sz in [(0, 7.35, 6.2, 0.6), (0, -7.35, 6.2, 0.6), (7.35, 0, 0.6, 6.2), (-7.35, 0, 0.6, 6.2)]:
        items.append(b.part("PavilionArchRecess", (cx + dx, 10.5, cz + dz), (sx, 11.5, sz), C_ARCH_RECESS, "Slate"))
    # Paired white corner columns around the pavilion (authentic baroque detail!)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for ox, oz in ((7.6, 5.2), (5.2, 7.6)):
                items.append(b.cyl_y("PavilionCol", (cx + sx * ox, 11.2, cz + sz * oz), 0.72, 16.5, C_MARBLE, "Marble"))
    # Ornate cornice & baroque slate/white curved pedestal cap (Y = 20.5 .. 27.5)
    items.append(b.part("PavilionCornice", (cx, 20.8, cz), (18.2, 2.0, 18.2), C_MARBLE, "Marble"))
    items.append(b.part("PavilionGoldBand", (cx, 22.1, cz), (16.5, 0.8, 16.5), C_GOLD, "Metal", reflectance=0.35))
    items.append(b.part("PavilionBaroqueDome", (cx, 23.0, cz), (13.0, 13.0, 13.0), C_MONUMENT_DOME, "Slate", shape=SHAPE_BALL))
    items.append(b.cyl_y("ColumnBaseDrum", (cx, 28.5, cz), 4.4, 3.2, C_MARBLE_SHADE, "Marble"))

    # Slender, soaring white fluted triumphal column (Y = 30 .. 104, exact slender ratio from photo!)
    for y0, y1, rad in [(30.0, 56.0, 3.15), (56.0, 82.0, 2.85), (82.0, 104.0, 2.60)]:
        h = y1 - y0
        ym = (y0 + y1) / 2.0
        items.append(b.cyl_y("SpireShaft", (cx, ym, cz), rad, h, C_MARBLE, "Marble"))
        # Subtle flutes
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

    # Flared ornate Gilded Corinthian Capital (unmistakable bright gold collar in photo!)
    items.append(b.cyl_y("CapitalLowerGold", (cx, 105.0, cz), 3.3, 2.6, C_GOLD, "Metal", reflectance=0.4))
    items.append(b.part("CapitalFlaredGold", (cx, 107.6, cz), (8.2, 2.8, 8.2), C_GOLD, "Metal", reflectance=0.45))
    items.append(b.cyl_y("CapitalTopPedestal", (cx, 110.2, cz), 2.8, 2.4, C_GOLD, "Metal", reflectance=0.45))

    # Dark Bronze Berehynia Statue with outstretched arms & gilded viburnum wreath (iconic silhouette!)
    items.append(b.cyl_y("BerehyniaRobe", (cx, 115.5, cz), 1.6, 8.2, C_BRONZE, "Metal", reflectance=0.25))
    items.append(b.part("BerehyniaTorso", (cx, 120.2, cz), (2.4, 3.4, 1.8), C_BRONZE, "Metal"))
    items.append(b.part("BerehyniaHead", (cx, 123.0, cz), (1.7, 1.7, 1.7), C_BRONZE, "Metal", shape=SHAPE_BALL))
    # Dramatic V-shaped raised arms & flowing drapery visible against the overcast sky
    items.append(b.part("BerehyniaArmL", (cx - 3.2, 123.5, cz), (1.1, 6.2, 1.0), C_BRONZE, "Metal", rot=rot_xyz(0, 0, 0.58)))
    items.append(b.part("BerehyniaArmR", (cx + 3.2, 123.5, cz), (1.1, 6.2, 1.0), C_BRONZE, "Metal", rot=rot_xyz(0, 0, -0.58)))
    # Gilded viburnum wreath held overhead
    items.append(b.part("BerehyniaWreath", (cx, 126.8, cz), (8.6, 1.2, 1.0), C_GOLD, "Metal", reflectance=0.5))

    # Evening uplights (off in overcast daylight, automatically turn on for BlueHour/Night!)
    for ux, uz in [(cx - 6, cz + 8), (cx + 6, cz + 8)]:
        items.append(
            b.part(
                "SpireUplight",
                (ux, 22.0, uz),
                (1.0, 0.4, 1.0),
                C_GOLD,
                "Metal",
                can_collide=False,
                children=[b.spot_light((255, 224, 162), brightness=4.0, light_range=110.0, angle=58.0, face=1, enabled=False)],
            )
        )

    return b.model("IndependenceSpire", items)


# ---------------------------------------------------------------------------
# 5. Kyiv Conservatory (National Music Academy) — Bright White Neoclassical Palace
# ---------------------------------------------------------------------------
def build_kyiv_conservatory(b: RbxBuilder) -> str:
    items: List[str] = []
    cx, cz = -46.0, -76.0
    width, depth = 74.0, 38.0

    # Ground floor dark recessed arched arcade (7 tall arches!)
    items.append(b.part("ConsGroundCore", (cx, 8.0, cz - 2.0), (width - 2, 16.0, depth - 4), C_ARCH_RECESS, "Slate"))
    for pi in range(8):
        px = cx - width / 2.0 + 2.5 + pi * ((width - 5.0) / 7.0)
        items.append(b.part("ConsArchPier", (px, 8.0, cz + depth / 2.0 - 1.5), (3.4, 16.0, 4.2), C_CONS_WHITE, "Limestone"))
    items.append(b.part("ConsFirstFloorBelt", (cx, 16.8, cz), (width + 1.5, 2.2, depth + 1.5), C_CONS_WHITE, "Limestone"))

    # Upper 2-story recessed wall behind the grand Corinthian colonnade
    items.append(b.part("ConsUpperCore", (cx, 29.0, cz - 2.2), (width - 4, 23.0, depth - 5), C_CONS_TRIM, "Limestone"))
    for wi in range(11):
        wx = cx - 30.0 + wi * 6.0
        for wy in (23.5, 33.5):
            items.append(b.part("LitCapableWindow", (wx, wy, cz + depth / 2.0 - 4.4), (3.0, 5.2, 0.4), C_WINDOW_DAY, "Glass"))

    # Iconic dense row of 14 tall white Corinthian columns across the Conservatory facade!
    for ci in range(14):
        col_x = cx - 32.5 + ci * 5.0
        items.append(b.cyl_y("ConsColumn", (col_x, 28.5, cz + depth / 2.0 - 0.5), 0.78, 22.0, C_CONS_WHITE, "Marble"))
        items.append(b.part("ConsColCap", (col_x, 39.8, cz + depth / 2.0 - 0.5), (2.0, 0.9, 2.0), C_CONS_WHITE, "Marble"))

    # Classical entablature & crisp white-gray hipped sloped roof (matching photo!)
    items.append(b.part("ConsEntablature", (cx, 42.2, cz), (width + 2.5, 3.8, depth + 2.5), C_CONS_WHITE, "Limestone"))
    # Hipped roof using opposing WedgeParts + central crown
    items.append(b.wedge("ConsRoofFront", (cx, 48.5, cz + 10.0), (width + 2.0, 9.0, 20.0), C_CONS_ROOF, "Slate", rot=rot_xyz(0, math.pi, 0)))
    items.append(b.wedge("ConsRoofBack", (cx, 48.5, cz - 10.0), (width + 2.0, 9.0, 20.0), C_CONS_ROOF, "Slate"))
    items.append(b.part("ConsRoofRidge", (cx, 53.1, cz), (width - 8.0, 0.8, 3.0), C_CONS_TRIM, "Metal"))

    # Flanking lower white annex wing extending left behind the Spire (visible in photo!)
    items.append(b.part("ConsLeftWing", (cx - 52.0, 17.0, cz - 4.0), (34, 34, 30), C_CONS_WHITE, "Limestone"))
    items.append(b.part("ConsLeftRoof", (cx - 52.0, 36.5, cz - 4.0), (36, 5.0, 32), C_CONS_ROOF, "Slate"))

    # Classical signage strip on frieze
    items.append(b.part("ConservatorySign", (cx, 16.8, cz + depth / 2.0 + 1.0), (46, 2.2, 0.4), (48, 52, 58), "Metal"))

    return b.model("KyivConservatory", items)


# ---------------------------------------------------------------------------
# 6. Grand Curved Stalinist Arcade & Main Post Office (Right side of photo!)
# ---------------------------------------------------------------------------
def build_curved_post_office_arcade(b: RbxBuilder, rng: random.Random) -> str:
    items: List[str] = []

    # 8 smoothly curving Stalinist-baroque architectural bays sweeping down the right side of Maidan
    # Foreground bay (Z=+105) is the monumental Main Post Office portico with giant 2-story dark arches!
    num_bays = 8
    for bi in range(num_bays):
        t = bi / (num_bays - 1)  # 0 = foreground right, 1 = curving into Khreshchatyk background
        bz = 112.0 - t * 238.0
        # Gentle concave sweep curving inward as it goes down Khreshchatyk (just like the real photo!)
        bx = 128.0 - 24.0 * math.sin(t * math.pi * 0.72)
        # Tangent angle along the curve so facade faces inward toward the square (-X)
        yaw = -0.18 * math.cos(t * math.pi * 0.72)
        rot = rot_xyz(0.0, yaw, 0.0)

        bay_len = 38.5
        bay_depth = 38.0
        is_post_office = (bi <= 1)
        bay_h = 68.0 if is_post_office else 58.0

        def loc(lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
            return transform_local((bx, 0.0, bz), yaw, lx, ly, lz)

        # Monumental 2-story recessed dark arched colonnade at street level
        items.append(b.part(f"ArcadeGroundBack_{bi}", loc(3.0, 12.0, 0), (bay_depth - 6, 24.0, bay_len - 1), C_ARCH_RECESS, "Slate", rot=rot))
        for p_off in (-12.5, -4.2, 4.2, 12.5):
            items.append(b.part("ArcadePier", loc(-bay_depth / 2.0 + 2.0, 12.0, p_off), (4.4, 24.0, 3.6), C_POST_STONE, "Granite", rot=rot))
        items.append(b.part("ArcadeArchLintels", loc(-bay_depth / 2.0 + 2.0, 23.2, 0), (4.8, 3.4, bay_len + 1.0), C_POST_TRIM, "Limestone", rot=rot))

        # Upper Stalinist sandstone stories (Y = 24 .. bay_h)
        upper_h = bay_h - 24.0
        items.append(b.part(f"ArcadeUpper_{bi}", loc(0.0, 24.0 + upper_h / 2.0, 0), (bay_depth, upper_h, bay_len + 0.8), C_POST_STONE, "Sandstone", rot=rot))

        # Rhythmic vertical pilasters & recessed dark overcast windows facing Maidan (-X)
        for p_off in (-13.0, -6.5, 0.0, 6.5, 13.0):
            items.append(b.part("ArcadePilaster", loc(-bay_depth / 2.0 - 0.5, 24.0 + upper_h / 2.0, p_off), (1.3, upper_h, 1.3), C_POST_TRIM, "Limestone", rot=rot))
        num_floors = 4 if is_post_office else 3
        for fl in range(num_floors):
            wy = 30.0 + fl * 9.0
            for wz in (-9.75, -3.25, 3.25, 9.75):
                wname = "LitCapableWindow" if rng.random() < 0.35 else "ArcadeWin"
                items.append(b.part(wname, loc(-bay_depth / 2.0 - 0.15, wy, wz), (0.4, 5.2, 3.6), C_WINDOW_DAY, "Glass", rot=rot, reflectance=0.2, can_collide=False))

        # Heavy projecting cornice + rooftop balustrade + slate roof
        items.append(b.part("ArcadeCornice", loc(-0.8, bay_h + 1.2, 0), (bay_depth + 3.2, 2.6, bay_len + 1.2), C_POST_TRIM, "Limestone", rot=rot))
        items.append(b.part("ArcadeParapet", loc(-bay_depth / 2.0 + 0.5, bay_h + 4.0, 0), (1.2, 3.2, bay_len + 0.8), C_POST_DARK, "Concrete", rot=rot))
        items.append(b.part("ArcadeRoof", loc(2.0, bay_h + 3.5, 0), (bay_depth - 4.0, 3.0, bay_len), C_SLATE_ROOF, "Slate", rot=rot))

        if bi == 0:
            items.append(b.part("PostOfficeSign", loc(-bay_depth / 2.0 - 1.2, 24.0, 0), (0.6, 2.8, 22.0), (42, 46, 54), "Metal", rot=rot))

    return b.model("CurvedPostOfficeArcade", items)


# ---------------------------------------------------------------------------
# 7. Background Khreshchatyk Spire Building & Distant Kyiv Winter Skyline
# ---------------------------------------------------------------------------
def build_kyiv_skyline(b: RbxBuilder, rng: random.Random) -> str:
    items: List[str] = []

    # Iconic Stalinist Corner Building with Tall Stepped Turret & Spire (center-right background in photo!)
    sx, sz = 36.0, -162.0
    items.append(b.part("SpireBldgBase", (sx, 26.0, sz), (46, 52, 42), C_KYIV_OCHRE, "Sandstone"))
    items.append(b.part("SpireBldgCornice", (sx, 53.0, sz), (49, 2.4, 45), C_POST_TRIM, "Limestone"))
    items.append(b.part("SpireBldgTurret1", (sx + 2.0, 65.0, sz + 4.0), (20, 22, 20), C_KYIV_OCHRE, "Limestone"))
    items.append(b.part("SpireBldgTurret2", (sx + 2.0, 82.0, sz + 4.0), (12, 14, 12), C_POST_TRIM, "Limestone"))
    items.append(b.cyl_y("SpireBldgNeedle", (sx + 2.0, 99.0, sz + 4.0), 0.75, 22.0, C_SLATE_ROOF, "Metal"))
    for fy in (12, 24, 36, 46):
        for wx in range(-16, 18, 8):
            items.append(b.part("BgSpireWin", (sx + wx, fy, sz + 21.1), (3.4, 4.8, 0.4), C_WINDOW_DAY, "Glass"))

    # Flanking historic Kyiv blocks continuing behind Conservatory and down Khreshchatyk
    historic_blocks = [
        # (x, z, w, h, d, color)
        (-6, -124, 48, 36, 30, C_KYIV_CREAM),
        (-68, -138, 66, 38, 32, C_KYIV_CREAM),
        (82, -172, 46, 48, 36, C_POST_STONE),
        (54, -222, 54, 44, 38, C_KYIV_OCHRE),
        (-12, -210, 62, 46, 36, C_KYIV_CREAM),
        (-112, -165, 58, 42, 34, C_KYIV_OCHRE),
    ]
    for i, (bx, bz, bw, bh, bd, col) in enumerate(historic_blocks):
        items.append(b.part(f"KyivHistoric_{i}", (bx, bh / 2.0, bz), (bw, bh, bd), col, "Limestone"))
        items.append(b.part(f"KyivRoof_{i}", (bx, bh + 1.5, bz), (bw + 2, 3.0, bd + 2), C_SLATE_ROOF, "Slate"))
        for fy in range(10, bh - 4, 10):
            for wx in range(int(-bw / 2 + 6), int(bw / 2 - 4), 9):
                items.append(b.part("HistWin", (bx + wx, fy, bz + bd / 2 + 0.15), (3.4, 4.6, 0.35), C_WINDOW_DAY, "Glass", can_collide=False))

    # Distant misty Kyiv skyline towers (Peeking through overcast haze behind the square!)
    distant_towers = [
        (-140, -240, 32, 86, 28, C_KYIV_MIST),
        (-78, -255, 28, 72, 26, (152, 160, 170)),
        (-28, -268, 34, 96, 30, (144, 154, 166)),
        (24, -280, 30, 82, 28, C_KYIV_MIST),
        (96, -260, 36, 78, 30, (156, 160, 166)),
        (-195, -215, 38, 74, 30, C_KYIV_MIST),
    ]
    for i, (tx, tz, tw, th, td, col) in enumerate(distant_towers):
        items.append(b.part(f"DistantTower_{i}", (tx, th / 2.0, tz), (tw, th, td), col, "Concrete", cast_shadow=False))

    return b.model("KyivSkyline", items)


# ---------------------------------------------------------------------------
# 8. Iconic Maidan Christmas Tree Frame ("Yolka") + Black-Truss Civic Stage + Tents
# ---------------------------------------------------------------------------
def build_yolka_stage_and_tents(b: RbxBuilder) -> str:
    items: List[str] = []

    # --- A. Iconic Conical Maidan Christmas Tree Frame ("Yolka") dead center at (-10, 0, -28) ---
    yx, yz = -10.0, -28.0
    yolka: List[str] = [
        b.cyl_y("YolkaMast", (yx, 29.0, yz), 0.65, 58.0, C_STAGE_TRUSS, "Metal"),
    ]
    # Tall slender conical steel frame wrapped in peaceful Ukrainian blue/yellow & civic banners
    tiers = [
        (5.5, 8.6, 8.0, (44, 66, 52)),
        (13.0, 7.4, 7.4, C_UA_BLUE),
        (20.0, 6.2, 7.0, (224, 224, 228)),
        (27.0, 5.0, 7.0, C_UA_YELLOW),
        (34.0, 3.9, 6.8, C_UA_BLUE),
        (40.5, 2.8, 6.2, (42, 72, 52)),
        (46.5, 1.8, 5.6, C_UA_YELLOW),
        (52.0, 0.9, 5.0, C_UA_BLUE),
    ]
    for ti, (ty, rad, h, col) in enumerate(tiers):
        yolka.append(b.cyl_y(f"YolkaTier_{ti}", (yx, ty, yz), rad, h, col, "Fabric"))
        yolka.append(b.cyl_y(f"YolkaRing_{ti}", (yx, ty + h / 2.0, yz), rad + 0.25, 0.45, C_STAGE_TRUSS, "Metal"))
    # Central civic placard banner wrapped around mid-Yolka
    yolka.append(b.part("YolkaBanner", (yx, 20.0, yz), (11.2, 12.5, 11.2), C_UA_BLUE, "SmoothPlastic"))
    items.append(b.model("MaidanYolkaTree", yolka))

    # --- B. Realistic Black-Truss Civic Stage (Bottom-right foreground, X=+72, Z=+76, facing -X into crowd!) ---
    sx, sz = 72.0, 76.0
    stage = [
        # Heavy elevated dark stage deck
        b.part("StageDeck", (sx, 2.6, sz), (18, 5.2, 34), C_STAGE_BLACK, "Metal"),
        # Matte-black acoustic back & side walls (matching the photo's real industrial concert stage!)
        b.part("StageBackWall", (sx + 7.5, 14.5, sz), (2.2, 19.0, 32), C_STAGE_BLACK, "Metal"),
        b.part("StageSideWallN", (sx, 14.0, sz - 15.5), (17.0, 18.0, 1.6), (116, 120, 126), "Metal"),
        b.part("StageSideWallS", (sx, 14.0, sz + 15.5), (17.0, 18.0, 1.6), (116, 120, 126), "Metal"),
        # Sloped black concert roof canopy
        b.part("StageRoof", (sx, 25.0, sz), (21.0, 2.2, 36.0), C_STAGE_BLACK, "Metal"),
        # Silver steel scaffolding wings on both sides (super distinctive in the photo!)
        b.part("ScaffWingL1", (sx - 6.0, 12.5, sz - 21.0), (1.0, 25.0, 1.0), C_STAGE_TRUSS, "Metal"),
        b.part("ScaffWingL2", (sx + 4.0, 12.5, sz - 21.0), (1.0, 25.0, 1.0), C_STAGE_TRUSS, "Metal"),
        b.part("ScaffWingR1", (sx - 6.0, 12.5, sz + 21.0), (1.0, 25.0, 1.0), C_STAGE_TRUSS, "Metal"),
        b.part("ScaffWingR2", (sx + 4.0, 12.5, sz + 21.0), (1.0, 25.0, 1.0), C_STAGE_TRUSS, "Metal"),
        # Glowing stage backdrop banner facing -X toward crowd
        b.part(
            "StageBannerMain",
            (sx + 6.0, 14.5, sz),
            (0.6, 13.0, 26.0),
            C_UA_BLUE,
            "SmoothPlastic",
            children=[b.point_light((195, 220, 255), brightness=2.2, light_range=55.0, enabled=False)],
        ),
        # White support box truck parked right beside stage (visible bottom-right of photo!)
        b.part("StageTruckBox", (sx - 20.0, 5.2, sz + 22.0), (8.2, 7.6, 17.5), (212, 210, 204), "Metal"),
        b.part("StageTruckCab", (sx - 20.0, 4.0, sz + 11.0), (7.6, 5.6, 6.0), (222, 220, 214), "SmoothPlastic"),
        b.part("StageTruckWindshield", (sx - 20.0, 4.8, sz + 7.9), (6.8, 2.6, 0.3), C_WINDOW_DAY, "Glass"),
    ]
    items.append(b.model("MaidanCivicStage", stage))

    # --- C. Realistic Pitched-Roof Canvas Warming Tents (using erika's olive/khaki/white palette!) ---
    tent_specs = [
        # Left foreground cluster (prominent in bottom-left of photo!)
        (-74.0, 74.0, 16.0, 12.0, C_TENT_OLIVE, 0.25),
        (-66.0, 96.0, 15.0, 11.5, C_TENT_WHITE, -0.15),
        (-84.0, 108.0, 13.0, 10.0, C_TENT_GREEN, 0.1),
        (-54.0, 118.0, 14.0, 10.5, C_TENT_KHAKI, -0.2),
        # Mid-plaza & Khreshchatyk perimeter tents
        (36.0, -56.0, 12.0, 9.0, C_TENT_KHAKI, 0.12),
        (54.0, -24.0, 11.0, 8.5, C_TENT_OLIVE, -0.1),
        (-52.0, -18.0, 11.5, 8.5, C_TENT_WHITE, 0.2),
    ]
    for ti, (tx, tz, tw, td, col, yaw) in enumerate(tent_specs):
        rot = rot_xyz(0, yaw, 0)
        rot_opp = rot_xyz(0, yaw + math.pi, 0)
        t_parts = [
            b.part("TentWalls", (tx, 2.8, tz), (tw, 5.6, td), col, "Fabric", rot=rot),
            # Pitched A-frame canvas roof using two opposing WedgeParts!
            b.wedge("TentRoofA", transform_local((tx, 0, tz), yaw, 0, 7.6, -td / 4.0), (tw + 0.6, 4.2, td / 2.0 + 0.4), col, "Fabric", rot=rot),
            b.wedge("TentRoofB", transform_local((tx, 0, tz), yaw, 0, 7.6, td / 4.0), (tw + 0.6, 4.2, td / 2.0 + 0.4), col, "Fabric", rot=rot_opp),
        ]
        items.append(b.model(f"CivicTent_{ti + 1}", t_parts))

    # --- D. Tall Ceremonial Flagpoles with Ukrainian Flags ---
    for fi, (fx, fz) in enumerate([(-62.0, 18.0), (-78.0, 26.0), (24.0, 24.0)]):
        fp = [
            b.cyl_y("FlagMast", (fx, 22.0, fz), 0.26, 44.0, C_STAGE_TRUSS, "Metal"),
            b.part("PlazaFlagTop", (fx + 4.4, 41.2, fz), (8.6, 2.4, 0.14), C_UA_BLUE, "Fabric", can_collide=False),
            b.part("PlazaFlagBottom", (fx + 4.4, 38.8, fz), (8.6, 2.4, 0.14), C_UA_YELLOW, "Fabric", can_collide=False),
        ]
        items.append(b.model(f"SquareFlagpole_{fi + 1}", fp))

    return b.folder("YolkaStageAndTents", items)


# ---------------------------------------------------------------------------
# 9. Bus Station, Metro "M" Entrance & Kyiv City Buses (Left Foreground Transit Edge)
# ---------------------------------------------------------------------------
def build_bus_station_and_buses(b: RbxBuilder) -> str:
    items: List[str] = []
    sx, sz = -114.0, 96.0  # Left foreground Khreshchatyk transit bay

    # Sheltered Kyiv Bus Stop Pavilion facing +X toward the plaza
    shelter = [
        b.part("BusPlatform", (sx, 0.2, sz), (12, 0.6, 36), C_PAVING_MID, "Granite"),
        b.part("ShelterBackGlass", (sx - 4.2, 4.8, sz), (0.35, 8.6, 31), (156, 174, 186), "Glass", transparency=0.4),
        b.part("ShelterCanopy", (sx - 0.5, 9.6, sz), (9.2, 0.7, 34), (62, 68, 76), "Metal"),
        b.part("ShelterCanopySnow", (sx - 0.5, 10.1, sz), (8.8, 0.28, 33.5), C_SNOW_DAMP, "Snow"),
        b.part(
            "BusStationSign",
            (sx + 3.9, 10.8, sz),
            (0.5, 2.1, 28),
            C_BUS_BLUE,
            "SmoothPlastic",
            children=[b.point_light((225, 236, 255), brightness=1.6, light_range=34.0, enabled=False)],
        ),
        b.part("BusTimetableBoard", (sx - 3.4, 5.0, sz + 9.0), (0.45, 5.2, 6.8), (226, 228, 232), "SmoothPlastic"),
        b.part("BenchSeat1", (sx - 2.2, 1.7, sz - 6.0), (2.0, 0.45, 8.0), (122, 92, 64), "WoodPlanks"),
        b.part("BenchSeat2", (sx - 2.2, 1.7, sz + 2.0), (2.0, 0.45, 6.0), (122, 92, 64), "WoodPlanks"),
    ]
    for pz in (sz - 15, sz - 5, sz + 5, sz + 15):
        shelter.append(b.part("ShelterPost", (sx - 3.8, 4.8, pz), (0.55, 9.2, 0.55), (48, 52, 58), "Metal"))
    items.append(b.model("MaidanBusStation", shelter))

    # Metro "M" Entrance Pavilion right beside the Bus Station
    mx, mz = -114.0, 62.0
    metro = [
        b.part("MetroCanopy", (mx, 8.8, mz), (12.0, 0.8, 14.0), (46, 78, 60), "Metal"),
        b.part("MetroWallN", (mx, 4.2, mz - 6.2), (11.0, 8.4, 0.8), C_PAVING_DARK, "Granite"),
        b.part("MetroWallS", (mx, 4.2, mz + 6.2), (11.0, 8.4, 0.8), C_PAVING_DARK, "Granite"),
        b.part("MetroSignBoard", (mx + 6.1, 10.0, mz), (0.5, 2.0, 13.0), (22, 92, 56), "SmoothPlastic"),
        b.part("MetroPylon", (mx + 5.8, 6.5, mz - 8.5), (0.7, 13.0, 0.7), (48, 52, 58), "Metal"),
        b.part("MetroM", (mx + 5.8, 14.4, mz - 8.5), (0.6, 3.2, 3.0), (34, 186, 98), "SmoothPlastic"),
    ]
    items.append(b.model("MetroEntrance", metro))

    # Detailed Yellow Kyivpastrans Route 24 City Bus pulled up along the bus bay (aligned along Z!)
    bx, bz = -99.5, 94.0
    bus = [
        b.part("BusChassis", (bx, 1.9, bz), (7.8, 1.3, 27.5), (38, 40, 44), "Metal"),
        b.part("BusBody", (bx, 3.9, bz), (8.4, 3.0, 28.0), C_BUS_YELLOW, "SmoothPlastic", reflectance=0.12),
        b.part("BusStripe", (bx, 3.1, bz), (8.52, 0.7, 28.1), C_BUS_BLUE, "SmoothPlastic"),
        b.part("BusGlass", (bx, 7.0, bz), (8.2, 3.3, 27.6), C_WINDOW_DAY, "Glass", transparency=0.32, reflectance=0.25),
        b.part("BusRoof", (bx, 9.2, bz), (8.4, 1.0, 28.0), C_BUS_YELLOW, "SmoothPlastic"),
        b.part("BusHVAC", (bx, 10.2, bz + 1.0), (4.6, 0.9, 7.0), (206, 210, 214), "Metal"),
        b.part("BusDestFront", (bx, 8.3, bz - 14.1), (5.4, 1.1, 0.3), (18, 20, 24), "SmoothPlastic"),
    ]
    for wx in (-4.0, 4.0):
        for wz in (-8.5, 8.5):
            bus.append(b.cyl_x("BusWheel", (bx + wx, 1.7, bz + wz), 1.7, 1.1, (26, 28, 32), "SmoothPlastic"))
    items.append(b.model("KyivBus_Route24", bus))

    # Second white/blue Kyiv shuttle minibus (Marshrutka) parked near left foreground (matching white van in photo!)
    vx, vz = -98.0, 50.0
    van = [
        b.part("VanBody", (vx, 3.4, vz), (6.4, 4.6, 15.0), (222, 224, 226), "SmoothPlastic"),
        b.part("VanStripe", (vx, 2.8, vz), (6.5, 0.6, 15.1), C_UA_BLUE, "SmoothPlastic"),
        b.part("VanGlass", (vx, 5.2, vz), (6.3, 2.0, 14.4), C_WINDOW_DAY, "Glass", transparency=0.3),
        b.part("VanRoof", (vx, 6.5, vz), (6.2, 0.7, 14.6), (226, 228, 230), "SmoothPlastic"),
    ]
    for wx in (-3.0, 3.0):
        for wz in (-4.8, 4.8):
            van.append(b.cyl_x("VanWheel", (vx + wx, 1.2, vz + wz), 1.2, 0.9, (26, 28, 32), "SmoothPlastic"))
    items.append(b.model("KyivShuttleVan", van))

    return b.folder("BusStationAndTransit", items)


# ---------------------------------------------------------------------------
# 10. Baked Hero Crowd + Dense Baked Sea (~650 figures + ~120 flags visible even in Edit Mode!)
# ---------------------------------------------------------------------------
def build_baked_crowd(b: RbxBuilder, rng: random.Random) -> str:
    # Realistic dark muted Kyiv winter coats from erika:8100 (qwen3.6-35b-a3b-awq)!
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
        if (x + 8) ** 2 + (z - 48) ** 2 < 64:
            return True  # Player spawn pocket
        if (x + 92) ** 2 + (z + 8) ** 2 < 460:
            return True  # Spire base
        if (x + 10) ** 2 + (z + 28) ** 2 < 210:
            return True  # Yolka tree
        if 50 < x < 102 and 52 < z < 105:
            return True  # Civic Stage
        if x < -102 and z < 24:
            return True  # Globus wall & hill
        if -84 < x < -8 and z < -54:
            return True  # Conservatory
        if x > 92:
            return True  # Curved Post Office
        if x < -95 and z > 66:
            return True  # Bus station
        if -98 < x < -54 and 52 < z < 118:
            return True  # Left foreground tents
        return False

    # --- A. 12 Interactive Hero Citizens positioned across every landmark ---
    hero_spots = [
        (-74, 0, 12, 0.5, True),    # Near Spire
        (-46, 0, -40, 0.0, False),  # By Conservatory
        (-56, 0, 74, -0.4, False),  # By Tea Tents
        (-12, 0, -8, 0.2, True),    # By Yolka
        (-92, 0, 96, 1.4, False),   # At Bus Station
        (-138, 28, -42, -2.5, True),# Hotel Ukraine Overlook
        (76, 0, 12, -1.4, False),   # Main Post Office Arcade
        (42, 0, 72, -1.2, True),    # Near Civic Stage
        (-24, 0, 38, 0.3, True),    # Central Square
        (16, 0, 46, -0.4, False),   # Central Square East
        (18, 0, -64, 0.1, True),    # Khreshchatyk Approach
        (-80, 0, 44, 0.8, False),   # Near Globus
    ]
    hero_items: List[str] = []
    for idx, (hx, hy, hz, yaw, has_flag) in enumerate(hero_spots):
        rot = rot_xyz(0, yaw, 0)
        coat = rng.choice(coat_palette)
        hat = rng.choice(hat_palette)
        skin = rng.choice(skin_tones)
        parts = [
            b.part("Legs", (hx, hy + 1.1, hz), (1.7, 2.2, 0.9), (32, 34, 40), "Fabric", rot=rot),
            b.part("Torso", (hx, hy + 3.3, hz), (2.1, 2.3, 1.1), coat, "Fabric", rot=rot),
            b.part("Head", (hx, hy + 5.1, hz), (1.2, 1.2, 1.2), skin, "SmoothPlastic", shape=SHAPE_BALL, can_collide=False),
            b.part("Beanie", (hx, hy + 5.38, hz), (1.24, 1.24, 1.24), hat, "Fabric", shape=SHAPE_BALL, can_collide=False),
        ]
        if has_flag:
            parts.append(b.cyl_y("FlagPole", (hx + 1.2, hy + 6.5, hz), 0.08, 9.5, C_STAGE_TRUSS, "Metal", can_collide=False))
            parts.append(b.part("FlagTop", (hx + 3.0, hy + 10.2, hz), (3.6, 1.05, 0.09), C_UA_BLUE, "Fabric", rot=rot, can_collide=False))
            parts.append(b.part("FlagBottom", (hx + 3.0, hy + 9.15, hz), (3.6, 1.05, 0.09), C_UA_YELLOW, "Fabric", rot=rot, can_collide=False))
        hero_items.append(b.model(f"InteractiveCitizen_{idx + 1:02d}", parts))

    # --- B. Baked Dense Crowd Sea (~1,150 figures + ~220 flags visible immediately in Edit Mode!) ---
    sea_items: List[str] = []
    zones = [
        (560, -90, 88, -48, 56, 0.19),   # Dense square center carpet of people
        (320, -86, 54, 54, 132, 0.20),   # Foreground packing toward Trade Unions
        (240, -6, 88, -148, -48, 0.13),  # Crowd pouring down Khreshchatyk
        (110, -96, -40, 14, 62, 0.18),   # Around Independence Spire
    ]
    for count, x0, x1, z0, z1, flag_prob in zones:
        for _ in range(count):
            x = rng.uniform(x0, x1)
            z = rng.uniform(z0, z1)
            if is_blocked(x, z):
                continue
            h = rng.uniform(4.5, 5.4)
            yaw = rng.uniform(0, math.pi * 2)
            rot = rot_xyz(0, yaw, 0)
            coat = rng.choice(coat_palette)
            head_c = rng.choice(hat_palette)
            sea_items.append(b.part("CrowdBody", (x, h * 0.39, z), (2.0, h * 0.78, 1.2), coat, "Fabric", rot=rot, can_collide=False, cast_shadow=False))
            sea_items.append(b.part("CrowdHead", (x, h * 0.88, z), (1.18, 1.18, 1.18), head_c, "SmoothPlastic", shape=SHAPE_BALL, can_collide=False, cast_shadow=False))
            if rng.random() < flag_prob:
                ph = rng.uniform(8.5, 13.5)
                sea_items.append(b.cyl_y("FlagPole", (x + 0.5, ph / 2.0 + 1.5, z), 0.07, ph, C_STAGE_TRUSS, "Metal", can_collide=False, cast_shadow=False))
                rf = rng.random()
                top_y = ph + 0.8
                if rf < 0.65:
                    sea_items.append(b.part("FlagTop", (x + 2.2, top_y, z), (3.6, 1.05, 0.09), C_UA_BLUE, "Fabric", rot=rot, can_collide=False, cast_shadow=False))
                    sea_items.append(b.part("FlagBottom", (x + 2.2, top_y - 1.05, z), (3.6, 1.05, 0.09), C_UA_YELLOW, "Fabric", rot=rot, can_collide=False, cast_shadow=False))
                elif rf < 0.90:
                    sea_items.append(b.part("FlagTop", (x + 2.1, top_y - 0.5, z), (3.4, 2.0, 0.09), C_EU_BLUE, "Fabric", rot=rot, can_collide=False, cast_shadow=False))
                else:
                    sea_items.append(b.part("FlagTop", (x + 2.0, top_y - 0.5, z), (3.2, 1.9, 0.09), (222, 222, 226), "Fabric", rot=rot, can_collide=False, cast_shadow=False))

    return b.folder("HeroCrowd", hero_items) + b.folder("BakedCrowdSea", sea_items)


# ---------------------------------------------------------------------------
# Assemble Complete .rbxlx
# ---------------------------------------------------------------------------
def build_place_xml(root_dir: Path) -> Tuple[str, int, int]:
    b = RbxBuilder()
    rng = random.Random(20131208)

    server_src = (root_dir / "src/ServerScriptService/MaidanRuntime.server.lua").read_text(encoding="utf-8")
    client_src = (root_dir / "src/StarterPlayer/StarterPlayerScripts/MaidanHUD.client.lua").read_text(encoding="utf-8")

    # Startup Studio Camera matches the iconic Trade Unions Balcony Photo Angle!
    cam_pos = (10.0, 86.0, 178.0)
    cam_target = (-22.0, 28.0, -75.0)
    cam_rot = look_at_rot(cam_pos, cam_target)
    cam_ref = b.next_ref()
    camera_item = (
        f'<Item class="Camera" referent="{cam_ref}"><Properties>'
        '<string name="Name">Camera</string>'
        f"{cframe_xml(*cam_pos, cam_rot)}"
        '<float name="FieldOfView">70</float>'
        "</Properties></Item>"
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
            cframe_xml(-8.0, 0.6, 48.0),
            '<Vector3 name="size"><X>10</X><Y>1</Y><Z>10</Z></Vector3>',
        ],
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

    workspace_children = [
        camera_item,
        terrain_item,
        spawn_loc,
        build_ground_and_hill(b),
        build_hotel_ukraine(b, rng),
        build_globus_glass_wall(b),
        build_independence_spire(b),
        build_kyiv_conservatory(b),
        build_curved_post_office_arcade(b, rng),
        build_kyiv_skyline(b, rng),
        build_yolka_stage_and_tents(b),
        build_bus_station_and_buses(b),
        build_baked_crowd(b, rng),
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

    # Overcast Kyiv Winter Daylight Lighting (matched directly to the reference photo!)
    lighting_item = b.item(
        "Lighting",
        [
            '<string name="Name">Lighting</string>',
            '<token name="Technology">4</token>',  # Future lighting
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
                    '<float name="Density">0.34</float>',
                    '<float name="Offset">0.25</float>',
                    '<float name="Glare">0.0</float>',
                    '<float name="Haze">2.4</float>',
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
