import math
import random
from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER


def build_detailed_buses_and_traffic(b, rng) -> str:
    """Audited Kyivpastrans walkable Route 24 bus + moving Khreshchatyk transit fleet (agent2_buses_traffic)."""
    BUS_LEN = 29.0
    BUS_WID = 8.4
    BUS_BAY_X = 178.0
    BUS_BAY_Z = 24.0
    FLOOR_Y = 1.6
    CEIL_Y = 9.2
    WALL_H = CEIL_Y - FLOOR_Y
    MID_Y = (FLOOR_Y + CEIL_Y) * 0.5
    WALL_THICK = 0.4

    C_YELLOW = (232, 186, 30)
    C_BLUE = (24, 72, 142)
    C_WHITE = (224, 226, 230)
    C_DARK_GRAY = (54, 58, 64)
    C_BLACK = (26, 28, 32)
    C_METAL = (168, 174, 182)
    C_RED = (204, 34, 34)
    C_NEON_WARM = (255, 226, 150)
    C_GLASS = (110, 128, 144)

    def build_static_bus():
        parts = []
        # 1. Walkable Low-Floor Deck & Boarding Step
        parts.append(b.part("BusFloor", pos=(BUS_BAY_X, FLOOR_Y, BUS_BAY_Z), size=(BUS_LEN, 0.35, BUS_WID), color=C_DARK_GRAY, material="Concrete", can_collide=True))
        parts.append(b.part("BusStepFront", pos=(BUS_BAY_X + 10.2, 0.85, BUS_BAY_Z + 4.3), size=(3.8, 0.3, 1.2), color=C_METAL, material="Metal", can_collide=True))
        parts.append(b.part("BusStepMid", pos=(BUS_BAY_X, 0.85, BUS_BAY_Z + 4.3), size=(4.2, 0.3, 1.2), color=C_METAL, material="Metal", can_collide=True))
        parts.append(b.part("BusRearFloor", pos=(BUS_BAY_X - 10.5, FLOOR_Y + 0.35, BUS_BAY_Z), size=(7.0, 0.4, BUS_WID - 0.6), color=C_DARK_GRAY, material="Concrete", can_collide=True))

        # 2. Left Solid Side Wall (Roadside, Z - 4.0)
        parts.append(b.part("BusWallL_Lower", pos=(BUS_BAY_X, FLOOR_Y + 1.8, BUS_BAY_Z - 4.0), size=(BUS_LEN, 3.6, WALL_THICK), color=C_YELLOW, material="SmoothPlastic"))
        parts.append(b.part("BusStripeL", pos=(BUS_BAY_X, FLOOR_Y + 1.2, BUS_BAY_Z - 4.22), size=(BUS_LEN, 0.65, 0.08), color=C_BLUE, material="SmoothPlastic"))
        parts.append(b.part("BusWinL", pos=(BUS_BAY_X, FLOOR_Y + 5.2, BUS_BAY_Z - 4.0), size=(BUS_LEN - 1.2, 3.2, 0.16), color=C_GLASS, material="Glass", transparency=0.48, reflectance=0.25))
        parts.append(b.part("BusWallL_Header", pos=(BUS_BAY_X, CEIL_Y - 0.4, BUS_BAY_Z - 4.0), size=(BUS_LEN, 0.9, WALL_THICK), color=C_YELLOW, material="SmoothPlastic"))

        # 3. Right Side Wall (Sidewalk side Z + 4.0) with TWO genuine walkable doorways!
        # Doorway 1 (Front): lx = +8.4..+12.0 | Doorway 2 (Mid): lx = -2.0..+2.0
        for tag, lx0, lx1 in (("Rear", -14.5, -2.0), ("Between", 2.0, 8.4), ("Nose", 12.0, 14.5)):
            seg_len = lx1 - lx0
            seg_cx = BUS_BAY_X + (lx0 + lx1) * 0.5
            parts.append(b.part(f"BusWallR_Low_{tag}", pos=(seg_cx, FLOOR_Y + 1.8, BUS_BAY_Z + 4.0), size=(seg_len, 3.6, WALL_THICK), color=C_YELLOW, material="SmoothPlastic"))
            parts.append(b.part(f"BusStripeR_{tag}", pos=(seg_cx, FLOOR_Y + 1.2, BUS_BAY_Z + 4.22), size=(seg_len, 0.65, 0.08), color=C_BLUE, material="SmoothPlastic"))
            parts.append(b.part(f"BusWinR_{tag}", pos=(seg_cx, FLOOR_Y + 5.2, BUS_BAY_Z + 4.0), size=(max(0.5, seg_len - 0.4), 3.2, 0.16), color=C_GLASS, material="Glass", transparency=0.48, reflectance=0.25))
        parts.append(b.part("BusWallR_Header", pos=(BUS_BAY_X, CEIL_Y - 0.4, BUS_BAY_Z + 4.0), size=(BUS_LEN, 0.9, WALL_THICK), color=C_YELLOW, material="SmoothPlastic"))

        # 4. Ceiling, Roof, Front & Rear Bulkheads
        parts.append(b.part("BusCeiling", pos=(BUS_BAY_X, CEIL_Y, BUS_BAY_Z), size=(BUS_LEN, 0.45, BUS_WID), color=C_YELLOW, material="SmoothPlastic"))
        parts.append(b.part("BusInteriorLight", pos=(BUS_BAY_X, CEIL_Y - 0.35, BUS_BAY_Z), size=(20.0, 0.18, 0.8), color=(248, 244, 224), material="Neon", can_collide=False, children=[b.point_light(color=(255, 240, 200), brightness=1.6, light_range=24.0, enabled=False)]))
        parts.append(b.part("BusFrontLower", pos=(BUS_BAY_X + 14.3, FLOOR_Y + 1.8, BUS_BAY_Z), size=(0.45, 3.6, BUS_WID), color=C_YELLOW, material="SmoothPlastic"))
        parts.append(b.part("BusFrontWindshield", pos=(BUS_BAY_X + 14.3, FLOOR_Y + 5.3, BUS_BAY_Z), size=(0.2, 3.4, BUS_WID - 0.6), color=C_GLASS, material="Glass", transparency=0.45, reflectance=0.3))
        parts.append(b.part("BusRearWall", pos=(BUS_BAY_X - 14.3, MID_Y, BUS_BAY_Z), size=(0.45, WALL_H, BUS_WID), color=C_YELLOW, material="SmoothPlastic"))
        parts.append(b.part("BusRearWin", pos=(BUS_BAY_X - 14.48, FLOOR_Y + 5.2, BUS_BAY_Z), size=(0.18, 2.8, BUS_WID - 1.4), color=C_GLASS, material="Glass", transparency=0.45))

        # 5. Animated Sliding Doors on Sidewalk Side (Z + 4.08, CanCollide=False so players walk right in!)
        parts.append(b.part("BusDoor_FrontL", pos=(BUS_BAY_X + 9.3, FLOOR_Y + 3.4, BUS_BAY_Z + 4.08), size=(1.75, 6.6, 0.18), color=C_YELLOW, material="Glass", transparency=0.32, can_collide=False))
        parts.append(b.part("BusDoor_FrontR", pos=(BUS_BAY_X + 11.1, FLOOR_Y + 3.4, BUS_BAY_Z + 4.08), size=(1.75, 6.6, 0.18), color=C_YELLOW, material="Glass", transparency=0.32, can_collide=False))
        parts.append(b.part("BusDoor_MidL", pos=(BUS_BAY_X - 1.0, FLOOR_Y + 3.4, BUS_BAY_Z + 4.08), size=(1.95, 6.6, 0.18), color=C_YELLOW, material="Glass", transparency=0.32, can_collide=False))
        parts.append(b.part("BusDoor_MidR", pos=(BUS_BAY_X + 1.0, FLOOR_Y + 3.4, BUS_BAY_Z + 4.08), size=(1.95, 6.6, 0.18), color=C_YELLOW, material="Glass", transparency=0.32, can_collide=False))

        # 6. Interior Seats, Yellow Grab Handrails & Driver Cab
        for i in range(6):
            sx = BUS_BAY_X - 11.5 + i * 3.8
            parts.append(b.part(f"SeatL_{i}", pos=(sx, FLOOR_Y + 1.1, BUS_BAY_Z - 2.6), size=(1.6, 0.45, 2.0), color=C_BLUE, material="Fabric"))
            parts.append(b.part(f"SeatBackL_{i}", pos=(sx - 0.65, FLOOR_Y + 2.1, BUS_BAY_Z - 2.6), size=(0.3, 1.8, 2.0), color=C_BLUE, material="Fabric"))
            if not (-2.5 < sx - BUS_BAY_X < 2.5):
                parts.append(b.part(f"SeatR_{i}", pos=(sx, FLOOR_Y + 1.1, BUS_BAY_Z + 2.6), size=(1.6, 0.45, 2.0), color=C_BLUE, material="Fabric"))
                parts.append(b.part(f"SeatBackR_{i}", pos=(sx - 0.65, FLOOR_Y + 2.1, BUS_BAY_Z + 2.6), size=(0.3, 1.8, 2.0), color=C_BLUE, material="Fabric"))

        for gx in (-6.5, 3.5):
            for gz in (-1.4, 1.4):
                parts.append(b.cyl_y(f"GrabRail_{gx}_{gz}", pos=(BUS_BAY_X + gx, MID_Y, BUS_BAY_Z + gz), radius=0.09, height=WALL_H - 0.4, color=(236, 198, 36), material="Metal", can_collide=False))

        parts.append(b.part("DriverPartition", pos=(BUS_BAY_X + 11.5, MID_Y, BUS_BAY_Z - 1.5), size=(0.25, WALL_H - 0.4, 4.6), color=C_DARK_GRAY, material="Glass", transparency=0.4))
        parts.append(b.part("Dashboard", pos=(BUS_BAY_X + 13.5, FLOOR_Y + 1.6, BUS_BAY_Z - 1.6), size=(1.4, 1.8, 3.8), color=C_DARK_GRAY, material="SmoothPlastic"))
        parts.append(b.cyl_y("SteeringWheel", pos=(BUS_BAY_X + 12.6, FLOOR_Y + 2.7, BUS_BAY_Z - 1.8), radius=0.65, height=0.18, color=C_BLACK, material="SmoothPlastic", can_collide=False))

        # 7. Exterior Headlights, Taillights, Mirrors, HVAC, LED Sign & Wheels
        for wz in (-2.9, 2.9):
            parts.append(b.part("Headlight", pos=(BUS_BAY_X + 14.55, FLOOR_Y + 0.9, BUS_BAY_Z + wz), size=(0.2, 0.7, 1.2), color=C_NEON_WARM, material="Neon", can_collide=False))
            parts.append(b.part("Taillight", pos=(BUS_BAY_X - 14.55, FLOOR_Y + 1.1, BUS_BAY_Z + wz), size=(0.2, 0.9, 1.0), color=C_RED, material="Neon", can_collide=False))
        parts.append(b.part("Mirror_L", pos=(BUS_BAY_X + 14.4, CEIL_Y - 1.6, BUS_BAY_Z - 4.6), size=(0.4, 1.2, 0.5), color=C_BLACK, material="SmoothPlastic", can_collide=False))
        parts.append(b.part("Mirror_R", pos=(BUS_BAY_X + 14.4, CEIL_Y - 1.6, BUS_BAY_Z + 4.6), size=(0.4, 1.2, 0.5), color=C_BLACK, material="SmoothPlastic", can_collide=False))
        parts.append(b.part("HVAC", pos=(BUS_BAY_X - 2.0, CEIL_Y + 0.6, BUS_BAY_Z), size=(7.2, 0.9, 4.6), color=C_WHITE, material="Metal"))
        parts.append(b.part("BusDestFront", pos=(BUS_BAY_X + 14.55, CEIL_Y - 0.75, BUS_BAY_Z), size=(0.25, 1.15, 5.6), color=C_BLACK, material="SmoothPlastic", can_collide=False))

        for wx in (-9.0, 9.0):
            for wz in (-3.9, 3.9):
                parts.append(b.cyl_z(f"Wheel_{wx}_{wz}", pos=(BUS_BAY_X + wx, 1.6, BUS_BAY_Z + wz), radius=1.6, length=1.0, color=C_BLACK, material="SmoothPlastic"))
                parts.append(b.cyl_z(f"Hubcap_{wx}_{wz}", pos=(BUS_BAY_X + wx, 1.6, BUS_BAY_Z + wz), radius=0.8, length=1.08, color=C_METAL, material="Metal"))

        return b.model("KyivBus_Route24_Detailed", parts)

    def build_moving_bus(name, x, z, facing_x, color1, color2):
        parts = [
            b.part("DriveRoot", pos=(x, 0.0, z), size=(1.0, 1.0, 1.0), color=(255, 0, 255), material="SmoothPlastic", transparency=1.0, can_collide=False),
            b.part("Body", pos=(x, 4.0, z), size=(28.0, 4.6, 8.2), color=color1, material="SmoothPlastic"),
            b.part("Stripe", pos=(x, 3.1, z), size=(28.1, 0.75, 8.32), color=color2, material="SmoothPlastic"),
            b.part("WinBand", pos=(x, 7.2, z), size=(27.6, 3.1, 8.0), color=C_GLASS, material="Glass", transparency=0.35, reflectance=0.25),
            b.part("Roof", pos=(x, 9.1, z), size=(28.0, 0.9, 8.2), color=color1, material="SmoothPlastic"),
            b.part("HVAC", pos=(x - 3.0 * facing_x, 9.9, z), size=(6.4, 0.85, 4.2), color=C_WHITE, material="Metal"),
        ]
        for wx in (x + 8.8, x - 8.8):
            for wz in (z - 3.9, z + 3.9):
                parts.append(b.cyl_z(f"Wheel_{wx}_{wz}", pos=(wx, 1.6, wz), radius=1.6, length=1.0, color=C_BLACK, material="SmoothPlastic"))
        hx = x + 14.1 * facing_x
        tx = x - 14.1 * facing_x
        for wz in (z - 2.6, z + 2.6):
            parts.append(b.part("HL", pos=(hx, 2.5, wz), size=(0.25, 0.7, 1.1), color=C_NEON_WARM, material="Neon", can_collide=False))
            parts.append(b.part("TL", pos=(tx, 2.7, wz), size=(0.25, 0.8, 0.9), color=C_RED, material="Neon", can_collide=False))
        return b.model(name, parts)

    def build_moving_trolley(name, x, z):
        parts = [
            b.part("DriveRoot", pos=(x, 0.0, z), size=(1.0, 1.0, 1.0), color=(255, 0, 255), material="SmoothPlastic", transparency=1.0, can_collide=False),
            b.part("Body", pos=(x, 4.0, z), size=(26.5, 4.6, 8.0), color=C_BLUE, material="SmoothPlastic"),
            b.part("Stripe", pos=(x, 5.2, z), size=(26.6, 1.1, 8.12), color=C_WHITE, material="SmoothPlastic"),
            b.part("WinBand", pos=(x, 7.2, z), size=(26.1, 3.0, 7.8), color=C_GLASS, material="Glass", transparency=0.35, reflectance=0.25),
            b.part("Roof", pos=(x, 9.0, z), size=(26.5, 0.85, 8.0), color=C_WHITE, material="SmoothPlastic"),
            # Twin angled trolleybus pantograph poles reaching up to the Y=17.5 catenary wire!
            b.part("Pole1", pos=(x + 3.2, 13.4, z - 0.9), size=(0.18, 9.6, 0.18), color=C_METAL, material="Metal", rot=rot_xyz(0, 0, -0.52), can_collide=False),
            b.part("Pole2", pos=(x + 3.2, 13.4, z + 0.9), size=(0.18, 9.6, 0.18), color=C_METAL, material="Metal", rot=rot_xyz(0, 0, -0.52), can_collide=False),
            b.part("PoleBase", pos=(x + 0.8, 9.6, z), size=(2.6, 0.6, 2.8), color=C_DARK_GRAY, material="Metal"),
        ]
        for wx in (x + 8.2, x - 8.2):
            for wz in (z - 3.8, z + 3.8):
                parts.append(b.cyl_z(f"Wheel_{wx}_{wz}", pos=(wx, 1.6, wz), radius=1.6, length=1.0, color=C_BLACK, material="SmoothPlastic"))
        for wz in (z - 2.5, z + 2.5):
            parts.append(b.part("HL", pos=(x - 13.35, 2.5, wz), size=(0.25, 0.7, 1.1), color=C_NEON_WARM, material="Neon", can_collide=False))
            parts.append(b.part("TL", pos=(x + 13.35, 2.7, wz), size=(0.25, 0.8, 0.9), color=C_RED, material="Neon", can_collide=False))
        return b.model(name, parts)

    items = [
        build_static_bus(),
        build_moving_bus("MovingBus_01", 220.0, 14.0, 1, C_YELLOW, C_BLUE),
        build_moving_bus("MovingBus_02", 330.0, -14.0, -1, C_BLUE, C_YELLOW),
        build_moving_trolley("MovingTrolley_01", 265.0, -22.5),
    ]
    return b.folder("DetailedKyivTransit", items)
