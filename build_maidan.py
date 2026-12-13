#!/usr/bin/env python3
"""
build_maidan.py — Generates maidan-kyiv.rbxlx, a self-contained Roblox Studio place
depicting Maidan Nezalezhnosti (Independence Square), Kyiv, Ukraine during the peaceful
winter civic gatherings of 2013-2014.

Landmarks included:
  - Hotel Ukraine (Готель «Україна») perched on the terraced hillside
  - Independence Monument / Spire (Монумент Незалежності) with colonnade & golden Berehynia
  - Kyiv Conservatory (National Music Academy) on the west side of the square
  - Trade Unions Building (Будинок профспілок) & glowing Corner Clock Tower across Khreshchatyk
  - Main Post Office (Головпоштамт) & flanking Khreshchatyk facades
  - Globus Underground Mall glowing glass domes
  - Maidan Bus Station, Metro "M" Entrance, Coffee Kiosk & 2 detailed Kyiv city buses
  - Main Civic Stage, Warming / Hot Tea Tents, Ukrainian flags, and ~120 stylized citizens

Run:
  python3 build_maidan.py
Output:
  maidan-kyiv.rbxlx (double-click directly in Roblox Studio on Windows/Mac)
"""

from __future__ import annotations

import math
import os
import random
from pathlib import Path
from typing import Iterable, List, Optional, Tuple
from xml.sax.saxutils import escape

# ---------------------------------------------------------------------------
# Roblox Material Enum Integer Values (verified against Roblox API)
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

SHAPE_BLOCK = 0
SHAPE_BALL = 1
SHAPE_CYLINDER = 2


def pack_color3uint8(r: int, g: int, b: int) -> int:
    r = max(0, min(255, int(r)))
    g = max(0, min(255, int(g)))
    b = max(0, min(255, int(b)))
    return (0xFF << 24) | (r << 16) | (g << 8) | b


def rot_matrix_euler_xyz(rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> Tuple[float, ...]:
    """Return 3x3 rotation matrix R = Ry(ry) * Rx(rx) * Rz(rz) as 9 floats (R00..R22)."""
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)

    # Rx
    ax = (
        (1.0, 0.0, 0.0),
        (0.0, cx, -sx),
        (0.0, sx, cx),
    )
    # Ry
    ay = (
        (cy, 0.0, sy),
        (0.0, 1.0, 0.0),
        (-sy, 0.0, cy),
    )
    # Rz
    az = (
        (cz, -sz, 0.0),
        (sz, cz, 0.0),
        (0.0, 0.0, 1.0),
    )

    def matmul(a, b):
        return tuple(
            tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3))
            for i in range(3)
        )

    m = matmul(matmul(ay, ax), az)
    return (
        m[0][0], m[0][1], m[0][2],
        m[1][0], m[1][1], m[1][2],
        m[2][0], m[2][1], m[2][2],
    )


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


class RbxBuilder:
    """Lightweight XML node builder for valid Roblox .rbxlx place files."""

    def __init__(self) -> None:
        self._ref_id = 0
        self.part_count = 0
        self.light_count = 0

    def next_ref(self) -> str:
        self._ref_id += 1
        return f"RBX{self._ref_id:06d}"

    def item(self, cls: str, props: List[str], children: Optional[List[str]] = None) -> str:
        ref = self.next_ref()
        inner_props = "".join(props)
        inner_children = "".join(children) if children else ""
        return f'<Item class="{cls}" referent="{ref}"><Properties>{inner_props}</Properties>{inner_children}</Item>'

    def folder(self, name: str, children: List[str]) -> str:
        return self.item("Folder", [f'<string name="Name">{escape(name)}</string>'], children)

    def model(self, name: str, children: List[str]) -> str:
        return self.item("Model", [f'<string name="Name">{escape(name)}</string>'], children)

    def point_light(
        self,
        color: Tuple[int, int, int],
        brightness: float = 1.6,
        light_range: float = 36.0,
        shadows: bool = True,
    ) -> str:
        self.light_count += 1
        return self.item(
            "PointLight",
            [
                '<string name="Name">PointLight</string>',
                color3_xml("Color", *color),
                f'<float name="Brightness">{brightness:.3f}</float>',
                f'<float name="Range">{light_range:.2f}</float>',
                f'<bool name="Shadows">{"true" if shadows else "false"}</bool>',
                '<bool name="Enabled">true</bool>',
            ],
        )

    def spot_light(
        self,
        color: Tuple[int, int, int],
        brightness: float = 2.4,
        light_range: float = 60.0,
        angle: float = 65.0,
        face: int = 1,  # 0=Right, 1=Top, 2=Back, 3=Left, 4=Bottom, 5=Front
        shadows: bool = True,
    ) -> str:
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
                f'<bool name="Shadows">{"true" if shadows else "false"}</bool>',
                '<bool name="Enabled">true</bool>',
            ],
        )

    def part(
        self,
        name: str,
        pos: Tuple[float, float, float],
        size: Tuple[float, float, float],
        color: Tuple[int, int, int],
        material: str = "SmoothPlastic",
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
        sx = max(0.05, float(size[0]))
        sy = max(0.05, float(size[1]))
        sz = max(0.05, float(size[2]))
        r = rot if rot is not None else (1, 0, 0, 0, 1, 0, 0, 0, 1)
        props = [
            f'<string name="Name">{escape(name)}</string>',
            '<bool name="Anchored">true</bool>',
            f'<bool name="CanCollide">{"true" if can_collide else "false"}</bool>',
            f'<bool name="CastShadow">{"true" if cast_shadow else "false"}</bool>',
            cframe_xml(pos[0], pos[1], pos[2], r),
            f'<Vector3 name="size"><X>{sx:.4f}</X><Y>{sy:.4f}</Y><Z>{sz:.4f}</Z></Vector3>',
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

    def cyl_vertical(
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
        children: Optional[List[str]] = None,
    ) -> str:
        """Vertical cylinder along world Y (Roblox cylinders have axis along local X)."""
        rot_z90 = rot_matrix_euler_xyz(0.0, 0.0, math.pi / 2.0)
        d = radius * 2.0
        return self.part(
            name=name,
            pos=pos,
            size=(height, d, d),
            color=color,
            material=material,
            rot=rot_z90,
            shape=SHAPE_CYLINDER,
            transparency=transparency,
            reflectance=reflectance,
            can_collide=can_collide,
            cast_shadow=cast_shadow,
            children=children,
        )

    def cyl_axis_z(
        self,
        name: str,
        pos: Tuple[float, float, float],
        radius: float,
        length: float,
        color: Tuple[int, int, int],
        material: str = "Metal",
    ) -> str:
        """Horizontal cylinder with axle along world Z (useful for wheels on X-aligned buses)."""
        rot_y90 = rot_matrix_euler_xyz(0.0, math.pi / 2.0, 0.0)
        d = radius * 2.0
        return self.part(
            name=name,
            pos=pos,
            size=(length, d, d),
            color=color,
            material=material,
            rot=rot_y90,
            shape=SHAPE_CYLINDER,
        )

    def script(self, cls: str, name: str, source: str) -> str:
        safe_src = source.replace("]]>", "]]]]><![CDATA[>")
        return self.item(
            cls,
            [
                f'<string name="Name">{escape(name)}</string>',
                f'<ProtectedString name="Source"><![CDATA[{safe_src}]]></ProtectedString>',
                '<bool name="Disabled">false</bool>',
            ],
        )


# ---------------------------------------------------------------------------
# Color Palette (Winter Dusk Kyiv — Warm Architectural Stone + Cool Snow)
# ---------------------------------------------------------------------------
C_SNOW = (226, 234, 244)
C_SNOW_SHADE = (196, 208, 224)
C_GRANITE_DARK = (72, 76, 84)
C_GRANITE_MID = (108, 112, 120)
C_GRANITE_LIGHT = (146, 148, 154)
C_ASPHALT = (42, 46, 52)
C_MARBLE = (232, 232, 228)
C_MARBLE_WARM = (224, 218, 206)
C_HOTEL_CREAM = (212, 196, 168)
C_HOTEL_TRIM = (234, 226, 208)
C_HOTEL_BASE = (138, 124, 112)
C_CONSERVATORY = (222, 204, 172)
C_POST_OFFICE = (206, 184, 152)
C_TRADE_WHITE = (224, 228, 234)
C_TRADE_RIB = (202, 208, 216)
C_GLASS_DARK = (32, 46, 66)
C_GLASS_GLOBUS = (88, 138, 178)
C_WIN_LIT_WARM = (255, 214, 132)
C_WIN_LIT_SOFT = (242, 198, 118)
C_WIN_LIT_COOL = (202, 226, 255)
C_GOLD = (228, 184, 62)
C_GOLD_GLOW = (255, 216, 98)
C_UA_BLUE = (0, 87, 183)
C_UA_YELLOW = (255, 221, 0)
C_BUS_YELLOW = (244, 196, 24)
C_BUS_BLUE = (22, 78, 156)
C_LAMP_IRON = (36, 40, 48)
C_LAMP_GLOW = (255, 222, 158)
C_PINE = (36, 62, 46)
C_BARK = (74, 56, 44)


# ---------------------------------------------------------------------------
# 1. Ground, Plaza, Hillside Terraces, Khreshchatyk & Globus Domes
# ---------------------------------------------------------------------------
def build_ground_and_plaza(b: RbxBuilder) -> str:
    items: List[str] = []

    # Wide winter city base slab so horizon never drops into void
    items.append(b.part("CityGroundBase", (0, -3.0, 20), (900, 4, 900), C_SNOW_SHADE, "Snow"))

    # Lower Maidan Plaza (Granite & Cobblestone pedestrian square, Y top = 0)
    items.append(b.part("MaidanPlazaMain", (0, -0.5, 18), (240, 1, 112), C_GRANITE_MID, "Cobblestone"))
    # Decorative lighter granite radial walkways across the square
    items.append(b.part("PlazaAxisNS", (0, -0.45, 22), (24, 1, 100), C_GRANITE_LIGHT, "Granite"))
    items.append(b.part("PlazaAxisEW", (0, -0.45, 20), (220, 1, 16), C_GRANITE_LIGHT, "Granite"))
    # Snow patches dusted over plaza margins
    for sx, sz, sw, sd in [
        (-86, -18, 34, 20), (84, -14, 38, 22), (-74, 54, 28, 14),
        (78, 56, 32, 16), (-38, -22, 20, 12), (40, -20, 22, 12),
    ]:
        items.append(b.part("PlazaSnowDrift", (sx, 0.08, sz), (sw, 0.22, sd), C_SNOW, "Snow", can_collide=False))

    # Khreshchatyk Boulevard (Z = +74 .. +124, 50 studs wide)
    items.append(b.part("KhreshchatykRoad", (0, -0.65, 99), (560, 1, 44), C_ASPHALT, "Asphalt"))
    # South & North grand sidewalks along Khreshchatyk
    items.append(b.part("KhreshchatykSidewalkSouth", (0, -0.35, 73), (560, 1, 10), C_GRANITE_LIGHT, "Pavement"))
    items.append(b.part("KhreshchatykSidewalkNorth", (0, -0.35, 126), (560, 1, 14), C_GRANITE_LIGHT, "Pavement"))
    items.append(b.part("NorthPlazaApron", (0, -0.5, 168), (460, 1, 80), C_GRANITE_MID, "Pavement"))

    # Road lane dashes & center double line
    items.append(b.part("CenterLine1", (0, -0.12, 98.4), (520, 0.08, 0.45), (218, 218, 214), "SmoothPlastic", can_collide=False))
    items.append(b.part("CenterLine2", (0, -0.12, 99.6), (520, 0.08, 0.45), (218, 218, 214), "SmoothPlastic", can_collide=False))
    for lx in range(-220, 225, 22):
        for lz in (85.5, 112.5):
            items.append(b.part("LaneDash", (lx, -0.12, lz), (9, 0.08, 0.35), (205, 208, 212), "SmoothPlastic", can_collide=False))

    # Zebra crosswalk across Khreshchatyk connecting Maidan to Trade Unions & Bus Station
    for cx in (-8, 104):
        for stripe_z in range(79, 120, 4):
            items.append(b.part("CrosswalkStripe", (cx, -0.11, stripe_z), (8, 0.08, 2.0), (228, 230, 232), "SmoothPlastic", can_collide=False))

    # Snowbanks lining the curbs
    for curb_z in (77.5, 120.5):
        for bx in (-145, -75, 45, 175):
            items.append(b.part("CurbSnowbank", (bx, 0.35, curb_z), (42, 0.85, 2.4), C_SNOW, "Snow"))

    # ------------------------------------------------------------------
    # Terraced Hillside (Instytutska Hill) climbing from Z=-32 (Y=0) to Z=-96 (Y=38)
    # Split cleanly around the two climbable staircase corridors (X=-53..-39 and X=39..53)
    # ------------------------------------------------------------------
    hill_levels = [
        # (z_center, depth, y_top)
        (-40, 16, 6.0),
        (-52, 16, 13.0),
        (-64, 16, 20.0),
        (-76, 16, 27.5),
        (-88, 16, 34.0),
        (-139, 86, 38.0),  # Upper Hotel Ukraine esplanade plateau (Z=-96 .. -182)
    ]
    # 3 X-spans leaving open stairways at X=[-53.5..-38.5] and X=[38.5..53.5]
    hill_spans = [(-100.0, 93.0), (0.0, 77.0), (100.0, 93.0)]
    wall_spans = [(-87.0, 66.0), (0.0, 77.0), (87.0, 66.0)]

    for idx, (zc, dep, ytop) in enumerate(hill_levels):
        wall_z = zc + dep / 2.0
        if idx < 5:
            for sp_i, (sx_c, sx_w) in enumerate(hill_spans):
                items.append(b.part(f"HillTerrace_{idx}_{sp_i}", (sx_c, ytop / 2.0 - 0.5, zc), (sx_w, ytop + 1.0, dep), C_SNOW, "Snow"))
            for sp_i, (wx_c, wx_w) in enumerate(wall_spans):
                items.append(b.part(f"TerraceWall_{idx}_{sp_i}", (wx_c, ytop / 2.0, wall_z), (wx_w, ytop, 2.2), C_GRANITE_DARK, "Granite"))
                items.append(b.part(f"TerraceCap_{idx}_{sp_i}", (wx_c, ytop + 0.3, wall_z), (wx_w + 1.0, 0.7, 2.8), C_GRANITE_LIGHT, "Granite"))
                if idx == 2:
                    items.append(b.part(f"TerraceRail_{idx}_{sp_i}", (wx_c, ytop + 2.6, wall_z + 0.4), (wx_w, 0.5, 0.6), C_MARBLE_WARM, "Marble"))
        else:
            # Continuous upper Hotel Ukraine esplanade behind the stairs (Z=-96..-182)
            items.append(b.part("HotelEsplanadePlateau", (0, ytop / 2.0 - 0.5, zc), (290, ytop + 1.0, dep), C_SNOW, "Snow"))
            items.append(b.part("HotelEsplanadePaving", (0, ytop - 0.35, -110.0), (190, 0.8, 30), C_GRANITE_LIGHT, "Granite"))
            for sp_i, (wx_c, wx_w) in enumerate(wall_spans):
                items.append(b.part(f"TerraceWall_{idx}_{sp_i}", (wx_c, ytop / 2.0, wall_z), (wx_w, ytop, 2.2), C_GRANITE_DARK, "Granite"))
                items.append(b.part(f"TerraceCap_{idx}_{sp_i}", (wx_c, ytop + 0.3, wall_z), (wx_w + 1.0, 0.7, 2.8), C_GRANITE_LIGHT, "Granite"))
                items.append(b.part(f"TerraceRail_{idx}_{sp_i}", (wx_c, ytop + 2.6, wall_z + 0.4), (wx_w, 0.5, 0.6), C_MARBLE_WARM, "Marble"))
                for px in range(int(wx_c - wx_w / 2.0 + 4), int(wx_c + wx_w / 2.0 - 2), 14):
                    items.append(b.part("RailPost", (px, ytop + 1.4, wall_z + 0.4), (0.8, 2.2, 0.8), C_MARBLE_WARM, "Marble"))

    # Two symmetrical grand climbable granite staircases up to Hotel Ukraine (X = -46 and X = +46)
    num_steps = 38
    for side_name, sx in (("West", -46), ("East", 46)):
        for st in range(num_steps):
            sy = (st + 1) * 1.0
            sz = -31.5 - st * 1.72
            items.append(b.part(f"HillStep_{side_name}_{st}", (sx, sy / 2.0, sz), (14, sy, 2.1), C_GRANITE_LIGHT, "Granite"))
        # Side cheek walls cleanly framing the open stair corridor
        for dx in (-7.4, 7.4):
            items.append(b.part(f"StairWall_{side_name}", (sx + dx, 19.0, -64.0), (1.2, 38.0, 68.0), C_GRANITE_DARK, "Granite"))

    # ------------------------------------------------------------------
    # Globus Underground Mall Iconic Glass Domes on the Lower Plaza
    # ------------------------------------------------------------------
    for d_idx, (dx, dz, dr) in enumerate([(-56, 16, 12.5), (56, 14, 12.5)]):
        dome_children: List[str] = []
        # Granite circular rim
        dome_children.append(b.cyl_vertical("GlobusRim", (dx, 0.8, dz), dr + 1.4, 1.6, C_GRANITE_DARK, "Granite"))
        # Stepped glazed glass dome rings
        for ring_i, (r_frac, y_off, h_ring) in enumerate([
            (1.0, 2.4, 2.2), (0.88, 4.4, 2.0), (0.70, 6.2, 1.8), (0.48, 7.8, 1.5), (0.24, 9.0, 1.0),
        ]):
            dome_children.append(
                b.cyl_vertical(
                    f"GlobusGlass_{ring_i}",
                    (dx, y_off, dz),
                    dr * r_frac,
                    h_ring,
                    C_GLASS_GLOBUS,
                    "Glass",
                    transparency=0.38,
                    reflectance=0.35,
                )
            )
            # Dark steel structural rib ring
            dome_children.append(
                b.cyl_vertical(
                    f"GlobusFrame_{ring_i}",
                    (dx, y_off + h_ring / 2.0, dz),
                    dr * r_frac + 0.15,
                    0.28,
                    C_LAMP_IRON,
                    "Metal",
                )
            )
        # Warm subterranean mall glow core inside dome
        dome_children.append(
            b.cyl_vertical(
                "GlobusWarmCore",
                (dx, 1.4, dz),
                dr * 0.62,
                1.2,
                (255, 206, 126),
                "Neon",
                transparency=0.25,
                can_collide=False,
                children=[b.point_light((255, 206, 130), brightness=1.9, light_range=38.0, shadows=False)],
            )
        )
        items.append(b.model(f"GlobusDome_{d_idx + 1}", dome_children))

    # ------------------------------------------------------------------
    # Classic Kyiv Double-Globe Streetlamps along Khreshchatyk & Plaza
    # ------------------------------------------------------------------
    lamp_positions = [
        # South curb of Khreshchatyk
        (-130, 0, 72), (-90, 0, 72), (-50, 0, 72), (-10, 0, 72), (30, 0, 72), (70, 0, 72), (110, 0, 72), (150, 0, 72),
        # North curb of Khreshchatyk
        (-130, 0, 125), (-90, 0, 125), (-50, 0, 125), (-10, 0, 125), (30, 0, 125), (70, 0, 125), (150, 0, 125),
        # Plaza perimeter & Hotel Ukraine esplanade
        (-74, 0, -4), (74, 0, -4), (-34, 0, 42), (38, 0, 42),
        (-60, 38, -94), (-22, 38, -94), (22, 38, -94), (60, 38, -94),
    ]
    for i, (lx, ly, lz) in enumerate(lamp_positions):
        has_light = (i % 2 == 0)  # Keep active shadow lights crisp & fast
        l_parts = [
            b.cyl_vertical("LampBase", (lx, ly + 1.0, lz), 0.75, 2.0, C_LAMP_IRON, "Metal"),
            b.cyl_vertical("LampPole", (lx, ly + 9.5, lz), 0.28, 16.5, C_LAMP_IRON, "Metal"),
            b.part("LampCrossbar", (lx, ly + 17.2, lz), (3.8, 0.32, 0.32), C_LAMP_IRON, "Metal"),
        ]
        for g_dx in (-1.6, 1.6):
            l_children = (
                [b.point_light((255, 214, 146), brightness=1.55, light_range=48.0, shadows=True)]
                if (has_light and g_dx > 0)
                else None
            )
            l_parts.append(
                b.part(
                    "LampGlobe",
                    (lx + g_dx, ly + 18.2, lz),
                    (1.5, 1.5, 1.5),
                    C_LAMP_GLOW,
                    "Neon",
                    shape=SHAPE_BALL,
                    can_collide=False,
                    cast_shadow=False,
                    children=l_children,
                )
            )
        items.append(b.model(f"KyivLamp_{i + 1}", l_parts))

    # ------------------------------------------------------------------
    # Winter Snow-Frosted Chestnut & Evergreen Trees on Hillside & Boulevard
    # ------------------------------------------------------------------
    tree_spots = [
        (-86, 20, -64), (-70, 27.5, -76), (-98, 13, -52),
        (86, 20, -64), (70, 27.5, -76), (98, 13, -52),
        (-102, 38, -104), (102, 38, -104),
        (-148, 0, 70), (156, 0, 70), (-148, 0, 128), (168, 0, 128),
    ]
    for ti, (tx, ty, tz) in enumerate(tree_spots):
        t_parts = [
            b.cyl_vertical("Trunk", (tx, ty + 3.5, tz), 0.7, 7.0, C_BARK, "Wood"),
            b.cyl_vertical("Foliage1", (tx, ty + 7.5, tz), 4.6, 4.2, C_PINE, "Grass"),
            b.cyl_vertical("SnowCap1", (tx, ty + 9.4, tz), 4.2, 0.7, C_SNOW, "Snow"),
            b.cyl_vertical("Foliage2", (tx, ty + 11.4, tz), 3.4, 3.8, C_PINE, "Grass"),
            b.cyl_vertical("SnowCap2", (tx, ty + 13.1, tz), 3.0, 0.6, C_SNOW, "Snow"),
            b.cyl_vertical("Foliage3", (tx, ty + 14.8, tz), 2.0, 3.2, C_PINE, "Grass"),
            b.cyl_vertical("SnowCap3", (tx, ty + 16.3, tz), 1.6, 0.6, C_SNOW, "Snow"),
        ]
        items.append(b.model(f"WinterPine_{ti + 1}", t_parts))

    return b.folder("GroundAndPlaza", items)


# ---------------------------------------------------------------------------
# 2. Independence Monument / The Spire (Монумент Незалежності)
# ---------------------------------------------------------------------------
def build_independence_spire(b: RbxBuilder) -> str:
    items: List[str] = []
    cx, cz = 0.0, -18.0

    # Grand Stepped Granite & Marble Base Plinth
    items.append(b.part("PlinthStep1", (cx, 0.7, cz), (44, 1.4, 24), C_GRANITE_DARK, "Granite"))
    items.append(b.part("PlinthStep2", (cx, 1.9, cz), (40, 1.0, 20), C_GRANITE_LIGHT, "Granite"))
    items.append(b.part("PlinthStep3", (cx, 3.0, cz), (36, 1.2, 16), C_MARBLE_WARM, "Marble"))

    # Neoclassical Triumphal Base Colonnade & Central Archway (Y = 3.6 .. 22.0)
    # Left & right arch piers
    for side in (-1, 1):
        px = cx + side * 6.8
        items.append(b.part("ArchPier", (px, 12.2, cz), (6.4, 17.2, 10.5), C_MARBLE, "Marble"))
        # Flanking curved-feel colonnade wings (4 Corinthian columns per wing)
        for col_i in range(4):
            col_x = cx + side * (11.5 + col_i * 4.2)
            col_z = cz + col_i * 1.15  # subtle embracing arc facing the square
            items.append(b.part("ColPlinth", (col_x, 4.4, col_z), (2.2, 1.6, 2.2), C_MARBLE_WARM, "Marble"))
            items.append(b.cyl_vertical("ColShaft", (col_x, 12.6, col_z), 0.78, 15.0, C_MARBLE, "Marble"))
            items.append(b.part("ColCapital", (col_x, 20.4, col_z), (2.3, 1.2, 2.3), C_MARBLE_WARM, "Marble"))
        # Wing entablature beam
        wing_rot = rot_matrix_euler_xyz(0.0, side * -0.26, 0.0)
        items.append(b.part("WingEntablature", (cx + side * 17.8, 22.0, cz + 1.8), (16.5, 2.6, 4.4), C_MARBLE, "Marble", rot=wing_rot))
        items.append(b.part("WingCornice", (cx + side * 17.8, 23.6, cz + 1.8), (17.2, 0.9, 5.2), C_MARBLE_WARM, "Marble", rot=wing_rot))

    # Central Arch Lintel & Pedestal Crown
    items.append(b.part("ArchCrown", (cx, 21.8, cz), (20.5, 4.2, 11.8), C_MARBLE, "Marble"))
    items.append(b.part("ArchCornice", (cx, 24.4, cz), (22.0, 1.2, 13.0), C_MARBLE_WARM, "Marble"))
    # Gilded Coat of Arms / Tryzub relief plaque on front of arch
    items.append(b.part("TryzubPlaque", (cx, 21.8, cz + 6.0), (4.2, 4.6, 0.4), C_GOLD, "Metal", reflectance=0.35))

    # Pedestal drum transitioning to the Spire
    items.append(b.part("SpirePedestal", (cx, 28.0, cz), (11.5, 6.2, 11.5), C_MARBLE, "Marble"))
    items.append(b.cyl_vertical("SpireBaseRing", (cx, 32.0, cz), 5.0, 2.2, C_MARBLE_WARM, "Marble"))

    # Iconic Tall White Triumphal Column / Spire (Y = 33 .. 114, 81 studs of pure column!)
    # Segmented slightly tapered silhouette for monumental realism
    spire_segments = [
        (33.0, 62.0, 3.85),
        (62.0, 90.0, 3.55),
        (90.0, 112.0, 3.25),
    ]
    for s_idx, (y0, y1, rad) in enumerate(spire_segments):
        h = y1 - y0
        ym = (y0 + y1) / 2.0
        items.append(b.cyl_vertical(f"SpireShaft_{s_idx}", (cx, ym, cz), rad, h, C_MARBLE, "Marble"))
        # Decorative bronze/gold collar band between sections
        items.append(b.cyl_vertical(f"SpireRing_{s_idx}", (cx, y1, cz), rad + 0.35, 0.9, C_GOLD, "Metal", reflectance=0.3))
        # Vertical architectural flutes (8 ribs around shaft)
        for fl in range(8):
            ang = fl * (math.pi / 4.0)
            fx = cx + math.cos(ang) * (rad - 0.1)
            fz = cz + math.sin(ang) * (rad - 0.1)
            frot = rot_matrix_euler_xyz(0.0, -ang, 0.0)
            items.append(b.part("SpireFlute", (fx, ym, fz), (0.45, h - 0.6, 0.55), C_MARBLE_WARM, "Marble", rot=frot, can_collide=False))

    # Ornate Gilded Capital (Y = 112 .. 119)
    items.append(b.cyl_vertical("CapitalLower", (cx, 113.5, cz), 4.0, 2.6, C_MARBLE, "Marble"))
    items.append(b.part("CapitalAbacus", (cx, 116.0, cz), (8.8, 2.2, 8.8), C_GOLD, "Metal", reflectance=0.4))
    items.append(b.cyl_vertical("CapitalCrown", (cx, 118.2, cz), 3.4, 2.0, C_GOLD, "Metal", reflectance=0.45))

    # Sculptural Golden Berehynia Statue atop the Spire (Y = 119 .. 138)
    items.append(b.part("BerehyniaOrb", (cx, 120.5, cz), (4.6, 4.6, 4.6), C_GOLD, "Metal", shape=SHAPE_BALL, reflectance=0.5))
    items.append(b.cyl_vertical("BerehyniaRobe", (cx, 126.2, cz), 1.85, 8.4, C_GOLD, "Metal", reflectance=0.5))
    items.append(b.part("BerehyniaTorso", (cx, 131.0, cz), (2.6, 3.6, 1.8), C_GOLD, "Metal", reflectance=0.5))
    items.append(b.part("BerehyniaHead", (cx, 133.8, cz), (1.7, 1.8, 1.7), C_GOLD, "Metal", shape=SHAPE_BALL, reflectance=0.5))
    # Raised arms holding the golden viburnum branch aloft
    items.append(b.part("BerehyniaArmL", (cx - 2.1, 133.5, cz + 0.4), (0.7, 4.4, 0.7), C_GOLD, "Metal", rot=rot_matrix_euler_xyz(0.2, 0, 0.45)))
    items.append(b.part("BerehyniaArmR", (cx + 2.1, 133.5, cz + 0.4), (0.7, 4.4, 0.7), C_GOLD, "Metal", rot=rot_matrix_euler_xyz(0.2, 0, -0.45)))
    items.append(
        b.part(
            "BerehyniaViburnumBranch",
            (cx, 136.4, cz + 0.9),
            (7.6, 0.85, 0.85),
            C_GOLD_GLOW,
            "Neon",
            can_collide=False,
            children=[b.point_light((255, 220, 120), brightness=2.8, light_range=55.0, shadows=False)],
        )
    )

    # Monumental Uplights bathing the white marble spire at dusk/night
    for ux, uz in [(cx - 8, cz + 8), (cx + 8, cz + 8), (cx, cz - 8)]:
        items.append(
            b.part(
                "MonumentUplight",
                (ux, 24.8, uz),
                (1.4, 0.5, 1.4),
                C_GOLD_GLOW,
                "Neon",
                can_collide=False,
                children=[b.spot_light((255, 224, 162), brightness=4.2, light_range=115.0, angle=58.0, face=1, shadows=True)],
            )
        )
    # Warm ground glow inside the central triumphal arch
    items.append(
        b.part(
            "ArchGlow",
            (cx, 18.8, cz),
            (3.0, 0.4, 3.0),
            C_LAMP_GLOW,
            "Neon",
            can_collide=False,
            children=[b.point_light((255, 214, 148), brightness=2.6, light_range=44.0, shadows=True)],
        )
    )

    return b.model("IndependenceSpire", items)


# ---------------------------------------------------------------------------
# 3. Hotel Ukraine (Готель «Україна») — Towering on Instytutska Hill
# ---------------------------------------------------------------------------
def build_hotel_ukraine(b: RbxBuilder, rng: random.Random) -> str:
    items: List[str] = []
    base_y = 38.0
    cz = -150.0

    # Grand granite base plinth & welcoming entrance portico
    items.append(b.part("HotelBaseMain", (0, base_y + 9.0, cz), (168, 18, 42), C_HOTEL_BASE, "Granite"))
    # Ground floor front colonnade facing Maidan (+Z)
    for px in range(-72, 76, 12):
        items.append(b.cyl_vertical("HotelPorticoCol", (px, base_y + 9.0, cz + 23.0), 1.35, 18.0, C_HOTEL_TRIM, "Marble"))
    items.append(b.part("HotelPorticoRoof", (0, base_y + 18.8, cz + 22.5), (156, 2.2, 8.0), C_HOTEL_TRIM, "Limestone"))
    # Warm glowing lobby entrance doors
    items.append(
        b.part(
            "HotelLobbyGlass",
            (0, base_y + 6.5, cz + 21.1),
            (26, 11.5, 0.6),
            C_WIN_LIT_WARM,
            "Neon",
            transparency=0.15,
            children=[b.point_light((255, 212, 138), brightness=2.4, light_range=55.0, shadows=True)],
        )
    )

    # Left & Right 10-Story Wings (Y = 56 .. 134)
    for side_name, wx in (("WestWing", -55.0), ("EastWing", 55.0)):
        items.append(b.part(f"Hotel{side_name}", (wx, base_y + 57.0, cz - 2.0), (56, 78, 36), C_HOTEL_CREAM, "Limestone"))
        # Horizontal classical cornices
        for cy_off in (38, 64, 96):
            items.append(b.part("WingCornice", (wx, base_y + cy_off, cz - 1.2), (58.5, 2.0, 38.5), C_HOTEL_TRIM, "Marble"))
        # Vertical pilasters across facade
        for pil_dx in (-24, -12, 0, 12, 24):
            items.append(b.part("WingPilaster", (wx + pil_dx, base_y + 57.0, cz + 16.5), (2.2, 78, 1.4), C_HOTEL_TRIM, "Limestone"))
        # Hotel room windows (grid of dark glass + warmly lit rooms)
        for floor in range(8):
            wy = base_y + 24.0 + floor * 8.6
            for col in range(7):
                win_x = wx - 21.0 + col * 7.0
                lit = rng.random() < 0.44
                wcol = rng.choice([C_WIN_LIT_WARM, C_WIN_LIT_SOFT]) if lit else C_GLASS_DARK
                wmat = "Neon" if lit else "Glass"
                items.append(b.part("HotelWindow", (win_x, wy, cz + 16.2), (3.4, 4.6, 0.4), wcol, wmat, can_collide=False))

    # Monumental Central 14-Story Tower (Y = 56 .. 168)
    items.append(b.part("HotelCenterTower", (0, base_y + 74.0, cz + 2.0), (58, 112, 42), C_HOTEL_CREAM, "Limestone"))
    for cy_off in (42, 82, 112, 130):
        items.append(b.part("TowerCornice", (0, base_y + cy_off, cz + 2.2), (61.5, 2.6, 44.5), C_HOTEL_TRIM, "Marble"))
    for pil_x in (-24, -14, -5, 5, 14, 24):
        items.append(b.part("TowerPilaster", (pil_x, base_y + 74.0, cz + 23.4), (2.4, 112, 1.5), C_HOTEL_TRIM, "Limestone"))

    # Central tower windows (12 floors!)
    for floor in range(12):
        wy = base_y + 24.0 + floor * 8.6
        for col in range(6):
            win_x = -20.0 + col * 8.0
            lit = rng.random() < 0.48
            wcol = rng.choice([C_WIN_LIT_WARM, C_WIN_LIT_SOFT, C_WIN_LIT_COOL]) if lit else C_GLASS_DARK
            wmat = "Neon" if lit else "Glass"
            items.append(b.part("TowerWindow", (win_x, wy, cz + 23.1), (4.0, 4.8, 0.4), wcol, wmat, can_collide=False))

    # Stepped Upper Crown Pavilion + Decorative Rooftop Obelisks + Spire (Y = 168 .. 208)
    items.append(b.part("HotelCrownTier", (0, base_y + 141.0, cz + 2.0), (36, 22, 28), C_HOTEL_TRIM, "Limestone"))
    items.append(b.part("HotelCrownCap", (0, base_y + 153.0, cz + 2.0), (39, 2.4, 30), C_MARBLE, "Marble"))
    for ox in (-16, 16):
        items.append(b.part("CrownObelisk", (ox, base_y + 158.0, cz + 14.0), (3.2, 8.5, 3.2), C_HOTEL_TRIM, "Marble"))
    # Central classical rooftop turret & spire
    items.append(b.cyl_vertical("HotelTurret", (0, base_y + 159.0, cz + 2.0), 6.2, 10.0, C_HOTEL_TRIM, "Marble"))
    items.append(b.cyl_vertical("HotelSpireMast", (0, base_y + 170.0, cz + 2.0), 0.7, 16.0, C_GOLD, "Metal"))
    items.append(
        b.part(
            "HotelSpireBeacon",
            (0, base_y + 178.5, cz + 2.0),
            (2.4, 2.4, 2.4),
            (255, 198, 92),
            "Neon",
            shape=SHAPE_BALL,
            children=[b.point_light((255, 206, 128), brightness=2.2, light_range=60.0, shadows=False)],
        )
    )

    # Rooftop Illuminated Sign Board ("ГОТЕЛЬ «УКРАЇНА»") facing Maidan (+Z)
    items.append(
        b.part(
            "HotelUkraineSignBoard",
            (0, base_y + 135.5, cz + 23.8),
            (54, 7.6, 1.0),
            (26, 32, 46),
            "Metal",
            children=[b.point_light((255, 218, 122), brightness=1.8, light_range=55.0, shadows=False)],
        )
    )

    return b.model("HotelUkraine", items)


# ---------------------------------------------------------------------------
# 4. Adjacent Buildings: Kyiv Conservatory, Trade Unions (+ Clock Tower), Main Post Office
# ---------------------------------------------------------------------------
def build_adjacent_buildings(b: RbxBuilder, rng: random.Random) -> str:
    folder_items: List[str] = []

    # --- A. Kyiv Conservatory / National Music Academy (West side, X = -124, Z = +12) ---
    cons: List[str] = []
    cx, cz = -126.0, 12.0
    cons.append(b.part("ConservatoryBody", (cx, 24.0, cz), (44, 48, 86), C_CONSERVATORY, "Sandstone"))
    cons.append(b.part("ConservatoryCornice", (cx + 1.0, 49.0, cz), (47, 2.6, 90), C_MARBLE_WARM, "Marble"))
    cons.append(b.part("ConservatoryParapet", (cx + 0.5, 52.2, cz), (45, 3.8, 87), C_CONSERVATORY, "Limestone"))
    # Iconic curved neoclassical corner rotunda facing NE toward the square
    cons.append(b.cyl_vertical("ConservatoryRotunda", (cx + 18.0, 26.0, cz + 38.0), 17.5, 52.0, C_CONSERVATORY, "Sandstone"))
    cons.append(b.cyl_vertical("RotundaDome", (cx + 18.0, 54.0, cz + 38.0), 14.5, 5.5, (112, 126, 118), "Metal"))
    # Grand Corinthian portico columns facing Maidan (+X)
    for col_z in range(-22, 34, 9):
        cons.append(b.cyl_vertical("ConsColumn", (cx + 24.5, 22.0, cz + col_z), 1.3, 40.0, C_MARBLE, "Marble"))
    cons.append(b.part("ConsPorticoCap", (cx + 24.5, 43.5, cz + 5.0), (6.5, 3.2, 62.0), C_MARBLE_WARM, "Marble"))
    # Tall glowing concert-hall windows
    for f_y in (14.0, 31.0):
        for wz in range(-26, 36, 10):
            lit = rng.random() < 0.65
            cons.append(b.part("ConsWindow", (cx + 22.2, f_y, cz + wz), (0.5, 10.5, 4.6), C_WIN_LIT_WARM if lit else C_GLASS_DARK, "Neon" if lit else "Glass"))
    cons.append(b.part("ConservatorySign", (cx + 27.9, 43.5, cz + 5.0), (0.6, 3.0, 46.0), (52, 42, 34), "Metal"))
    folder_items.append(b.model("KyivConservatory", cons))

    # --- B. Trade Unions Building + Iconic Clock Tower (NE across Khreshchatyk, X=+52, Z=+164) ---
    tu: List[str] = []
    tx, tz = 54.0, 166.0
    # Ground floor recessed dark-glass arcade
    tu.append(b.part("TradeUnionsGround", (tx, 7.0, tz + 2.0), (104, 14, 40), C_GLASS_DARK, "Glass"))
    for px in range(6, 106, 12):
        tu.append(b.part("TradeArcadePillar", (px, 7.0, tz - 19.5), (2.2, 14, 2.2), C_TRADE_WHITE, "Concrete"))
    # Main crisp white modernist 7-story block
    tu.append(b.part("TradeUnionsMain", (tx, 41.0, tz), (108, 56, 46), C_TRADE_WHITE, "Concrete"))
    tu.append(b.part("TradeUnionsRoof", (tx, 70.0, tz), (110, 2.4, 48), C_TRADE_RIB, "Concrete"))
    # Horizontal ribbon windows (with warm lit offices)
    for floor in range(6):
        fy = 19.0 + floor * 8.4
        tu.append(b.part("TradeRibbonGlass", (tx, fy, tz - 23.1), (102, 4.2, 0.4), C_GLASS_DARK, "Glass"))
        for wx in range(8, 102, 10):
            if rng.random() < 0.55:
                tu.append(b.part("TradeLitRoom", (wx, fy, tz - 23.3), (7.6, 3.6, 0.35), rng.choice([C_WIN_LIT_WARM, C_WIN_LIT_COOL]), "Neon", can_collide=False))
    # Signature vertical white concrete fins across the Trade Unions facade
    for fx in range(2, 108, 6):
        tu.append(b.part("TradeFin", (fx, 41.0, tz - 23.6), (0.9, 56, 1.4), C_TRADE_WHITE, "Concrete"))

    # Iconic Trade Unions Corner Clock Tower (X = +10, Z = +139, height = 94)
    clk_x, clk_z = 8.0, 139.0
    tu.append(b.part("ClockTowerShaft", (clk_x, 46.0, clk_z), (14, 92, 14), C_TRADE_WHITE, "Concrete"))
    tu.append(b.part("ClockTowerCrown", (clk_x, 93.0, clk_z), (15.5, 2.2, 15.5), C_TRADE_RIB, "Concrete"))
    # 4-sided glowing digital clock box at top (tagged for live clock SurfaceGui)
    tu.append(
        b.part(
            "TradeUnionsClockFace",
            (clk_x, 82.0, clk_z),
            (14.8, 13.5, 14.8),
            (14, 18, 28),
            "SmoothPlastic",
            children=[b.point_light((255, 210, 82), brightness=2.0, light_range=48.0, shadows=False)],
        )
    )
    folder_items.append(b.model("TradeUnionsBuilding", tu))

    # --- C. Main Post Office / Holovposhtamt (NW across Khreshchatyk, X = -112, Z = +166) ---
    po: List[str] = []
    px, pz = -112.0, 166.0
    po.append(b.part("PostOfficeBody", (px, 28.0, pz), (96, 56, 46), C_POST_OFFICE, "Sandstone"))
    po.append(b.part("PostOfficeCornice", (px, 57.2, pz), (100, 3.0, 49), C_MARBLE_WARM, "Marble"))
    # Grand classical columns facing Khreshchatyk (-Z)
    for col_x in range(-152, -70, 10):
        po.append(b.cyl_vertical("PostColumn", (col_x, 26.0, pz - 24.5), 1.35, 48.0, C_MARBLE_WARM, "Marble"))
    po.append(b.part("PostPorticoRoof", (px, 51.0, pz - 24.5), (90, 3.2, 6.5), C_MARBLE_WARM, "Marble"))
    for floor in range(4):
        fy = 12.0 + floor * 10.5
        for wx in range(-150, -72, 11):
            lit = rng.random() < 0.5
            po.append(b.part("PostWindow", (wx, fy, pz - 23.1), (4.6, 6.2, 0.4), C_WIN_LIT_WARM if lit else C_GLASS_DARK, "Neon" if lit else "Glass"))
    po.append(b.part("PostOfficeSign", (px, 51.0, pz - 28.0), (42, 3.0, 0.6), (36, 46, 72), "Metal"))
    folder_items.append(b.model("MainPostOffice", po))

    # --- D. Khreshchatyk Boulevard Background Context Facades (framing E & W skyline) ---
    bg: List[str] = []
    for bx, bz, bw, bh, bcol in [
        (-210, 166, 72, 62, (200, 182, 158)),
        (188, 168, 76, 60, (214, 198, 174)),
        (178, 12, 54, 52, (204, 188, 166)),
        (-196, -54, 60, 56, (194, 180, 162)),
        (172, -58, 60, 56, (194, 180, 162)),
    ]:
        bg.append(b.part("KyivContextBlock", (bx, bh / 2.0, bz), (bw, bh, 42), bcol, "Limestone"))
        bg.append(b.part("KyivContextCornice", (bx, bh + 1.0, bz), (bw + 2.5, 2.2, 44), C_MARBLE_WARM, "Marble"))
        # Soft lit window rows
        for fy in range(12, bh - 6, 12):
            bg.append(b.part("BgWinStrip", (bx, fy, bz - 21.1 if bz > 80 else bz + 21.1), (bw - 10, 4.0, 0.4), C_WIN_LIT_SOFT, "Neon", transparency=0.45, can_collide=False))
    folder_items.append(b.model("KhreshchatykSkyline", bg))

    return b.folder("AdjacentBuildings", folder_items)


# ---------------------------------------------------------------------------
# 5. Bus Station, Metro Entrance, Coffee Kiosk & 2 Kyiv City Buses
# ---------------------------------------------------------------------------
def build_kyiv_bus(
    b: RbxBuilder,
    name: str,
    pos: Tuple[float, float, float],
    body_color: Tuple[int, int, int],
    stripe_color: Tuple[int, int, int],
    facing_west: bool = True,
    with_dest_tags: bool = False,
) -> str:
    """Build a detailed Ukrainian Kyivpastrans city bus aligned along X."""
    parts: List[str] = []
    bx, by, bz = pos
    length = 28.0
    width = 8.4
    height = 8.8
    dir_x = -1.0 if facing_west else 1.0

    # Lower chassis & main body
    parts.append(b.part("BusChassis", (bx, by + 2.1, bz), (length, 1.4, width - 0.6), (36, 38, 44), "Metal"))
    parts.append(b.part("BusLowerBody", (bx, by + 4.0, bz), (length, 3.0, width), body_color, "SmoothPlastic", reflectance=0.15))
    # Signature blue/yellow side accent stripe
    parts.append(b.part("BusStripe", (bx, by + 3.2, bz), (length + 0.1, 0.75, width + 0.12), stripe_color, "SmoothPlastic"))
    # Upper window cabin & roof
    parts.append(b.part("BusGlassBand", (bx, by + 7.2, bz), (length - 0.4, 3.4, width - 0.2), C_GLASS_DARK, "Glass", transparency=0.35, reflectance=0.3))
    parts.append(b.part("BusRoof", (bx, by + 9.4, bz), (length, 1.1, width), body_color, "SmoothPlastic"))
    parts.append(b.part("BusRoofSnow", (bx, by + 10.05, bz), (length - 1.5, 0.3, width - 1.2), C_SNOW, "Snow"))
    # Roof HVAC unit
    parts.append(b.part("BusHVAC", (bx + 1.5, by + 10.5, bz), (7.5, 1.0, 4.6), (225, 228, 232), "Metal"))

    # Window pillars
    for px_off in (-11.0, -5.5, 0.0, 5.5, 11.0):
        parts.append(b.part("BusPillar", (bx + px_off, by + 7.2, bz), (0.6, 3.5, width + 0.06), (32, 36, 42), "Metal"))

    # Warm illuminated passenger cabin interior + seat rows
    parts.append(
        b.part(
            "BusCabinLight",
            (bx, by + 8.6, bz),
            (length - 5.0, 0.3, 1.2),
            (255, 232, 182),
            "Neon",
            can_collide=False,
            children=[b.point_light((255, 224, 168), brightness=1.4, light_range=22.0, shadows=False)],
        )
    )
    for sx_off in (-8.5, -4.0, 0.5, 5.0, 9.0):
        for sz_off in (-2.5, 2.5):
            parts.append(b.part("BusSeat", (bx + sx_off, by + 4.4, bz + sz_off), (1.8, 2.2, 2.0), (54, 72, 112), "Fabric"))

    # Headlights (front) & Taillights (rear)
    front_x = bx + dir_x * (length / 2.0 + 0.05)
    rear_x = bx - dir_x * (length / 2.0 + 0.05)
    for lz_off in (-2.9, 2.9):
        parts.append(
            b.part(
                "BusHeadlight",
                (front_x, by + 3.4, bz + lz_off),
                (0.3, 0.9, 1.4),
                (255, 246, 210),
                "Neon",
                children=[
                    b.spot_light(
                        (255, 240, 200),
                        brightness=2.6,
                        light_range=48.0,
                        angle=55.0,
                        face=3 if facing_west else 0,
                        shadows=False,
                    )
                ] if lz_off > 0 else None,
            )
        )
        parts.append(b.part("BusTaillight", (rear_x, by + 3.6, bz + lz_off), (0.3, 1.1, 1.2), (235, 38, 38), "Neon"))

    # Front & Side amber LED destination boards
    dest_front_name = "BusDestFront" if with_dest_tags else "BusLedFront"
    dest_side_name = "BusDestSide" if with_dest_tags else "BusLedSide"
    parts.append(b.part(dest_front_name, (front_x, by + 8.5, bz), (0.35, 1.2, 5.6), (16, 18, 22), "SmoothPlastic"))
    parts.append(b.part(dest_side_name, (bx - 2.0, by + 8.5, bz - width / 2.0 - 0.1), (8.2, 1.1, 0.25), (16, 18, 22), "SmoothPlastic"))

    # 4 Wheels (cylinders with axle along Z)
    for wx_off in (-8.5, 8.5):
        for wz_off in (-width / 2.0 + 0.2, width / 2.0 - 0.2):
            parts.append(b.cyl_axis_z("BusTire", (bx + wx_off, by + 1.75, bz + wz_off), 1.75, 1.2, (24, 24, 28), "SmoothPlastic"))
            parts.append(b.cyl_axis_z("BusRim", (bx + wx_off, by + 1.75, bz + wz_off + (0.2 if wz_off > 0 else -0.2)), 0.95, 1.1, (192, 198, 206), "Metal"))

    return b.model(name, parts)


def build_bus_station_and_transit(b: RbxBuilder) -> str:
    items: List[str] = []
    sx, sz = 122.0, 128.5  # North sidewalk of Khreshchatyk

    # --- Modern Kyiv Glass & Steel Bus Stop Pavilion ---
    shelter: List[str] = []
    # Raised platform bay
    shelter.append(b.part("BusPlatform", (sx, 0.2, sz), (36, 0.6, 11), C_GRANITE_LIGHT, "Granite"))
    # Steel support columns
    for px in (sx - 15, sx - 5, sx + 5, sx + 15):
        shelter.append(b.part("ShelterPost", (px, 5.0, sz + 3.8), (0.6, 9.6, 0.6), C_LAMP_IRON, "Metal"))
    # Cantilevered glass/steel canopy roof + snow dusting
    shelter.append(b.part("ShelterCanopy", (sx, 10.0, sz + 0.4), (34, 0.7, 9.2), (54, 64, 78), "Metal"))
    shelter.append(b.part("ShelterCanopySnow", (sx, 10.5, sz + 0.4), (33.5, 0.3, 8.8), C_SNOW, "Snow"))
    # Back & side tempered glass windscreens
    shelter.append(b.part("ShelterBackGlass", (sx, 5.0, sz + 4.0), (31, 8.6, 0.35), (145, 185, 215), "Glass", transparency=0.45))
    for side_x in (sx - 15.5, sx + 15.5):
        shelter.append(b.part("ShelterSideGlass", (side_x, 5.0, sz + 1.0), (0.35, 8.6, 6.2), (145, 185, 215), "Glass", transparency=0.45))
    # Glowing overhead station header sign ("АВТОБУСНА ЗУПИНКА • МАЙДАН НЕЗАЛЕЖНОСТІ")
    shelter.append(
        b.part(
            "BusStationSign",
            (sx, 11.2, sz - 3.9),
            (28, 2.2, 0.5),
            C_UA_BLUE,
            "SmoothPlastic",
            children=[b.point_light((235, 242, 255), brightness=1.9, light_range=36.0, shadows=True)],
        )
    )
    # Illuminated route timetable display box
    shelter.append(
        b.part(
            "BusTimetableBoard",
            (sx + 10.5, 5.2, sz + 3.2),
            (6.8, 5.4, 0.45),
            (236, 242, 248),
            "Neon",
            transparency=0.1,
        )
    )
    # Timber waiting benches
    for bx_off in (-8.5, 1.5):
        shelter.append(b.part("BenchSeat", (sx + bx_off, 1.8, sz + 2.2), (7.0, 0.45, 2.0), (142, 96, 58), "WoodPlanks"))
        shelter.append(b.part("BenchBack", (sx + bx_off, 3.0, sz + 3.0), (7.0, 1.4, 0.35), (142, 96, 58), "WoodPlanks"))
        for lx_off in (-2.8, 2.8):
            shelter.append(b.part("BenchLeg", (sx + bx_off + lx_off, 0.9, sz + 2.2), (0.4, 1.6, 1.8), C_LAMP_IRON, "Metal"))
    items.append(b.model("MaidanBusStation", shelter))

    # --- Kyiv Coffee & Hot Pastry Kiosk next to Bus Station ---
    kx, kz = 148.0, 134.0
    kiosk = [
        b.part("KioskBody", (kx, 4.8, kz), (12, 9.6, 8.5), (62, 42, 32), "WoodPlanks"),
        b.part("KioskRoof", (kx, 10.0, kz), (13.4, 0.9, 9.8), C_LAMP_IRON, "Metal"),
        b.part("KioskRoofSnow", (kx, 10.6, kz), (13.0, 0.35, 9.4), C_SNOW, "Snow"),
        b.part(
            "KioskWindow",
            (kx, 5.4, kz - 4.3),
            (8.6, 4.2, 0.35),
            (255, 214, 136),
            "Neon",
            transparency=0.15,
            children=[b.point_light((255, 206, 132), brightness=1.6, light_range=26.0, shadows=False)],
        ),
        b.part("KioskCounter", (kx, 3.1, kz - 4.8), (9.0, 0.45, 1.4), (168, 128, 86), "Wood"),
        b.part("CoffeeKioskSign", (kx, 8.6, kz - 4.4), (11.2, 1.8, 0.4), (48, 30, 22), "SmoothPlastic"),
    ]
    items.append(b.model("KyivCoffeeKiosk", kiosk))

    # --- Maidan Nezalezhnosti Metro Entrance Pavilion + Iconic "M" Pylon ---
    mx, mz = 92.0, 132.0
    metro = [
        b.part("MetroBaseWallL", (mx - 6.0, 2.4, mz), (1.2, 4.8, 12.0), C_GRANITE_DARK, "Granite"),
        b.part("MetroBaseWallR", (mx + 6.0, 2.4, mz), (1.2, 4.8, 12.0), C_GRANITE_DARK, "Granite"),
        b.part("MetroCanopy", (mx, 9.5, mz), (14.5, 0.8, 13.5), (36, 74, 56), "Metal"),
        b.part("MetroGlassSides", (mx, 6.2, mz + 5.8), (12.0, 6.2, 0.35), (145, 195, 185), "Glass", transparency=0.4),
        b.part(
            "MetroSignBoard",
            (mx, 10.8, mz - 6.6),
            (13.8, 2.2, 0.5),
            (18, 92, 54),
            "SmoothPlastic",
            children=[b.point_light((120, 255, 175), brightness=1.4, light_range=28.0, shadows=False)],
        ),
        # Iconic glowing green "M" pylon
        b.part("MetroPylonPole", (mx - 8.5, 6.5, mz - 5.5), (0.8, 13.0, 0.8), C_LAMP_IRON, "Metal"),
        b.part("MetroML", (mx - 9.7, 14.5, mz - 5.5), (0.55, 3.6, 0.55), (32, 214, 112), "Neon"),
        b.part("MetroMR", (mx - 7.3, 14.5, mz - 5.5), (0.55, 3.6, 0.55), (32, 214, 112), "Neon"),
        b.part("MetroMDiagL", (mx - 9.1, 15.0, mz - 5.5), (0.5, 2.2, 0.5), (32, 214, 112), "Neon", rot=rot_matrix_euler_xyz(0, 0, -0.55)),
        b.part("MetroMDiagR", (mx - 7.9, 15.0, mz - 5.5), (0.5, 2.2, 0.5), (32, 214, 112), "Neon", rot=rot_matrix_euler_xyz(0, 0, 0.55)),
    ]
    items.append(b.model("MetroEntranceMaidan", metro))

    # --- Two Kyiv City Buses ---
    # 1. Yellow Kyivpastrans Route 24 bus stopped right at the Maidan Bus Station
    items.append(
        build_kyiv_bus(
            b,
            name="KyivBus_Route24",
            pos=(122.0, 0.0, 114.5),
            body_color=C_BUS_YELLOW,
            stripe_color=C_BUS_BLUE,
            facing_west=True,
            with_dest_tags=True,
        )
    )
    # 2. Blue-and-yellow Kyiv city bus cruising eastbound along Khreshchatyk
    items.append(
        build_kyiv_bus(
            b,
            name="KyivBus_Khreshchatyk",
            pos=(-58.0, 0.0, 86.0),
            body_color=C_BUS_BLUE,
            stripe_color=C_UA_YELLOW,
            facing_west=False,
            with_dest_tags=False,
        )
    )

    return b.folder("BusStationAndTransit", items)


# ---------------------------------------------------------------------------
# 6. Peaceful Civic Stage, Warming / Hot Tea Tents & Ukrainian Flagpoles
# ---------------------------------------------------------------------------
def build_civic_gathering_props(b: RbxBuilder) -> str:
    items: List[str] = []

    # --- Main Civic Stage on the Plaza (X = -18, Z = +24, facing +Z toward Khreshchatyk crowd) ---
    sx, sz = -18.0, 24.0
    stage = [
        b.part("StageDeck", (sx, 2.0, sz), (28, 4.0, 16), (44, 48, 56), "WoodPlanks"),
        b.part("StageSkirtBlue", (sx, 1.0, sz + 8.1), (28, 2.0, 0.3), C_UA_BLUE, "Fabric"),
        b.part("StageSkirtYellow", (sx, 3.0, sz + 8.1), (28, 2.0, 0.3), C_UA_YELLOW, "Fabric"),
        # Back truss towers & canopy
        b.part("TrussFL", (sx - 13.0, 10.5, sz + 6.5), (1.2, 17.0, 1.2), (165, 170, 178), "Metal"),
        b.part("TrussFR", (sx + 13.0, 10.5, sz + 6.5), (1.2, 17.0, 1.2), (165, 170, 178), "Metal"),
        b.part("TrussBL", (sx - 13.0, 10.5, sz - 6.5), (1.2, 17.0, 1.2), (165, 170, 178), "Metal"),
        b.part("TrussBR", (sx + 13.0, 10.5, sz - 6.5), (1.2, 17.0, 1.2), (165, 170, 178), "Metal"),
        b.part("StageRoof", (sx, 19.4, sz), (30, 1.2, 17.5), (34, 42, 58), "Metal"),
        b.part("StageRoofSnow", (sx, 20.1, sz), (29.4, 0.3, 17.0), C_SNOW, "Snow"),
        # Glowing Ukrainian Civic Stage Backdrop ("МАЙДАН НЕЗАЛЕЖНОСТІ • КИЇВ")
        b.part(
            "StageBannerMain",
            (sx, 11.4, sz - 6.0),
            (24.5, 13.5, 0.6),
            C_UA_BLUE,
            "SmoothPlastic",
            children=[b.point_light((155, 200, 255), brightness=2.2, light_range=55.0, shadows=True)],
        ),
        # Podium & Speakers
        b.part("StagePodium", (sx, 5.8, sz + 4.8), (2.4, 3.6, 1.6), (34, 46, 72), "SmoothPlastic"),
        b.part("SpeakerL", (sx - 11.5, 6.2, sz + 5.5), (3.0, 4.4, 2.6), (26, 28, 32), "Metal"),
        b.part("SpeakerR", (sx + 11.5, 6.2, sz + 5.5), (3.0, 4.4, 2.6), (26, 28, 32), "Metal"),
        # Overhead warm stage spotlights
        b.part(
            "StageLightBar",
            (sx, 18.4, sz + 6.2),
            (22, 0.5, 0.6),
            (255, 224, 152),
            "Neon",
            children=[b.spot_light((255, 226, 168), brightness=3.2, light_range=55.0, angle=75.0, face=4, shadows=True)],
        ),
    ]
    items.append(b.model("MaidanCivicStage", stage))

    # --- Peaceful Winter Warming & Hot Tea Tents ---
    tent_specs = [
        # (x, z, color, yaw, is_tea_tent)
        (68.0, 42.0, (24, 82, 162), -0.25, True),
        (84.0, 26.0, (216, 220, 226), -0.4, False),
        (80.0, 56.0, (68, 86, 62), 0.15, False),
        (-74.0, 46.0, (24, 82, 162), 0.3, True),
        (-80.0, 26.0, (218, 222, 228), 0.2, False),
    ]
    for ti, (tx, tz, tcol, tyaw, is_tea) in enumerate(tent_specs):
        rot = rot_matrix_euler_xyz(0.0, tyaw, 0.0)
        t_parts = [
            b.part("TentBody", (tx, 3.8, tz), (12.0, 7.6, 9.0), tcol, "Fabric", rot=rot),
            b.part("TentRoofL", (tx, 9.2, tz), (12.6, 2.8, 9.6), C_SNOW, "Snow", rot=rot),
            # Warm glowing doorway
            b.part(
                "TentLanternGlow",
                (tx, 3.4, tz - 4.6 if tyaw <= 0 else tz + 4.6),
                (3.6, 5.8, 0.35),
                (255, 206, 128),
                "Neon",
                transparency=0.2,
                rot=rot,
                children=[b.point_light((255, 198, 122), brightness=1.4, light_range=26.0, shadows=False)],
            ),
        ]
        if is_tea:
            t_parts.append(b.part("TeaTentSign", (tx, 7.8, tz - 4.8), (10.2, 1.5, 0.35), C_UA_YELLOW, "SmoothPlastic"))
            # Hot tea folding table & thermoses out front
            t_parts.append(b.part("TeaTable", (tx, 1.6, tz - 7.5), (6.5, 3.2, 2.4), (166, 128, 88), "WoodPlanks"))
            for th_dx in (-2.0, 0.0, 2.0):
                t_parts.append(b.cyl_vertical("Thermos", (tx + th_dx, 3.8, tz - 7.5), 0.35, 1.2, (198, 204, 212), "Metal"))
        items.append(b.model(f"WinterCivicTent_{ti + 1}", t_parts))

    # --- Tall Ceremonial Ukrainian Flagpoles flanking the Square ---
    flagpoles = [(-32, 0, -14), (32, 0, -14), (-36, 0, 56), (36, 0, 56)]
    for fi, (fx, fy, fz) in enumerate(flagpoles):
        fp = [
            b.cyl_vertical("FlagpoleMast", (fx, fy + 16.0, fz), 0.28, 32.0, (206, 210, 216), "Metal"),
            b.part("FlagpoleFinial", (fx, fy + 32.4, fz), (0.9, 0.9, 0.9), C_GOLD, "Metal", shape=SHAPE_BALL),
            b.part("PlazaFlagTop", (fx + 4.2, fy + 29.8, fz), (8.2, 2.4, 0.16), C_UA_BLUE, "Fabric", can_collide=False),
            b.part("PlazaFlagBottom", (fx + 4.2, fy + 27.4, fz), (8.2, 2.4, 0.16), C_UA_YELLOW, "Fabric", can_collide=False),
        ]
        items.append(b.model(f"UkrainianFlagpole_{fi + 1}", fp))

    return b.folder("CivicGatheringProps", items)


# ---------------------------------------------------------------------------
# 7. Crowd of Ukrainians Crowding the Square (~120 Stylized Winter Citizens)
# ---------------------------------------------------------------------------
def build_crowd(b: RbxBuilder, rng: random.Random) -> str:
    npcs: List[str] = []

    coat_colors = [
        (34, 46, 68),   # Navy parka
        (46, 50, 56),   # Charcoal wool coat
        (114, 42, 46),  # Burgundy winter jacket
        (44, 72, 56),   # Forest green coat
        (148, 118, 86), # Camel trench coat
        (82, 62, 52),   # Espresso brown parka
        (0, 87, 183),   # Ukrainian blue puffer
        (196, 188, 174),# Winter cream coat
        (68, 56, 86),   # Plum winter jacket
        (38, 66, 94),   # Slate blue coat
    ]
    scarf_colors = [
        C_UA_YELLOW, C_UA_BLUE, (186, 46, 52), (222, 218, 210), (48, 96, 72), (218, 148, 46),
    ]
    hat_colors = [
        (34, 38, 46), (132, 42, 46), C_UA_BLUE, C_UA_YELLOW, (84, 76, 68), (210, 206, 198), (44, 68, 54),
    ]
    skin_tones = [
        (242, 208, 182), (235, 196, 168), (246, 216, 192), (224, 184, 156),
    ]
    pant_colors = [
        (36, 42, 54), (48, 50, 56), (56, 68, 88), (44, 38, 36),
    ]

    placard_counter = 0

    def add_citizen(
        idx: int,
        x: float,
        y: float,
        z: float,
        yaw: float,
        has_flag: bool = False,
        has_placard: bool = False,
        interactive: bool = False,
    ) -> None:
        nonlocal placard_counter
        rot = rot_matrix_euler_xyz(0.0, yaw, 0.0)
        sin_y, cos_y = math.sin(yaw), math.cos(yaw)

        def local_to_world(lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
            # R_y(yaw) * (lx, ly, lz)
            wx = x + lx * cos_y + lz * sin_y
            wy = y + ly
            wz = z - lx * sin_y + lz * cos_y
            return (wx, wy, wz)

        coat = rng.choice(coat_colors)
        scarf = rng.choice(scarf_colors)
        hat = rng.choice(hat_colors)
        skin = rng.choice(skin_tones)
        pants = rng.choice(pant_colors)
        scale = rng.uniform(0.94, 1.07)

        parts: List[str] = [
            # Legs & winter boots
            b.part("LeftLeg", local_to_world(-0.55 * scale, 1.15 * scale, 0), (0.85 * scale, 2.3 * scale, 0.9 * scale), pants, "Fabric", rot=rot),
            b.part("RightLeg", local_to_world(0.55 * scale, 1.15 * scale, 0), (0.85 * scale, 2.3 * scale, 0.9 * scale), pants, "Fabric", rot=rot),
            # Winter coat torso
            b.part("Torso", local_to_world(0, 3.35 * scale, 0), (2.15 * scale, 2.35 * scale, 1.15 * scale), coat, "Fabric", rot=rot),
            # Warm winter scarf
            b.part("Scarf", local_to_world(0, 4.55 * scale, 0), (1.75 * scale, 0.45 * scale, 1.25 * scale), scarf, "Fabric", rot=rot, can_collide=False),
            # Head & winter knit beanie
            b.part("Head", local_to_world(0, 5.35 * scale, 0), (1.25 * scale, 1.25 * scale, 1.25 * scale), skin, "SmoothPlastic", rot=rot, shape=SHAPE_BALL, can_collide=False),
            b.part("Beanie", local_to_world(0, 5.85 * scale, 0), (1.32 * scale, 0.65 * scale, 1.32 * scale), hat, "Fabric", rot=rot, shape=SHAPE_BALL, can_collide=False),
            # Left arm
            b.part("LeftArm", local_to_world(-1.45 * scale, 3.3 * scale, 0), (0.72 * scale, 2.15 * scale, 0.8 * scale), coat, "Fabric", rot=rot, can_collide=False),
        ]

        # Right arm (raised slightly if holding a Ukrainian flag or peaceful placard)
        if has_flag or has_placard:
            arm_rot = rot_matrix_euler_xyz(-0.75, yaw, 0.0)
            parts.append(b.part("RightArm", local_to_world(1.45 * scale, 4.15 * scale, -0.55 * scale), (0.72 * scale, 2.1 * scale, 0.8 * scale), coat, "Fabric", rot=arm_rot, can_collide=False))
        else:
            parts.append(b.part("RightArm", local_to_world(1.45 * scale, 3.3 * scale, 0), (0.72 * scale, 2.15 * scale, 0.8 * scale), coat, "Fabric", rot=rot, can_collide=False))

        if has_flag:
            pole_pos = local_to_world(1.55 * scale, 6.8 * scale, -1.1 * scale)
            parts.append(b.cyl_vertical("FlagPole", pole_pos, 0.09, 6.6 * scale, (190, 172, 146), "Wood", can_collide=False))
            parts.append(b.part("FlagTop", local_to_world(1.55 * scale + 1.9, 9.2 * scale, -1.1 * scale), (3.8, 1.15, 0.1), C_UA_BLUE, "Fabric", rot=rot, can_collide=False))
            parts.append(b.part("FlagBottom", local_to_world(1.55 * scale + 1.9, 8.05 * scale, -1.1 * scale), (3.8, 1.15, 0.1), C_UA_YELLOW, "Fabric", rot=rot, can_collide=False))
        elif has_placard:
            placard_counter += 1
            pole_pos = local_to_world(1.45 * scale, 6.2 * scale, -1.0 * scale)
            parts.append(b.cyl_vertical("PlacardStick", pole_pos, 0.09, 5.2 * scale, (180, 162, 134), "Wood", can_collide=False))
            parts.append(b.part(f"Placard_{placard_counter}", local_to_world(1.45 * scale, 8.6 * scale, -1.0 * scale), (3.8, 2.3, 0.18), C_UA_BLUE, "SmoothPlastic", rot=rot, can_collide=False))

        prefix = "InteractiveCitizen" if interactive else "Citizen"
        npcs.append(b.model(f"{prefix}_{idx:03d}", parts))

    cid = 0

    def spawn_cluster(
        count: int,
        cx: float,
        y: float,
        cz: float,
        rx: float,
        rz: float,
        look_at: Optional[Tuple[float, float]] = None,
        flag_prob: float = 0.22,
        placard_prob: float = 0.12,
        interactive_count: int = 0,
    ) -> None:
        nonlocal cid
        placed: List[Tuple[float, float]] = []
        for i in range(count):
            # Try to keep organic personal spacing (min ~3.0 studs apart) and keep spawn pocket clear
            px, pz = cx, cz
            for _ in range(16):
                cand_x = cx + rng.uniform(-rx, rx)
                cand_z = cz + rng.uniform(-rz, rz)
                if (cand_x ** 2 + (cand_z - 58.0) ** 2) < 42.0:
                    continue
                if all((cand_x - ox) ** 2 + (cand_z - oz) ** 2 > 8.5 for ox, oz in placed):
                    px, pz = cand_x, cand_z
                    break
            placed.append((px, pz))

            if look_at is not None:
                dx = look_at[0] - px
                dz = look_at[1] - pz
                yaw = math.atan2(-dx, -dz) + rng.uniform(-0.35, 0.35)
            else:
                yaw = rng.uniform(0, math.pi * 2)

            cid += 1
            r = rng.random()
            has_flag = r < flag_prob
            has_placard = (not has_flag) and (r < flag_prob + placard_prob)
            add_citizen(cid, px, y, pz, yaw, has_flag=has_flag, has_placard=has_placard, interactive=(i < interactive_count))

    # 1. Dense, energetic crowd in front of the Civic Stage (looking toward stage at X=-18, Z=24)
    spawn_cluster(44, cx=-14.0, y=0.0, cz=50.0, rx=34.0, rz=16.0, look_at=(-18.0, 24.0), flag_prob=0.28, placard_prob=0.16, interactive_count=3)

    # 2. Crowd gathered around the base of the Independence Spire
    spawn_cluster(26, cx=12.0, y=0.0, cz=8.0, rx=30.0, rz=16.0, look_at=(0.0, -18.0), flag_prob=0.26, placard_prob=0.12, interactive_count=2)

    # 3. Citizens near the Hot Tea / Warming Tents (East & West plaza)
    spawn_cluster(14, cx=64.0, y=0.0, cz=38.0, rx=16.0, rz=14.0, look_at=(68.0, 42.0), flag_prob=0.15, placard_prob=0.08, interactive_count=2)
    spawn_cluster(10, cx=-74.0, y=0.0, cz=32.0, rx=14.0, rz=14.0, look_at=(-18.0, 24.0), flag_prob=0.18, placard_prob=0.10, interactive_count=1)

    # 4. Commuters & citizens waiting at the Maidan Bus Station & Metro entrance
    spawn_cluster(14, cx=116.0, y=0.0, cz=124.5, rx=18.0, rz=4.5, look_at=(122.0, 114.0), flag_prob=0.12, placard_prob=0.0, interactive_count=2)

    # 5. Pedestrians strolling along Khreshchatyk North Sidewalk by Trade Unions Building
    spawn_cluster(10, cx=24.0, y=0.0, cz=129.0, rx=32.0, rz=4.0, look_at=(0.0, 20.0), flag_prob=0.20, placard_prob=0.10, interactive_count=1)

    # 6. Visitors admiring the view from the Hotel Ukraine hillside terrace (Y = 38)
    spawn_cluster(8, cx=0.0, y=38.0, cz=-96.0, rx=32.0, rz=4.5, look_at=(0.0, 10.0), flag_prob=0.25, placard_prob=0.0, interactive_count=1)

    return b.folder("Crowd", npcs)


# ---------------------------------------------------------------------------
# Assemble Complete .rbxlx Place Document
# ---------------------------------------------------------------------------
def build_place_xml(root_dir: Path) -> Tuple[str, int, int]:
    b = RbxBuilder()
    rng = random.Random(201402)  # Deterministic crisp layout

    server_src = (root_dir / "src/ServerScriptService/MaidanRuntime.server.lua").read_text(encoding="utf-8")
    client_src = (root_dir / "src/StarterPlayer/StarterPlayerScripts/MaidanHUD.client.lua").read_text(encoding="utf-8")

    # Initial Studio Camera angled for an iconic postcard view on first open!
    # Positioned overlooking Khreshchatyk looking South-Southwest toward the Independence Spire,
    # Civic Stage, Crowd, Conservatory, and Hotel Ukraine towering on the hill behind!
    cam_pos = (62.0, 48.0, 108.0)
    cam_target = (-4.0, 32.0, -40.0)
    # Build orthonormal LookAt rotation matrix (Roblox camera looks down -Z)
    fx, fy, fz = cam_target[0] - cam_pos[0], cam_target[1] - cam_pos[1], cam_target[2] - cam_pos[2]
    flen = math.sqrt(fx * fx + fy * fy + fz * fz)
    zx, zy, zz = -fx / flen, -fy / flen, -fz / flen  # Back vector (+Z)
    # Right = cross(Up(0,1,0), Z)
    rx, ry, rz = zz, 0.0, -zx
    rlen = math.sqrt(rx * rx + rz * rz)
    rx, ry, rz = rx / rlen, 0.0, rz / rlen
    # True Up = cross(Z, Right)
    ux = zy * rz - zz * ry
    uy = zz * rx - zx * rz
    uz = zx * ry - zy * rx
    cam_rot = (rx, ux, zx, ry, uy, zy, rz, uz, zz)

    cam_ref = b.next_ref()
    camera_item = (
        f'<Item class="Camera" referent="{cam_ref}"><Properties>'
        '<string name="Name">Camera</string>'
        f"{cframe_xml(*cam_pos, cam_rot)}"
        '<float name="FieldOfView">68</float>'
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
            cframe_xml(0.0, 0.6, 58.0),
            '<Vector3 name="size"><X>10</X><Y>1</Y><Z>10</Z></Vector3>',
        ],
    )

    workspace_children = [
        camera_item,
        spawn_loc,
        build_ground_and_plaza(b),
        build_independence_spire(b),
        build_hotel_ukraine(b, rng),
        build_adjacent_buildings(b, rng),
        build_bus_station_and_transit(b),
        build_civic_gathering_props(b),
        build_crowd(b, rng),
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

    # Lighting Service (Future Technology + Winter Blue Hour Atmosphere + Bloom + ColorCorrection)
    lighting_item = b.item(
        "Lighting",
        [
            '<string name="Name">Lighting</string>',
            '<token name="Technology">4</token>',  # Future lighting!
            '<float name="ClockTime">17.35</float>',
            '<float name="Brightness">1.65</float>',
            '<float name="GeographicLatitude">50.45</float>',  # Kyiv latitude!
            '<bool name="GlobalShadows">true</bool>',
            '<float name="EnvironmentDiffuseScale">0.7</float>',
            '<float name="EnvironmentSpecularScale">0.85</float>',
            '<float name="ExposureCompensation">0.2</float>',
            color3_xml("Ambient", 48, 58, 82),
            color3_xml("OutdoorAmbient", 58, 72, 102),
            color3_xml("ColorShift_Top", 95, 130, 195),
            color3_xml("ColorShift_Bottom", 55, 50, 62),
        ],
        [
            b.item(
                "Atmosphere",
                [
                    '<string name="Name">KyivWinterAtmosphere</string>',
                    '<float name="Density">0.34</float>',
                    '<float name="Offset">0.15</float>',
                    '<float name="Glare">0.1</float>',
                    '<float name="Haze">2.2</float>',
                    color3_xml("Color", 130, 158, 205),
                    color3_xml("Decay", 48, 62, 95),
                ],
            ),
            b.item(
                "BloomEffect",
                [
                    '<string name="Name">WinterGlowBloom</string>',
                    '<bool name="Enabled">true</bool>',
                    '<float name="Intensity">0.45</float>',
                    '<float name="Size">28</float>',
                    '<float name="Threshold">1.35</float>',
                ],
            ),
            b.item(
                "ColorCorrectionEffect",
                [
                    '<string name="Name">CinematicGrade</string>',
                    '<bool name="Enabled">true</bool>',
                    '<float name="Brightness">0.02</float>',
                    '<float name="Contrast">0.08</float>',
                    '<float name="Saturation">0.08</float>',
                    color3_xml("TintColor", 252, 250, 255),
                ],
            ),
            b.item(
                "SunRaysEffect",
                [
                    '<string name="Name">WinterSunRays</string>',
                    '<bool name="Enabled">true</bool>',
                    '<float name="Intensity">0.12</float>',
                    '<float name="Spread">0.65</float>',
                ],
            ),
        ],
    )

    replicated_storage = b.item(
        "ReplicatedStorage",
        ['<string name="Name">ReplicatedStorage</string>'],
        [b.folder("MaidanRemotes", [])],
    )

    server_script_service = b.item(
        "ServerScriptService",
        ['<string name="Name">ServerScriptService</string>'],
        [b.script("Script", "MaidanRuntime", server_src)],
    )

    starter_player = b.item(
        "StarterPlayer",
        ['<string name="Name">StarterPlayer</string>'],
        [
            b.item(
                "StarterPlayerScripts",
                ['<string name="Name">StarterPlayerScripts</string>'],
                [b.script("LocalScript", "MaidanHUD", client_src)],
            ),
            b.item("StarterCharacterScripts", ['<string name="Name">StarterCharacterScripts</string>'], []),
        ],
    )

    starter_gui = b.item("StarterGui", ['<string name="Name">StarterGui</string>'], [])

    xml_doc = (
        '<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">'
        "<External>null</External>"
        "<External>nil</External>"
        f"{workspace_item}"
        f"{lighting_item}"
        f"{replicated_storage}"
        f"{server_script_service}"
        f"{starter_player}"
        f"{starter_gui}"
        "</roblox>\n"
    )
    return xml_doc, b.part_count, b.light_count


def main() -> None:
    root_dir = Path(__file__).resolve().parent
    out_path = root_dir / "maidan-kyiv.rbxlx"
    xml_doc, part_count, light_count = build_place_xml(root_dir)
    out_path.write_text(xml_doc, encoding="utf-8")
    size_kb = out_path.stat().st_size / 1024.0
    print(f"Generated {out_path} ({size_kb:.1f} KiB)")
    print(f"  3D Parts: {part_count}")
    print(f"  Lights:   {light_count}")


if __name__ == "__main__":
    main()
