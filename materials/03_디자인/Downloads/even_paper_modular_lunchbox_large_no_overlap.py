
import bpy
import math
import mathutils

# ============================================================
# EVEN PAPER MODULAR LUNCHBOX — FINAL BLENDER MODEL
# Blender 3.x / 4.x compatible
#
# Concept:
# - Disposable molded-fiber / paper lunchbox
# - No separate plastic clips
# - Integrated snap-fit rim / tab geometry
# - Modular stackable trays
# - 1 / 2 / 3 / 4-compartment + sauce-cup tray
# - Exploded view + assembled view
# - EVEN logo
#
# Units shown as millimeters
# Internal modeling units: meters
# ============================================================


# ------------------------------------------------------------
# PRODUCT DIMENSIONS (mm)
# ------------------------------------------------------------
L = 220.0
W = 145.0
CORNER_R = 15.0

TRAY_H = 34.0
TRAY_WALL = 3.0
TRAY_FLOOR = 2.5

LID_H = 10.0
LID_OVERHANG = 3.0

RIM_H = 4.0
RIM_T = 4.0

SNAP_TAB_W = 18.0
SNAP_TAB_H = 5.0
SNAP_TAB_D = 3.0

DIVIDER_T = 2.8

SAUCE_R = 19.0
SAUCE_H = 22.0

# ------------------------------------------------------------
# LAYOUT — LARGE / GUARANTEED NON-OVERLAP
# ------------------------------------------------------------
# 실제 제품 치수는 그대로 유지하고,
# 화면 구성만 더 크게 보이도록 재배치합니다.

# exploded stack — upper left
EXP_X = -245.0
EXP_Y = 165.0
EXP_GAP = 38.0

# assembled unit — upper right, fully isolated
ASM_X = 245.0
ASM_Y = 165.0

# tray variants — 3 + 2 grid
TRAY_ROW1_XS = [-270.0, 0.0, 270.0]
TRAY_ROW1_Y = -145.0

TRAY_ROW2_XS = [-135.0, 135.0]
TRAY_ROW2_Y = -345.0

# board
GROUND_W = 900.0
GROUND_H = 850.0


# ============================================================
# HELPERS
# ============================================================

def mm(v):
    return v / 1000.0

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

def set_render_engine(scene):
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'BLENDER_WORKBENCH'):
        try:
            scene.render.engine = eng
            print("Render engine:", eng)
            return
        except:
            pass

def setup_scene():
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    try:
        scene.unit_settings.length_unit = 'MILLIMETERS'
    except:
        pass

    set_render_engine(scene)

    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1700
    scene.render.resolution_percentage = 100

def apply_transform(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.select_set(False)

def make_material(name, base_color, roughness=0.75, noise=False):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)

    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    for n in list(nodes):
        nodes.remove(n)

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness

    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    except:
        try:
            bsdf.inputs["Specular"].default_value = 0.22
        except:
            pass

    if noise:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 70
        tex.inputs["Detail"].default_value = 3
        tex.inputs["Roughness"].default_value = 0.7

        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.12
        bump.inputs["Distance"].default_value = 0.0025

        links.new(tex.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (
            max(base_color[0]-0.06, 0),
            max(base_color[1]-0.06, 0),
            max(base_color[2]-0.06, 0),
            1
        )
        ramp.color_ramp.elements[1].color = (
            min(base_color[0]+0.03, 1),
            min(base_color[1]+0.03, 1),
            min(base_color[2]+0.03, 1),
            1
        )
        links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def assign_mat(obj, mat):
    if hasattr(obj.data, "materials"):
        obj.data.materials.clear()
        obj.data.materials.append(mat)

def rounded_box(name, dims, loc=(0,0,0), radius=6.0, segments=6):
    bpy.ops.mesh.primitive_cube_add(
        location=(mm(loc[0]), mm(loc[1]), mm(loc[2]))
    )
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = tuple(mm(v) for v in dims)
    apply_transform(obj)

    bevel = obj.modifiers.new("Bevel", 'BEVEL')
    bevel.width = mm(min(radius, dims[0]/4, dims[1]/4, dims[2]/3))
    bevel.segments = segments
    try:
        bevel.limit_method = 'ANGLE'
    except:
        pass

    bpy.context.view_layer.objects.active = obj
    try:
        bpy.ops.object.modifier_apply(modifier=bevel.name)
    except:
        pass

    return obj

def boolean_diff(target, cutter):
    mod = target.modifiers.new("Boolean", "BOOLEAN")
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    try:
        mod.solver = 'EXACT'
    except:
        pass

    bpy.context.view_layer.objects.active = target
    target.select_set(True)

    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
    except:
        pass

    try:
        bpy.data.objects.remove(cutter, do_unlink=True)
    except:
        pass

def open_container(name, dims, wall, floor, loc, radius):
    ox, oy, oz = dims

    outer = rounded_box(name, dims, loc, radius)

    inner = (
        ox - 2*wall,
        oy - 2*wall,
        oz - floor + 5.0
    )

    cutter = rounded_box(
        name + "_CUT",
        inner,
        (
            loc[0],
            loc[1],
            loc[2] + floor + 2.5
        ),
        max(3.0, radius-wall)
    )

    boolean_diff(outer, cutter)
    return outer

def ring(name, outer_dims, thickness, loc, radius):
    ox, oy, oz = outer_dims

    outer = rounded_box(name, outer_dims, loc, radius)

    cutter = rounded_box(
        name + "_CUT",
        (
            ox - 2*thickness,
            oy - 2*thickness,
            oz + 4.0
        ),
        loc,
        max(2.0, radius-thickness)
    )

    boolean_diff(outer, cutter)
    return outer

def add_divider(name, length, height, loc, axis='Y'):
    dims = (
        DIVIDER_T, length, height
    ) if axis == 'Y' else (
        length, DIVIDER_T, height
    )

    d = rounded_box(
        name,
        dims,
        loc,
        radius=1.2,
        segments=3
    )
    return d

def look_at(obj, target):
    direction = mathutils.Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z','Y').to_euler()

def add_logo(name, x, y, z, size=12.0, extrude=0.25):
    bpy.ops.object.text_add(
        location=(mm(x), mm(y), mm(z))
    )

    obj = bpy.context.object
    obj.name = name
    obj.data.body = "EVEN"
    obj.data.size = mm(size)
    obj.data.align_x = 'CENTER'
    obj.data.align_y = 'CENTER'
    obj.data.extrude = mm(extrude)

    return obj


# ============================================================
# MATERIALS
# ============================================================

clear_scene()
setup_scene()

# molded pulp tone
PAPER = make_material(
    "Molded_Paper",
    (0.92, 0.90, 0.86, 1.0),
    roughness=0.88,
    noise=True
)

PAPER_LIGHT = make_material(
    "Paper_Light",
    (0.96, 0.95, 0.92, 1.0),
    roughness=0.84,
    noise=True
)

LOGO = make_material(
    "Logo",
    (0.16, 0.17, 0.18, 1.0),
    roughness=0.52,
    noise=False
)

GROUND = make_material(
    "PPT_Background",
    (240/255, 243/255, 248/255, 1.0),
    roughness=1.0,
    noise=False
)


# ============================================================
# SNAP-FIT DETAILS
# ============================================================

def add_snap_tabs(prefix, x, y, z, outer_L=L, outer_W=W):
    """
    Integrated paper snap features — molded rim tabs.
    Not separate clips.
    """
    tabs = []

    positions = [
        (x - outer_L*0.28, y + outer_W/2 + 1.5, z),
        (x + outer_L*0.28, y + outer_W/2 + 1.5, z),
        (x - outer_L*0.28, y - outer_W/2 - 1.5, z),
        (x + outer_L*0.28, y - outer_W/2 - 1.5, z)
    ]

    for i, p in enumerate(positions):
        tab = rounded_box(
            f"{prefix}_SnapTab_{i+1}",
            (SNAP_TAB_W, SNAP_TAB_D, SNAP_TAB_H),
            p,
            radius=1.0,
            segments=3
        )
        assign_mat(tab, PAPER)
        tabs.append(tab)

    return tabs


# ============================================================
# PAPER TRAY FACTORIES
# ============================================================

def build_tray_shell(name, x, y, z=TRAY_H/2):
    tray = open_container(
        name,
        (L, W, TRAY_H),
        TRAY_WALL,
        TRAY_FLOOR,
        (x, y, z),
        CORNER_R
    )
    assign_mat(tray, PAPER)

    # upper reinforcement rim
    rim = ring(
        name + "_Rim",
        (L+2, W+2, RIM_H),
        RIM_T,
        (x, y, z + TRAY_H/2 - RIM_H/2 + 0.8),
        CORNER_R+1
    )
    assign_mat(rim, PAPER)

    add_snap_tabs(
        name,
        x, y,
        z + TRAY_H/2 - 2.0
    )

    return tray

def build_tray_1(name, x, y, z=TRAY_H/2):
    return build_tray_shell(name, x, y, z)

def build_tray_2(name, x, y, z=TRAY_H/2):
    tray = build_tray_shell(name, x, y, z)

    d = add_divider(
        name + "_Divider",
        W - 14,
        TRAY_H - 6,
        (x, y, z+1),
        'Y'
    )
    assign_mat(d, PAPER)
    return tray

def build_tray_3(name, x, y, z=TRAY_H/2):
    tray = build_tray_shell(name, x, y, z)

    d1 = add_divider(
        name + "_DividerV",
        W - 14,
        TRAY_H - 6,
        (x+22, y, z+1),
        'Y'
    )

    d2 = add_divider(
        name + "_DividerH",
        72,
        TRAY_H - 6,
        (x-38, y+13, z+1),
        'X'
    )

    assign_mat(d1, PAPER)
    assign_mat(d2, PAPER)
    return tray

def build_tray_4(name, x, y, z=TRAY_H/2):
    tray = build_tray_shell(name, x, y, z)

    d1 = add_divider(
        name + "_DividerV",
        W - 14,
        TRAY_H - 6,
        (x, y, z+1),
        'Y'
    )

    d2 = add_divider(
        name + "_DividerH",
        L - 18,
        TRAY_H - 6,
        (x, y, z+1),
        'X'
    )

    assign_mat(d1, PAPER)
    assign_mat(d2, PAPER)
    return tray

def build_tray_sauce(name, x, y, z=TRAY_H/2):
    tray = build_tray_shell(name, x, y, z)

    # three main dividers
    d1 = add_divider(
        name + "_DividerV",
        W - 14,
        TRAY_H - 6,
        (x+20, y, z+1),
        'Y'
    )
    assign_mat(d1, PAPER)

    # sauce cup
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=mm(SAUCE_R),
        depth=mm(SAUCE_H),
        location=(
            mm(x+62),
            mm(y-5),
            mm(SAUCE_H/2 + 2)
        )
    )
    cup = bpy.context.object
    cup.name = name + "_SauceCup"
    assign_mat(cup, PAPER_LIGHT)

    return tray


# ============================================================
# PAPER LID
# ============================================================

def build_lid(name, x, y, z=LID_H/2):
    lid = rounded_box(
        name,
        (
            L + 2*LID_OVERHANG,
            W + 2*LID_OVERHANG,
            LID_H
        ),
        (x,y,z),
        CORNER_R+2,
        6
    )
    assign_mat(lid, PAPER_LIGHT)

    # shallow underside snap ring
    underside = ring(
        name + "_Underside_Ring",
        (L-4, W-4, 4.0),
        3.0,
        (x,y,z-LID_H/2-1.2),
        CORNER_R-1
    )
    assign_mat(underside, PAPER_LIGHT)

    logo = add_logo(
        name + "_Logo",
        x,y,z+LID_H/2+0.6,
        size=13.5,
        extrude=0.25
    )
    assign_mat(logo, LOGO)

    return lid


# ============================================================
# EXPLODED VIEW — LEFT
# ============================================================

exp_base_z = TRAY_H/2

# bottom tray
build_tray_1(
    "EXP_Tray_1",
    EXP_X,
    EXP_Y,
    exp_base_z
)

# second tray
z2 = TRAY_H + EXP_GAP + TRAY_H/2
build_tray_2(
    "EXP_Tray_2",
    EXP_X,
    EXP_Y,
    z2
)

# third tray
z3 = z2 + TRAY_H + EXP_GAP
build_tray_1(
    "EXP_Tray_3",
    EXP_X,
    EXP_Y,
    z3
)

# lid
lid_z = z3 + TRAY_H/2 + EXP_GAP + LID_H/2
build_lid(
    "EXP_Lid",
    EXP_X,
    EXP_Y,
    lid_z
)


# ============================================================
# ASSEMBLED VIEW — RIGHT
# ============================================================

# 3 stacked trays
a1_z = TRAY_H/2
a2_z = TRAY_H + TRAY_H/2 - 2.0
a3_z = 2*TRAY_H + TRAY_H/2 - 4.0

build_tray_1("ASM_Tray_1", ASM_X, ASM_Y, a1_z)
build_tray_2("ASM_Tray_2", ASM_X, ASM_Y, a2_z)
build_tray_1("ASM_Tray_3", ASM_X, ASM_Y, a3_z)

build_lid(
    "ASM_Lid",
    ASM_X,
    ASM_Y,
    3*TRAY_H - 5.0 + LID_H/2
)


# ============================================================
# TRAY VARIANTS — 3 + 2 GRID, NON-OVERLAP
# ============================================================

# first row
build_tray_1("Tray_A_1Comp", TRAY_ROW1_XS[0], TRAY_ROW1_Y)
build_tray_2("Tray_B_2Comp", TRAY_ROW1_XS[1], TRAY_ROW1_Y)
build_tray_3("Tray_C_3Comp", TRAY_ROW1_XS[2], TRAY_ROW1_Y)

# second row
build_tray_4("Tray_D_4Comp", TRAY_ROW2_XS[0], TRAY_ROW2_Y)
build_tray_sauce("Tray_E_Sauce", TRAY_ROW2_XS[1], TRAY_ROW2_Y)


# ============================================================
# GROUND / BACKDROP
# ============================================================

bpy.ops.mesh.primitive_plane_add(
    size=1,
    location=(0,0,mm(-1))
)

ground = bpy.context.object
ground.name = "Background_Plane"
ground.dimensions = (
    mm(GROUND_W),
    mm(GROUND_H),
    0
)
apply_transform(ground)
assign_mat(ground, GROUND)


# ============================================================
# CAMERA
# ============================================================

bpy.ops.object.camera_add(
    location=(
        mm(0),
        mm(-250),
        mm(1120)
    )
)

cam = bpy.context.object
cam.name = "Camera"
bpy.context.scene.camera = cam
cam.data.type = 'ORTHO'

# Smaller ortho scale = larger objects in frame.
# The widened layout keeps all objects separated.
cam.data.ortho_scale = mm(900)

look_at(
    cam,
    (
        mm(0),
        mm(-55),
        mm(55)
    )
)


# ============================================================
# LIGHTS
# ============================================================

bpy.ops.object.light_add(
    type='AREA',
    location=(
        mm(-260),
        mm(-300),
        mm(900)
    )
)

key = bpy.context.object
key.name = "Key"
key.data.energy = 900
key.data.size = mm(600)
look_at(key, (0,0,mm(80)))

bpy.ops.object.light_add(
    type='AREA',
    location=(
        mm(360),
        mm(180),
        mm(720)
    )
)

fill = bpy.context.object
fill.name = "Fill"
fill.data.energy = 500
fill.data.size = mm(400)
look_at(fill, (0,0,mm(80)))


# ============================================================
# WORLD
# ============================================================

world = bpy.context.scene.world
if world:
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (
            240/255,
            243/255,
            248/255,
            1
        )
        bg.inputs["Strength"].default_value = 0.85


# ============================================================
# ROOT
# ============================================================

bpy.ops.object.empty_add(
    type='PLAIN_AXES',
    location=(0,0,0)
)

root = bpy.context.object
root.name = "EVEN_PAPER_LUNCHBOX_ROOT"

for obj in list(bpy.context.scene.objects):
    if obj != root and obj.name not in {"Camera","Key","Fill","Background_Plane"}:
        if obj.parent is None:
            obj.parent = root


# ============================================================
# FINAL
# ============================================================

print("")
print("====================================================")
print("EVEN PAPER MODULAR LUNCHBOX GENERATED")
print("====================================================")
print("- Molded fiber / paper material")
print("- Integrated snap-fit rim")
print("- 1/2/3/4 compartment trays")
print("- Sauce-cup tray")
print("- Exploded view")
print("- Assembled view")
print("- EVEN logo")
print("- #F0F3F8 presentation background")
print("- Larger on-screen composition")
print("- Non-overlapping 3+2 tray layout")
print("")
print("If not visible:")
print("Move mouse over 3D viewport and press HOME.")
print("")

# Optional save
# bpy.ops.wm.save_as_mainfile(filepath='//EVEN_Paper_Lunchbox.blend')
