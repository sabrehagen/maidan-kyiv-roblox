import math
import random
from build_maidan import rot_xyz, transform_local, SHAPE_BALL, SHAPE_BLOCK, SHAPE_CYLINDER

def build_kyiv_streetscape(b, rng) -> str:
    """
    Generates the Kyiv Streetscape including Khreshchatyk Boulevard, Maidan Plazas,
    and Conservatory Lawn with realistic winter details.
    """
    
    # --- Helper Functions ---

    def create_streetlamp(x, z, name_prefix="Lamp"):
        """Creates a historic double-globe cast-iron streetlamp."""
        children = []
        y_base = 0.0
        post_height = 17.0
        globe_y = 16.0
        globe_radius = 0.9  # Diameter 1.8
        
        # 1. Stepped Base
        base1 = b.part(f"{name_prefix}_Base1", pos=(x, 0.5, z), size=(3.0, 1.0, 3.0), color=(40, 40, 40), material="Slate")
        base2 = b.part(f"{name_prefix}_Base2", pos=(x, 1.5, z), size=(2.4, 1.0, 2.4), color=(40, 40, 40), material="Slate")
        base3 = b.part(f"{name_prefix}_Base3", pos=(x, 2.5, z), size=(1.8, 1.0, 1.8), color=(40, 40, 40), material="Slate")
        children.extend([base1, base2, base3])
        
        # 2. Slender Fluted Post
        post = b.cyl_y(f"{name_prefix}_Post", pos=(x, post_height/2 + 2.5, z), radius=0.4, height=post_height, color=(30, 30, 30), material="Metal")
        children.append(post)
        
        # 3. Ornate Twin Arms (Curved)
        # Left Arm
        arm_l_base = b.part(f"{name_prefix}_ArmL_Base", pos=(x - 1.5, globe_y, z), size=(3.0, 0.3, 0.3), color=(30, 30, 30), material="Metal")
        # Right Arm
        arm_r_base = b.part(f"{name_prefix}_ArmR_Base", pos=(x + 1.5, globe_y, z), size=(3.0, 0.3, 0.3), color=(30, 30, 30), material="Metal")
        children.extend([arm_l_base, arm_r_base])
        
        # 4. Frosted Glass Globes with internal PointLights (enabled automatically at dusk/night)
        light_l = b.point_light(color=(255, 220, 150), brightness=1.9, light_range=42.0, enabled=False)
        light_r = b.point_light(color=(255, 220, 150), brightness=1.9, light_range=42.0, enabled=False)
        globe_l = b.part("StreetLampGlobe", pos=(x - 2.3, globe_y + 0.9, z), size=(1.8, 1.8, 1.8), color=(236, 238, 242), material="Glass", transparency=0.35, shape=SHAPE_BALL, children=[light_l])
        globe_r = b.part("StreetLampGlobe", pos=(x + 2.3, globe_y + 0.9, z), size=(1.8, 1.8, 1.8), color=(236, 238, 242), material="Glass", transparency=0.35, shape=SHAPE_BALL, children=[light_r])
        children.extend([globe_l, globe_r])
        
        return b.model(name_prefix, children)

    def create_tree(x, z, name_prefix="Tree"):
        """Creates a snow-dusted bare winter chestnut tree."""
        children = []
        trunk_height = 6.0
        trunk_radius = 0.6
        
        # 1. Trunk
        trunk = b.cyl_y(f"{name_prefix}_Trunk", pos=(x, trunk_height/2, z), radius=trunk_radius, height=trunk_height, color=(60, 40, 20), material="Wood")
        children.append(trunk)
        
        # 2. Primary Limbs (4-5 angled branches)
        num_limbs = rng.randint(4, 5)
        for i in range(num_limbs):
            angle = (i / num_limbs) * math.pi * 2 + rng.uniform(-0.2, 0.2)
            limb_len = rng.uniform(3.0, 5.0)
            limb_y_start = trunk_height * rng.uniform(0.6, 0.9)
            
            # Calculate end position
            lx = x + math.cos(angle) * limb_len
            lz = z + math.sin(angle) * limb_len
            ly = limb_y_start + rng.uniform(1.0, 2.0)
            
            # Create limb using a rotated block or cylinder approximation
            # Using a block for easier rotation control in simple builder
            mid_x = (x + lx) / 2
            mid_y = (limb_y_start + ly) / 2
            mid_z = (z + lz) / 2
            
            # Calculate rotation
            dy = ly - limb_y_start
            dx = lx - x
            dz = lz - z
            length = math.sqrt(dx*dx + dy*dy + dz*dz)
            if length < 0.1: continue
            
            # Orient branch cleanly from trunk outward and upward
            yaw = math.atan2(dx, dz)
            pitch = math.atan2(math.sqrt(dx*dx + dz*dz), max(0.2, dy))
            limb = b.part(f"{name_prefix}_Limb{i}", pos=(mid_x, mid_y, mid_z), size=(0.36, length, 0.36), color=(62, 46, 32), material="Wood", rot=rot_xyz(pitch, yaw, 0), can_collide=False)
            children.append(limb)
            
            # 3. Secondary Twigs & Snow Caps
            num_twigs = rng.randint(2, 3)
            for j in range(num_twigs):
                twig_angle = angle + rng.uniform(-0.5, 0.5)
                twig_len = rng.uniform(1.4, 2.6)
                twig_start_dist = limb_len * rng.uniform(0.55, 0.95)
                
                tx = x + math.cos(twig_angle) * (twig_start_dist + twig_len * 0.4)
                tz = z + math.sin(twig_angle) * (twig_start_dist + twig_len * 0.4)
                ty = limb_y_start + (ly - limb_y_start) * (twig_start_dist/limb_len) + rng.uniform(0.5, 1.4)
                
                twig = b.part(f"{name_prefix}_Twig{i}_{j}", pos=(tx, ty, tz), size=(0.14, twig_len, 0.14), color=(68, 52, 38), material="Wood", rot=rot_xyz(rng.uniform(-0.6, 0.6), twig_angle, rng.uniform(-0.4, 0.4)), can_collide=False)
                children.append(twig)
                
                # Snow Cap
                snow_cap = b.part(f"{name_prefix}_Snow{i}_{j}", pos=(tx, ty + twig_len * 0.35, tz), size=(0.45, 0.14, 0.45), color=(226, 232, 240), material="Snow", shape=SHAPE_BLOCK, can_collide=False)
                children.append(snow_cap)

        # 4. Tree Pit Curb
        curb = b.part(f"{name_prefix}_Curb", pos=(x, 0.3, z), size=(2.5, 0.6, 2.5), color=(150, 150, 150), material="Granite", shape=SHAPE_BLOCK)
        children.append(curb)
        
        return b.model(name_prefix, children)

    def create_bench(x, z, rot_y=0.0, name_prefix="Bench", y_base=0.0):
        """Creates a cast-iron and dark-timber park bench."""
        children = []
        r = rot_xyz(0, rot_y, 0)
        seat = b.part(f"{name_prefix}_Seat", pos=(x, y_base + 1.5, z), size=(5.0, 0.28, 1.6), color=(82, 54, 30), material="WoodPlanks", rot=r)
        back = b.part(f"{name_prefix}_Back", pos=transform_local((x, y_base, z), rot_y, 0, 2.4, -0.7), size=(5.0, 1.6, 0.24), color=(82, 54, 30), material="WoodPlanks", rot=r)
        for idx, (lx, lz) in enumerate([(-2.0, -0.55), (2.0, -0.55), (-2.0, 0.55), (2.0, 0.55)]):
            children.append(b.part(f"{name_prefix}_Leg{idx}", pos=transform_local((x, y_base, z), rot_y, lx, 0.75, lz), size=(0.28, 1.5, 0.28), color=(34, 36, 40), material="Metal", rot=r))
        for idx, lx in enumerate((-2.45, 2.45)):
            children.append(b.part(f"{name_prefix}_Arm{idx}", pos=transform_local((x, y_base, z), rot_y, lx, 2.0, 0), size=(0.2, 0.9, 1.6), color=(34, 36, 40), material="Metal", rot=r))
        children.extend([seat, back])
        return b.model(name_prefix, children)

    def create_bollard(x, z, name_prefix="Bollard"):
        """Creates a dark-iron sidewalk bollard."""
        children = []
        post = b.cyl_y(f"{name_prefix}_Post", pos=(x, 1.5, z), radius=0.2, height=3.0, color=(30, 30, 30), material="Metal")
        base = b.part(f"{name_prefix}_Base", pos=(x, 0.5, z), size=(0.8, 1.0, 0.8), color=(30, 30, 30), material="Metal")
        children.extend([post, base])
        return b.model(name_prefix, children)

    def create_bin(x, z, name_prefix="Bin"):
        """Creates a dark-green Kyiv street litter bin."""
        children = []
        body = b.part(f"{name_prefix}_Body", pos=(x, 2.0, z), size=(1.2, 4.0, 1.2), color=(20, 60, 20), material="Plastic")
        lid = b.part(f"{name_prefix}_Lid", pos=(x, 4.2, z), size=(1.4, 0.4, 1.4), color=(20, 60, 20), material="Plastic")
        children.extend([body, lid])
        return b.model(name_prefix, children)

    def create_trolley_pole(x, z, name_prefix="Pole"):
        """Creates a trolleybus overhead catenary pole."""
        children = []
        # Main Pole
        pole = b.cyl_y(f"{name_prefix}_Pole", pos=(x, 12.0, z), radius=0.4, height=24.0, color=(80, 80, 80), material="Metal")
        children.append(pole)
        
        # Cross Span
        span = b.part(f"{name_prefix}_Span", pos=(x, 22.0, z), size=(12.0, 0.3, 0.3), color=(80, 80, 80), material="Metal")
        children.append(span)
        
        # Insulators/Connectors
        conn1 = b.part(f"{name_prefix}_Conn1", pos=(x - 5.0, 21.5, z), size=(0.5, 1.0, 0.5), color=(100, 100, 100), material="Metal")
        conn2 = b.part(f"{name_prefix}_Conn2", pos=(x + 5.0, 21.5, z), size=(0.5, 1.0, 0.5), color=(100, 100, 100), material="Metal")
        children.extend([conn1, conn2])
        
        return b.model(name_prefix, children)

    # --- Main Construction ---
    
    items = []
    
    # 1. Streetlamps (~22 total)
    # Khreshchatyk Sidewalks
    khresh_x_coords = [-180, -130, -80, -30, 20, 70, 125, 175, 225, 275]
    for x in khresh_x_coords:
        items.append(create_streetlamp(x, -34.0, f"Lamp_Khresh_L_{x}"))
        items.append(create_streetlamp(x, 34.0, f"Lamp_Khresh_R_{x}"))
        
    # North Plaza Perimeter
    north_plaza_coords = [(-46, -90), (46, -90), (-46, -155), (46, -155)]
    for i, (x, z) in enumerate(north_plaza_coords):
        items.append(create_streetlamp(x, z, f"Lamp_NP_{i}"))
        
    # South Plaza Edges
    south_plaza_coords = [(-62, 110), (68, 110)]
    for i, (x, z) in enumerate(south_plaza_coords):
        items.append(create_streetlamp(x, z, f"Lamp_SP_{i}"))

    # 2. Trolleybus Catenary Poles & Wires
    trolley_x_coords = [-150, -60, 30, 120, 210, 300, 390]
    for x in trolley_x_coords:
        items.append(create_trolley_pole(x, -32.5, f"Trolley_Pole_L_{x}"))
        items.append(create_trolley_pole(x, 32.5, f"Trolley_Pole_R_{x}"))
        
    # Wires (Longitudinal)
    # Left Wire (Z = -22.5)
    wire_l = b.part("Wire_Khresh_L", pos=(0, 17.5, -22.5), size=(800, 0.1, 0.1), color=(20, 20, 20), material="Metal", can_collide=False)
    items.append(wire_l)
    # Right Wire (Z = +22.5)
    wire_r = b.part("Wire_Khresh_R", pos=(0, 17.5, 22.5), size=(800, 0.1, 0.1), color=(20, 20, 20), material="Metal", can_collide=False)
    items.append(wire_r)
    
    # Cross-span overhead support wires connecting opposite poles across Khreshchatyk
    for x in trolley_x_coords:
        items.append(b.part(f"Wire_Cross_{x}", pos=(x, 18.2, 0.0), size=(0.1, 0.1, 65.0), color=(32, 34, 38), material="Metal", can_collide=False))

    # 3. Winter Chestnut Trees (~16 trees)
    # Conservatory Winter Lawn (X = -114..-72, Z = 54..102)
    # Place 4 trees in a row
    conserv_x = [-114, -93, -72, -93] # Spread out
    conserv_z = [54, 54, 54, 80]
    for i, (x, z) in enumerate(zip(conserv_x, conserv_z)):
        items.append(create_tree(x, z, f"Tree_Cons_{i}"))
        
    # Khreshchatyk Chestnut Allee (Z = -38.5)
    allee_x = [-160, -105, 140, 200, 260]
    for i, x in enumerate(allee_x):
        items.append(create_tree(x, -38.5, f"Tree_Allee_{i}"))
        
    # Instytutska Hillside (X = 165..220, Z = 185..245)
    hill_x = [165, 190, 220, 190]
    hill_z = [185, 185, 185, 220]
    for i, (x, z) in enumerate(zip(hill_x, hill_z)):
        items.append(create_tree(x, z, f"Tree_Hill_{i}"))

    # 4. Street Furniture
    
    # Benches
    # North Plaza Fountains
    items.append(create_bench(-30, -100, 0, "Bench_NP_1"))
    items.append(create_bench(30, -100, 0, "Bench_NP_2"))
    items.append(create_bench(-30, -130, 0, "Bench_NP_3"))
    items.append(create_bench(30, -130, 0, "Bench_NP_4"))
    
    # Conservatory Lawn
    items.append(create_bench(-93, 65, 0, "Bench_Cons_1"))
    items.append(create_bench(-93, 90, 0, "Bench_Cons_2"))
    
    # Hotel Ukraine Esplanade (elevated plateau at Y=36.6, Z=294)
    items.append(create_bench(-12, 294.0, 0.0, "Bench_Hotel_1", y_base=36.6))
    items.append(create_bench(56, 294.0, 0.0, "Bench_Hotel_2", y_base=36.6))
    
    # Bollards
    # Separating Khreshchatyk curb from sidewalks
    bollard_x = [-180, -130, -80, -30, 20, 70, 125, 175, 225, 275]
    for x in bollard_x:
        items.append(create_bollard(x, -36.0, f"Bollard_Khresh_L_{x}"))
        items.append(create_bollard(x, 36.0, f"Bollard_Khresh_R_{x}"))
        
    # Near Metro Entrance / Bus Station
    items.append(create_bollard(-50, 110, "Bollard_Metro_1"))
    items.append(create_bollard(-40, 110, "Bollard_Metro_2"))
    items.append(create_bollard(50, 110, "Bollard_Metro_3"))
    items.append(create_bollard(60, 110, "Bollard_Metro_4"))
    
    # Litter Bins
    items.append(create_bin(-50, 105, "Bin_Metro_1"))
    items.append(create_bin(50, 105, "Bin_Metro_2"))
    items.append(create_bin(-30, -105, "Bin_NP_1"))
    items.append(create_bin(30, -105, "Bin_NP_2"))

    return b.folder("KyivStreetscape", items)
