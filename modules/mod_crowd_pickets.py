import math
import random
from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER


def build_animated_picket_and_pitchfork_crowd(b, rng) -> str:
    """
    Audited animated crowd module authored by erika:8100 (agent5_crowd_pickets):
      - 65 Picket Sign Holders pumping Ukrainian civic placards up & down
      - 30 Rustic Wooden-Handle Pitchfork Holders pumping stylized 3-tine/4-tine pitchforks up & down
      - 12 Strolling Pedestrians for Khreshchatyk, North Plaza, Underground & Hotel Esplanade
    All moving parts carry the exact prefix 'PumpPart_' so Luau animates arm + pole/shaft + sign/tines cleanly.
    """
    def is_excluded(x, z):
        if (x - 8) ** 2 + (z - 158) ** 2 < 460:
            return True
        if (x + 32) ** 2 + (z - 114) ** 2 < 220:
            return True
        if -76 < x < -36 and -12 < z < 44:
            return True
        if x < -60 and z > 125:
            return True
        if (x - 8) ** 2 + (z - 158) ** 2 > 52 ** 2 and z > 192:
            return True
        if -12 < x < 20 and -184 < z < -92:
            return True
        if (x - 4) ** 2 + (z + 226) ** 2 < 820:
            return True
        if x ** 2 + (z - 42) ** 2 < 90:
            return True
        return False

    def get_pos(zone):
        for _ in range(60):
            if zone == "spawn_near":
                x = rng.uniform(-28, 32)
                z = rng.uniform(54, 108)
            elif zone == "south_plaza":
                x = rng.uniform(-62, 66)
                z = rng.uniform(46, 190)
            elif zone == "khreshchatyk":
                x = rng.uniform(-110, 96)
                z = rng.uniform(-26, 28)
            else:  # north_plaza
                x = rng.uniform(-46, 46)
                z = rng.uniform(-175, -42)
            if not is_excluded(x, z):
                return x, z
        return rng.uniform(-20, 24), rng.uniform(58, 92)

    coats = [
        (34, 38, 46), (26, 36, 56), (46, 54, 44), (66, 38, 42),
        (52, 54, 60), (28, 30, 34), (38, 46, 54), (72, 68, 62),
    ]
    skin_tones = [(222, 192, 168), (212, 180, 156), (230, 202, 178)]
    hat_colors = [(30, 32, 38), (52, 50, 48), (110, 44, 46), (24, 56, 104), (178, 174, 168)]
    scarf_colors = [(14, 82, 172), (238, 204, 32), (146, 42, 46), (186, 188, 194), (48, 64, 52)]

    def build_human_model(model_name, x, z, yaw, pump_type=None, root_name=None):
        rot = rot_xyz(0.0, yaw, 0.0)
        origin = (x, 0.0, z)

        def loc(lx, ly, lz):
            return transform_local(origin, yaw, lx, ly, lz)

        coat = rng.choice(coats)
        skin = rng.choice(skin_tones)
        hat = rng.choice(hat_colors)
        scarf = rng.choice(scarf_colors)

        parts = []
        if root_name:
            parts.append(b.part(root_name, pos=origin, size=(0.5, 0.5, 0.5), color=(0, 0, 0), material="SmoothPlastic", rot=rot, transparency=1.0, can_collide=False, cast_shadow=False))

        # Grounded winter citizen body
        parts.append(b.part("LegL", pos=loc(-0.42, 1.05, 0), size=(0.52, 2.1, 0.55), color=(32, 34, 40), material="Fabric", rot=rot, can_collide=False))
        parts.append(b.part("LegR", pos=loc(0.42, 1.05, 0), size=(0.52, 2.1, 0.55), color=(32, 34, 40), material="Fabric", rot=rot, can_collide=False))
        parts.append(b.part("Torso", pos=loc(0, 3.15, 0), size=(1.65, 2.3, 0.92), color=coat, material="Fabric", rot=rot, can_collide=False))
        parts.append(b.part("Scarf", pos=loc(0, 4.25, 0.08), size=(1.15, 0.45, 0.96), color=scarf, material="Fabric", rot=rot, can_collide=False))
        parts.append(b.part("Head", pos=loc(0, 4.95, 0), size=(1.12, 1.12, 1.12), color=skin, material="SmoothPlastic", shape=SHAPE_BALL, can_collide=False))
        parts.append(b.part("Beanie", pos=loc(0, 5.28, 0), size=(1.16, 1.16, 1.16), color=hat, material="Fabric", shape=SHAPE_BALL, can_collide=False))
        parts.append(b.part("ArmL", pos=loc(-1.05, 3.05, 0), size=(0.45, 1.95, 0.48), color=coat, material="Fabric", rot=rot, can_collide=False))

        if pump_type == "picket":
            # Raised pumping arm + wooden pole passing through hand + crisp Ukrainian picket placard
            parts.append(b.part("PumpPart_Arm", pos=loc(1.05, 4.55, 0.25), size=(0.45, 2.1, 0.48), color=coat, material="Fabric", rot=rot, can_collide=False))
            parts.append(b.part("PumpPart_Hand", pos=loc(1.05, 5.65, 0.25), size=(0.42, 0.42, 0.42), color=(42, 44, 48), material="Fabric", shape=SHAPE_BALL, can_collide=False))

            pole_h = rng.uniform(7.2, 9.0)
            pole_mid_y = 3.6 + pole_h * 0.5
            parts.append(b.part("PumpPart_Pole", pos=loc(1.05, pole_mid_y, 0.35), size=(0.18, pole_h, 0.18), color=(138, 92, 54), material="Wood", rot=rot, can_collide=False))

            sign_w = rng.choice([4.4, 3.8, 4.8])
            sign_h = rng.choice([2.5, 2.8])
            sign_y = 3.6 + pole_h - sign_h * 0.35
            sign_col = rng.choice([(240, 242, 246), (240, 242, 246), (16, 84, 174), (240, 206, 36)])
            parts.append(b.part("PumpPart_SignBoard", pos=loc(1.05, sign_y, 0.48), size=(sign_w, sign_h, 0.2), color=sign_col, material="SmoothPlastic", rot=rot, can_collide=False))

        elif pump_type == "pitchfork":
            # Raised pumping arm + rustic wooden handle + forged-iron crossbar + 3 or 4 metal prongs
            parts.append(b.part("PumpPart_Arm", pos=loc(1.05, 4.6, 0.25), size=(0.45, 2.1, 0.48), color=coat, material="Fabric", rot=rot, can_collide=False))
            parts.append(b.part("PumpPart_Hand", pos=loc(1.05, 5.7, 0.25), size=(0.42, 0.42, 0.42), color=(42, 44, 48), material="Fabric", shape=SHAPE_BALL, can_collide=False))

            shaft_h = rng.uniform(7.8, 9.2)
            shaft_bottom = 2.6
            shaft_top = shaft_bottom + shaft_h
            parts.append(b.part("PumpPart_Shaft", pos=loc(1.05, shaft_bottom + shaft_h * 0.5, 0.35), size=(0.2, shaft_h, 0.2), color=(132, 86, 48), material="Wood", rot=rot, can_collide=False))

            # Forged-iron socket collar + crossbar + 3 or 4 clean vertical metal tines
            parts.append(b.part("PumpPart_Collar", pos=loc(1.05, shaft_top - 0.15, 0.35), size=(0.34, 0.55, 0.34), color=(76, 80, 88), material="Metal", rot=rot, can_collide=False))
            num_tines = rng.choice([3, 4])
            cb_w = 1.9 if num_tines == 3 else 2.25
            parts.append(b.part("PumpPart_Crossbar", pos=loc(1.05, shaft_top + 0.18, 0.35), size=(cb_w, 0.22, 0.22), color=(76, 80, 88), material="Metal", rot=rot, can_collide=False))

            tine_h = 2.15
            for ti in range(num_tines):
                frac = (ti / (num_tines - 1)) - 0.5
                tx = 1.05 + frac * (cb_w - 0.22)
                parts.append(b.part(f"PumpPart_Tine_{ti}", pos=loc(tx, shaft_top + 0.28 + tine_h * 0.5, 0.35), size=(0.13, tine_h, 0.13), color=(112, 118, 126), material="Metal", rot=rot, can_collide=False))

            # Blue-and-yellow folk ribbon tied just below the crossbar
            if rng.random() < 0.7:
                parts.append(b.part("PumpPart_RibbonB", pos=loc(1.42, shaft_top - 0.55, 0.35), size=(0.65, 0.22, 0.08), color=(12, 84, 174), material="Fabric", rot=rot, can_collide=False))
                parts.append(b.part("PumpPart_RibbonY", pos=loc(1.42, shaft_top - 0.78, 0.35), size=(0.65, 0.22, 0.08), color=(238, 204, 28), material="Fabric", rot=rot, can_collide=False))
        else:
            parts.append(b.part("ArmR", pos=loc(1.05, 3.05, 0), size=(0.45, 1.95, 0.48), color=coat, material="Fabric", rot=rot, can_collide=False))

        return b.model(model_name, parts)

    items = []

    # 65 Picket Sign Holders (14 prominently near Spawn -> Spire overlook so player sees them immediately!)
    for i in range(1, 66):
        if i <= 14:
            zone = "spawn_near"
        elif i <= 38:
            zone = "south_plaza"
        elif i <= 54:
            zone = "khreshchatyk"
        else:
            zone = "north_plaza"
        x, z = get_pos(zone)
        # Face generally toward the Stage / Khreshchatyk / Trade Unions camera
        yaw = math.atan2(-56.0 - x, 16.0 - z) + rng.uniform(-0.55, 0.55)
        items.append(build_human_model(f"PicketHolder_{i:02d}", x, z, yaw, pump_type="picket"))

    # 30 Rustic Pitchfork Holders (8 near Spawn -> Spire overlook, rest spread across plaza & Khreshchatyk!)
    for i in range(1, 31):
        if i <= 8:
            zone = "spawn_near"
        elif i <= 20:
            zone = "south_plaza"
        elif i <= 26:
            zone = "khreshchatyk"
        else:
            zone = "north_plaza"
        x, z = get_pos(zone)
        yaw = math.atan2(-56.0 - x, 16.0 - z) + rng.uniform(-0.6, 0.6)
        items.append(build_human_model(f"PitchforkHolder_{i:02d}", x, z, yaw, pump_type="pitchfork"))

    # 12 Strolling Pedestrians (moved smoothly along sidewalk & underground loops by Luau)
    walker_models = []
    for i in range(1, 13):
        wx = 132.0 + (i % 4) * 14.0
        wz = 40.0 + (i // 4) * 3.0
        walker_models.append(build_human_model(f"WalkerNPC_{i:02d}", wx, wz, 0.0, pump_type=None, root_name="WalkRoot"))

    items.append(b.folder("StrollingPedestrians", walker_models))
    return b.folder("AnimatedPicketCrowd", items)
