import math
from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER


def build_underground_metro_and_globus(b, rng) -> str:
    """Audited walkable underground Maidan Metro passage & Globus Atrium (agent3_underground)."""
    # --- 1. Open Walkable Metro Stairwell Descent (X=140..152, Z=43.5..68.7, Y=0..-18) ---
    stair_parts = [
        b.part("StairWall_Left", pos=(140.0, -9.5, 56.0), size=(0.6, 19.0, 26.5), color=(210, 206, 198), material="Marble"),
        b.part("StairWall_Right", pos=(152.0, -9.5, 56.0), size=(0.6, 19.0, 26.5), color=(210, 206, 198), material="Marble"),
        b.part("StairWall_Back", pos=(146.0, -9.5, 42.6), size=(12.6, 19.0, 0.6), color=(196, 192, 184), material="Granite"),
        # Lower soffit only over bottom landing so player walks straight down with full headroom
        b.part("StairSoffitLower", pos=(146.0, -5.5, 65.5), size=(12.6, 0.8, 7.0), color=(234, 234, 232), material="SmoothPlastic"),
    ]
    for i in range(24):
        y = -0.375 - (i * 0.75)
        z = 43.8 + (i * 1.05)
        stair_parts.append(b.part(f"StairStep_{i}", pos=(146.0, y, z), size=(11.4, 0.85, 1.15), color=(116, 118, 124), material="Granite"))

    for i in range(0, 25, 3):
        y = 1.0 - (i * 0.75)
        z = 43.8 + (i * 1.05)
        stair_parts.append(b.cyl_y(f"RailPost_L_{i}", pos=(140.7, y, z), radius=0.1, height=2.2, color=(184, 188, 194), material="Metal", can_collide=False))
        stair_parts.append(b.cyl_y(f"RailPost_C_{i}", pos=(146.0, y, z), radius=0.1, height=2.2, color=(184, 188, 194), material="Metal", can_collide=False))
        stair_parts.append(b.cyl_y(f"RailPost_R_{i}", pos=(151.3, y, z), radius=0.1, height=2.2, color=(184, 188, 194), material="Metal", can_collide=False))

    slope_ang = math.atan2(18.0, 25.2)
    rail_len = math.hypot(18.0, 25.2)
    for tag, rx in (("L", 140.7), ("C", 146.0), ("R", 151.3)):
        stair_parts.append(b.part(f"Rail_{tag}", pos=(rx, -7.2, 56.2), size=(0.14, 0.14, rail_len), color=(196, 200, 206), material="Metal", rot=rot_xyz(slope_ang, 0, 0), can_collide=False))

    # --- 2. Underground Pedestrian Concourse / Perekhid (X=8..154, Z=64..80, Y=-18..-5.5) ---
    passage_parts = [
        b.part("PassageFloor", pos=(80.0, -18.2, 72.0), size=(148.0, 0.6, 17.0), color=(174, 168, 160), material="Granite"),
        b.part("PassageCeiling", pos=(80.0, -5.4, 72.0), size=(148.0, 0.6, 17.0), color=(234, 232, 228), material="SmoothPlastic"),
        # North wall leaves stairwell opening at X=140..152!
        b.part("PassageWall_NorthMain", pos=(72.0, -11.8, 63.8), size=(136.0, 12.6, 0.6), color=(226, 220, 208), material="Limestone"),
        b.part("PassageWall_East", pos=(154.0, -11.8, 72.0), size=(0.6, 12.6, 17.0), color=(226, 220, 208), material="Limestone"),
        # South wall stops at X=38 so X=-22..38 opens wide into the Globus Atrium!
        b.part("PassageWall_SouthEast", pos=(96.0, -11.8, 80.2), size=(116.0, 12.6, 0.6), color=(226, 220, 208), material="Limestone"),
        b.part("Base_North", pos=(72.0, -17.3, 64.25), size=(136.0, 1.2, 0.4), color=(58, 60, 66), material="Granite"),
        b.part("Base_South", pos=(96.0, -17.3, 79.75), size=(116.0, 1.2, 0.4), color=(58, 60, 66), material="Granite"),
    ]

    # Ceiling fluorescent strips + active underground PointLights
    for x in range(20, 150, 22):
        passage_parts.append(
            b.part(
                f"NeonStrip_{x}",
                pos=(x, -5.85, 72.0),
                size=(10.0, 0.2, 0.8),
                color=(250, 246, 234),
                material="Neon",
                can_collide=False,
                children=[b.point_light(color=(255, 242, 214), brightness=1.9, light_range=34.0, enabled=True)],
            )
        )

    # Classic Kyiv underground kiosks along passage walls
    for kx in (122, 98, 74, 52):
        passage_parts.append(b.part(f"Kiosk_N_{kx}", pos=(kx, -13.5, 65.2), size=(10.0, 8.6, 2.2), color=(212, 214, 218), material="Glass", transparency=0.35))
        passage_parts.append(b.part(f"KioskFrame_N_{kx}", pos=(kx, -17.0, 65.2), size=(10.4, 2.0, 2.4), color=(52, 62, 76), material="Metal"))
        passage_parts.append(b.part(f"Kiosk_S_{kx}", pos=(kx, -13.5, 78.8), size=(10.0, 8.6, 2.2), color=(212, 214, 218), material="Glass", transparency=0.35))
        passage_parts.append(b.part(f"KioskFrame_S_{kx}", pos=(kx, -17.0, 78.8), size=(10.4, 2.0, 2.4), color=(52, 62, 76), material="Metal"))

    # Hanging directional Kyiv Metro & Globus signs (spanning across the passage facing walkers)
    passage_parts.append(b.part("UndergroundSign_Main", pos=(112.0, -8.2, 72.0), size=(10.5, 2.0, 0.3), color=(16, 70, 146), material="SmoothPlastic", rot=rot_xyz(0, math.pi / 2.0, 0), can_collide=False))
    passage_parts.append(b.part("UndergroundSign_Metro", pos=(146.0, -8.2, 69.0), size=(9.5, 2.0, 0.3), color=(20, 96, 56), material="SmoothPlastic", can_collide=False))

    # East Metro Vestibule Turnstiles & Sign
    passage_parts.append(b.part("MetroHallSign", pos=(146.0, -8.2, 79.4), size=(11.0, 2.2, 0.3), color=(20, 96, 56), material="SmoothPlastic", can_collide=False))
    for i in range(4):
        passage_parts.append(b.part(f"Turnstile_{i}", pos=(141.5 + i * 3.0, -16.4, 78.2), size=(0.8, 3.2, 2.0), color=(28, 78, 146), material="Metal"))

    # --- 3. Globus Underground Mall Atrium (X=-22..38, Z=80..168, Y=-18..-3.5) ---
    atrium_parts = [
        b.part("AtriumFloor", pos=(8.0, -18.2, 124.0), size=(62.0, 0.6, 88.0), color=(188, 180, 170), material="Marble"),
        b.cyl_y("AtriumFloorInlay", pos=(8.0, -17.86, 126.0), radius=15.0, height=0.12, color=(146, 138, 126), material="Granite", can_collide=False),
        b.part("AtriumCeiling", pos=(8.0, -3.5, 124.0), size=(62.0, 0.6, 88.0), color=(232, 230, 226), material="SmoothPlastic"),
        b.part("AtriumWall_West", pos=(-22.5, -10.8, 124.0), size=(0.8, 15.0, 88.0), color=(224, 218, 206), material="Limestone"),
        b.part("AtriumWall_East", pos=(38.5, -10.8, 124.0), size=(0.8, 15.0, 88.0), color=(224, 218, 206), material="Limestone"),
        b.part("AtriumWall_South", pos=(8.0, -10.8, 168.0), size=(62.0, 15.0, 0.8), color=(224, 218, 206), material="Limestone"),
        b.part("AtriumWall_NorthCap", pos=(-7.0, -10.8, 80.2), size=(31.0, 15.0, 0.8), color=(224, 218, 206), material="Limestone"),
    ]

    # Marble & brass columns ringing the atrium
    for cx, cz in [(-10, 100), (-10, 126), (-10, 152), (26, 100), (26, 126), (26, 152), (8, 100), (8, 152)]:
        atrium_parts.append(b.cyl_y(f"AtriumCol_{cx}_{cz}", pos=(cx, -10.8, cz), radius=1.0, height=14.6, color=(222, 216, 204), material="Marble"))
        atrium_parts.append(b.cyl_y(f"AtriumBand_{cx}_{cz}", pos=(cx, -16.8, cz), radius=1.15, height=0.8, color=(190, 152, 58), material="Metal", can_collide=False))

    # 6 Lit Globus Mall Storefronts
    shop_specs = [
        ("GlobusShop_1", -20.5, 96, math.pi / 2.0),
        ("GlobusShop_2", -20.5, 124, math.pi / 2.0),
        ("GlobusShop_3", -20.5, 150, math.pi / 2.0),
        ("GlobusShop_4", 36.5, 96, -math.pi / 2.0),
        ("GlobusShop_5", 36.5, 124, -math.pi / 2.0),
        ("GlobusShop_6", 36.5, 150, -math.pi / 2.0),
    ]
    for sname, sx, sz, syaw in shop_specs:
        srot = rot_xyz(0, syaw, 0)
        atrium_parts.append(b.part(f"{sname}_Window", pos=(sx, -13.0, sz), size=(14.0, 9.5, 1.4), color=(196, 212, 224), material="Glass", rot=srot, transparency=0.35))
        atrium_parts.append(
            b.part(
                sname,
                pos=(sx, -7.2, sz),
                size=(14.0, 2.2, 0.8),
                color=(36, 44, 58),
                material="SmoothPlastic",
                rot=srot,
                children=[b.point_light(color=(255, 224, 168), brightness=2.0, light_range=32.0, enabled=True)],
            )
        )

    # Central Fountain / Seating Island + Overhead Glass Skylight Oculus
    atrium_parts.append(b.cyl_y("FountainBase", pos=(8.0, -17.0, 126.0), radius=5.2, height=1.8, color=(122, 120, 118), material="Granite"))
    atrium_parts.append(b.cyl_y("FountainWater", pos=(8.0, -16.2, 126.0), radius=4.3, height=0.6, color=(86, 152, 206), material="Glass", transparency=0.4, can_collide=False))
    atrium_parts.append(
        b.cyl_y(
            "SkylightOculus",
            pos=(8.0, -3.9, 126.0),
            radius=13.5,
            height=0.4,
            color=(196, 214, 228),
            material="Glass",
            transparency=0.45,
            reflectance=0.35,
            can_collide=False,
        )
    )
    atrium_parts.append(
        b.part(
            "AtriumCenterLamp",
            pos=(8.0, -4.3, 126.0),
            size=(3.0, 0.3, 3.0),
            color=(255, 244, 220),
            material="Neon",
            can_collide=False,
            children=[b.point_light(color=(255, 236, 198), brightness=2.6, light_range=58.0, enabled=True)],
        )
    )

    return b.folder("UndergroundMetroGlobus", stair_parts + passage_parts + atrium_parts)
