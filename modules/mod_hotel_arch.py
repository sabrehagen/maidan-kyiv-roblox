import math
from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER


def build_architectural_details(b, rng) -> str:
    """Audited architectural detail module authored by erika:8100 (agent1_hotel_arch)."""
    items = []

    # --- 1. Hotel Ukraine Details ---
    # Origin: (22.0, 36.0, 348.0), Yaw: pi. Local +Z faces North (-Z world, toward Maidan).
    h_origin = (22.0, 36.0, 348.0)
    h_yaw = math.pi
    h_rot = rot_xyz(0.0, h_yaw, 0.0)

    def h_world(lx, ly, lz):
        return transform_local(h_origin, h_yaw, lx, ly, lz)

    # A. Grand Colonnaded Lobby Portico (lz = +22.2..+29.5, ly = 0..19)
    for i in range(3):
        items.append(b.part(f"Hotel_Step_{i}", pos=h_world(0, 0.35 + i * 0.45, 29.2 - i * 1.4), size=(54.0, 0.5, 1.8), color=(142, 138, 132), material="Granite", rot=h_rot))

    for cx in (-22.0, -14.0, -6.5, 6.5, 14.0, 22.0):
        items.append(b.cyl_y(f"Hotel_ColBase_{cx}", pos=h_world(cx, 1.4, 26.2), radius=1.25, height=1.2, color=(196, 188, 176), material="Limestone"))
        items.append(b.cyl_y(f"Hotel_Column_{cx}", pos=h_world(cx, 9.6, 26.2), radius=0.95, height=15.6, color=(214, 208, 198), material="Marble"))
        items.append(b.cyl_y(f"Hotel_ColCap_{cx}", pos=h_world(cx, 17.6, 26.2), radius=1.3, height=1.0, color=(196, 188, 176), material="Limestone"))

    items.append(b.part("Hotel_PorticoRoof", pos=h_world(0, 18.8, 25.0), size=(52.0, 2.2, 7.6), color=(196, 188, 176), material="Limestone", rot=h_rot))
    items.append(b.part("Hotel_PorticoFrieze", pos=h_world(0, 20.4, 25.0), size=(54.0, 1.2, 8.4), color=(178, 168, 154), material="Concrete", rot=h_rot))

    # Recessed Triple Arched Lobby Portals + Stone Keystones
    for tag, dx, dw in (("L", -10.5, 6.2), ("C", 0.0, 8.2), ("R", 10.5, 6.2)):
        items.append(b.part(f"Hotel_PortalRecess_{tag}", pos=h_world(dx, 6.5, 22.1), size=(dw, 11.4, 0.9), color=(36, 38, 44), material="Slate", rot=h_rot))
        items.append(b.part(f"Hotel_Door_{tag}", pos=h_world(dx, 4.8, 22.35), size=(dw - 1.2, 8.0, 0.4), color=(58, 42, 32), material="Wood", rot=h_rot))
        items.append(b.part(f"Hotel_ArchLintel_{tag}", pos=h_world(dx, 12.6, 22.45), size=(dw + 1.4, 1.4, 1.1), color=(196, 188, 176), material="Limestone", rot=h_rot))
        items.append(b.part(f"Hotel_Keystone_{tag}", pos=h_world(dx, 13.0, 22.8), size=(1.6, 2.2, 1.2), color=(212, 204, 192), material="Limestone", rot=h_rot))

    # B. Horizontal Stone Window Sills, Mullions, Key Pediments & Center Balcony
    for fl in range(12):
        wy = 23.5 + fl * 8.2
        items.append(b.part(f"Hotel_Sill_{fl}", pos=h_world(0, wy - 2.9, 19.75), size=(76.0, 0.55, 1.1), color=(196, 188, 176), material="Limestone", rot=h_rot, can_collide=False))
        for col in range(10):
            wx = -33.75 + col * 7.5
            items.append(b.part(f"Hotel_Mullion_{fl}_{col}", pos=h_world(wx, wy, 19.72), size=(0.28, 5.2, 0.28), color=(166, 160, 150), material="Metal", rot=h_rot, can_collide=False))

    for fl in (1, 5, 11):
        wy = 23.5 + fl * 8.2
        for col in (3, 4, 5, 6):
            wx = -33.75 + col * 7.5
            items.append(b.part(f"Hotel_Pediment_{fl}_{col}", pos=h_world(wx, wy + 3.2, 19.85), size=(5.4, 1.1, 1.0), color=(204, 196, 184), material="Limestone", rot=h_rot, can_collide=False))

    bal_y = 23.5 + 5 * 8.2
    items.append(b.part("Hotel_Balcony_Floor", pos=h_world(0, bal_y - 2.9, 21.4), size=(24.0, 0.65, 3.6), color=(190, 182, 170), material="Concrete", rot=h_rot))
    for bx in (-11.0, -5.5, 0.0, 5.5, 11.0):
        items.append(b.part(f"Hotel_Balcony_Post_{bx}", pos=h_world(bx, bal_y - 1.5, 22.9), size=(0.45, 2.4, 0.45), color=(196, 188, 176), material="Limestone", rot=h_rot))
    items.append(b.part("Hotel_Balcony_Top", pos=h_world(0, bal_y - 0.3, 22.9), size=(24.2, 0.45, 0.6), color=(204, 196, 184), material="Limestone", rot=h_rot))

    # C. Rooftop Balustrade, Mechanical Penthouse & Soviet-era Mast/Beacon
    for px in range(-36, 37, 6):
        items.append(b.part(f"Hotel_Baluster_{px}", pos=h_world(px, 135.2, 17.6), size=(0.9, 3.2, 0.9), color=(196, 188, 176), material="Limestone", rot=h_rot))
    items.append(b.part("Hotel_ParapetRail", pos=h_world(0, 137.0, 17.6), size=(76.0, 0.85, 1.2), color=(204, 196, 184), material="Limestone", rot=h_rot))
    items.append(b.part("Hotel_Penthouse", pos=h_world(0, 137.5, -2.0), size=(24.0, 8.0, 16.0), color=(136, 130, 122), material="Concrete", rot=h_rot))
    items.append(b.cyl_y("Hotel_Spire_Base", pos=h_world(0, 144.5, 0.0), radius=1.8, height=7.0, color=(158, 154, 148), material="Concrete"))
    items.append(b.cyl_y("Hotel_Spire_Mast", pos=h_world(0, 159.0, 0.0), radius=0.38, height=24.0, color=(146, 150, 156), material="Metal"))
    items.append(
        b.part(
            "Hotel_Beacon",
            pos=h_world(0, 171.5, 0.0),
            size=(1.1, 1.1, 1.1),
            color=(230, 42, 42),
            material="Neon",
            shape=SHAPE_BALL,
            can_collide=False,
            children=[b.point_light(color=(255, 50, 40), brightness=2.2, light_range=32.0, enabled=False)],
        )
    )

    # --- 2. Kyiv Conservatory Details ---
    c_origin = (-98.0, 0.0, 178.0)
    c_yaw = 0.14
    c_rot = rot_xyz(0.0, c_yaw, 0.0)

    def c_world(lx, ly, lz):
        return transform_local(c_origin, c_yaw, lx, ly, lz)

    # North facade arched portals & fanlights (between the 7 piers at lx = -31..+31)
    for i in range(6):
        lx = -25.8 + i * 10.33
        items.append(b.part(f"Cons_Door_N_{i}", pos=c_world(lx, 5.2, -41.4), size=(5.6, 10.4, 0.5), color=(58, 44, 34), material="Wood", rot=c_rot))
        items.append(b.part(f"Cons_Fan_N_{i}", pos=c_world(lx, 12.2, -41.4), size=(5.6, 2.8, 0.5), color=(68, 76, 86), material="Glass", rot=c_rot, reflectance=0.25))
        items.append(b.part(f"Cons_Arch_N_{i}", pos=c_world(lx, 14.3, -41.8), size=(6.8, 1.2, 1.1), color=(232, 230, 224), material="Limestone", rot=c_rot))
        items.append(b.part("LitCapableWindow", pos=c_world(lx, 28.5, -40.3), size=(4.4, 15.0, 0.5), color=(46, 52, 60), material="Glass", rot=c_rot, reflectance=0.2, can_collide=False))

    # East facade arched portals & tall concert-hall windows (between the 8 piers at lz = -39..+39)
    for i in range(7):
        lz = -33.4 + i * 11.14
        items.append(b.part(f"Cons_Door_E_{i}", pos=c_world(33.4, 5.2, lz), size=(0.5, 10.4, 5.8), color=(58, 44, 34), material="Wood", rot=c_rot))
        items.append(b.part(f"Cons_Fan_E_{i}", pos=c_world(33.4, 12.2, lz), size=(0.5, 2.8, 5.8), color=(68, 76, 86), material="Glass", rot=c_rot, reflectance=0.25))
        items.append(b.part(f"Cons_Arch_E_{i}", pos=c_world(33.8, 14.3, lz), size=(1.1, 1.2, 7.0), color=(232, 230, 224), material="Limestone", rot=c_rot))
        items.append(b.part("LitCapableWindow", pos=c_world(32.3, 28.5, lz), size=(0.5, 15.0, 4.6), color=(46, 52, 60), material="Glass", rot=c_rot, reflectance=0.2, can_collide=False))

    # Classical North Portico Pediment Ornament
    items.append(b.wedge("Cons_PedimentL", pos=c_world(-11.0, 46.8, -43.2), size=(2.2, 6.2, 22.0), color=(232, 230, 224), material="Limestone", rot=rot_xyz(0, c_yaw - math.pi / 2.0, 0)))
    items.append(b.wedge("Cons_PedimentR", pos=c_world(11.0, 46.8, -43.2), size=(2.2, 6.2, 22.0), color=(232, 230, 224), material="Limestone", rot=rot_xyz(0, c_yaw + math.pi / 2.0, 0)))

    # --- 3. Main Post Office Portico Details (World X = -146..-72, Z = -40.5, Y = 0..24) ---
    for i in range(6):
        px = -140.0 + i * 12.0
        items.append(b.part(f"Post_Arch_{i}", pos=(px, 21.8, -40.3), size=(8.4, 3.6, 1.8), color=(166, 156, 144), material="Sandstone"))
        items.append(b.part(f"Post_Keystone_{i}", pos=(px, 22.2, -39.2), size=(1.8, 2.6, 1.2), color=(188, 180, 168), material="Limestone"))
        items.append(b.part(f"Post_Frieze_{i}", pos=(px, 24.4, -39.6), size=(11.6, 1.4, 1.4), color=(178, 170, 158), material="Limestone"))
        items.append(
            b.part(
                f"Post_Lamp_{i}",
                pos=(px, 16.5, -43.5),
                size=(1.1, 1.4, 1.1),
                color=(158, 126, 62),
                material="Metal",
                can_collide=False,
                children=[b.point_light(color=(255, 212, 138), brightness=1.8, light_range=28.0, enabled=False)],
            )
        )

    return b.folder("ArchitecturalDetails", items)
