
import bpy
import math
import mathutils

# ============================================================
# EVEN MODULAR LUNCHBOX — FINAL COMPLETE SCRIPT
# Blender 3.x / 4.x compatible
#
# Includes:
# - Flat-lay components (non-overlapping)
# - Tray variants by type
# - Assembled lunchbox at top-right
# - Color palette matched to prior reference
# - EVEN logo plaque and lid branding
# - Labels for parts and tray variants
# - Orthographic camera for clean presentation
#
# Units: millimeters (display)
# Internal modeling units: meters
# ============================================================


# ------------------------------------------------------------
# MAIN DIMENSIONS (mm)
# ------------------------------------------------------------
L = 220.0
W = 145.0
R = 14.0

WALL = 2.4
BASE_H = 55.0
BASE_FLOOR = 3.0

GUIDE_H = 13.0
GUIDE_T = 3.0

SLIDER_H = 40.0
SLIDER_T = 2.4

INNER_TRAY_H = 16.0
INNER_TRAY_T = 2.0

GASKET_H = 3.0
GASKET_T = 3.2

LID_H = 12.0
LID_OVERHANG = 3.0

TRAY_L = 150.0
TRAY_W = 100.0
TRAY_H = 28.0
TRAY_WALL = 2.0

CLIP_L = 34.0
CLIP_W = 14.0
CLIP_H = 22.0


# ------------------------------------------------------------
# LAYOUT (mm) — guaranteed non-overlap
# ------------------------------------------------------------
# Main flat-lay components
COMP_X = [-390.0, -120.0, 150.0]
COMP_Y_TOP = 245.0
COMP_Y_BOTTOM = 45.0

# Assembled unit
ASM_X = 430.0
ASM_Y = 245.0

# Clips
CLIP1_X = 395.0
CLIP2_X = 465.0
CLIP_Y = 70.0

# Tray variants
TRAY_XS = [-400.0, -200.0, 0.0, 200.0, 400.0]
TRAY_Y = -190.0

GROUND_X = 1220.0
GROUND_Y = 820.0


# ------------------------------------------------------------
# HELPERS
# ------------------------------------------------------------
def mm(v):
    return v / 1000.0

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    # remove unused datablocks where possible
    for datablocks in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.materials,
        bpy.data.cameras,
        bpy.data.lights,
        bpy.data.fonts
    ):
        for block in list(datablocks):
            if getattr(block, "users", 1) == 0:
                try:
                    datablocks.remove(block)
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

    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'BLENDER_WORKBENCH'):
        try:
            scene.render.engine = eng
            print("Render engine:", eng)
            break
        except:
            pass

    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100

def active(obj):
    bpy.context.view_layer.objects.active = obj

def apply_transform(obj):
    active(obj)
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.select_set(False)

def make_material(name, rgba, roughness=0.6, metallic=0.0, specular=0.4):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)

    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")

    if bsdf:
        try:
            bsdf.inputs["Base Color"].default_value = rgba
        except:
            pass
        try:
            bsdf.inputs["Roughness"].default_value = roughness
        except:
            pass
        try:
            bsdf.inputs["Metallic"].default_value = metallic
        except:
            pass
        try:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        except:
            try:
                bsdf.inputs["Specular"].default_value = specular
            except:
                pass
    return mat

def set_mat(obj, material):
    if hasattr(obj.data, "materials"):
        if len(obj.data.materials) == 0:
            obj.data.materials.append(material)
        else:
            obj.data.materials[0] = material

def rounded_box(name, dims, loc, radius=5.0, segments=5):
    bpy.ops.mesh.primitive_cube_add(
        location=(mm(loc[0]), mm(loc[1]), mm(loc[2]))
    )
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = tuple(mm(v) for v in dims)
    apply_transform(obj)

    bev = obj.modifiers.new("Bevel", 'BEVEL')
    bev.width = mm(min(radius, dims[0] / 4.0, dims[1] / 4.0, dims[2] / 3.0))
    bev.segments = segments
    try:
        bev.limit_method = 'ANGLE'
    except:
        pass

    active(obj)
    try:
        bpy.ops.object.modifier_apply(modifier=bev.name)
    except:
        pass
    return obj

def boolean_diff(target, cutter):
    mod = target.modifiers.new("Boolean", 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    try:
        mod.solver = 'EXACT'
    except:
        pass

    active(target)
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
        ox - 2 * wall,
        oy - 2 * wall,
        oz - floor + 4.0
    )

    cutter = rounded_box(
        name + "_CUT",
        inner,
        (loc[0], loc[1], loc[2] + floor + 2.0),
        max(2.0, radius - wall)
    )
    boolean_diff(outer, cutter)
    return outer

def rectangular_ring(name, dims, thickness, loc, radius):
    ox, oy, oz = dims
    outer = rounded_box(name, dims, loc, radius)

    cutter = rounded_box(
        name + "_CUT",
        (ox - 2 * thickness, oy - 2 * thickness, oz + 4.0),
        loc,
        max(2.0, radius - thickness)
    )
    boolean_diff(outer, cutter)
    return outer

def divider(name, length, thickness, height, loc, axis='Y'):
    dims = (thickness, length, height) if axis == 'Y' else (length, thickness, height)
    obj = rounded_box(name, dims, loc, radius=0.7, segments=3)
    return obj

def look_at(obj, target):
    direction = mathutils.Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

def add_text_object(name, text, loc, size=10.0, extrude=0.6, depth_axis='Z'):
    bpy.ops.object.text_add(location=(mm(loc[0]), mm(loc[1]), mm(loc[2])))
    obj = bpy.context.object
    obj.name = name
    obj.data.body = text
    obj.data.size = mm(size)
    obj.data.extrude = mm(extrude)
    obj.data.align_x = 'CENTER'
    obj.data.align_y = 'CENTER'

    # Default lay-flat orientation
    if depth_axis == 'Z':
        obj.rotation_euler = (0, 0, 0)
    elif depth_axis == 'TOP':
        # text laying on top of product
        obj.rotation_euler = (0, 0, 0)
    return obj

def add_flat_label(name, text, x, y, z=1.2, size=11.0):
    bpy.ops.object.text_add(location=(mm(x), mm(y), mm(z)))
    obj = bpy.context.object
    obj.name = name
    obj.data.body = text
    obj.data.size = mm(size)
    obj.data.extrude = mm(0.1)
    obj.data.align_x = 'CENTER'
    obj.data.align_y = 'CENTER'
    obj.rotation_euler = (0, 0, 0)
    return obj

def add_logo_text_on_top(name, text, x, y, z, size=12.0, extrude=0.8):
    bpy.ops.object.text_add(location=(mm(x), mm(y), mm(z)))
    obj = bpy.context.object
    obj.name = name
    obj.data.body = text
    obj.data.size = mm(size)
    obj.data.extrude = mm(extrude)
    obj.data.align_x = 'CENTER'
    obj.data.align_y = 'CENTER'
    obj.rotation_euler = (0, 0, 0)
    return obj


# ------------------------------------------------------------
# START
# ------------------------------------------------------------
clear_scene()
setup_scene()

# ------------------------------------------------------------
# MATERIALS — matched palette
# ------------------------------------------------------------
IVORY = make_material(
    "Warm_Ivory",
    (0.88, 0.84, 0.75, 1.0),
    roughness=0.60,
    metallic=0.0,
    specular=0.45
)

GREEN = make_material(
    "Sage_Green",
    (0.36, 0.46, 0.32, 1.0),
    roughness=0.67,
    metallic=0.0,
    specular=0.42
)

DARK = make_material(
    "Dark_Gray",
    (0.17, 0.18, 0.17, 1.0),
    roughness=0.52,
    metallic=0.0,
    specular=0.40
)

SILICONE = make_material(
    "Silicone_Green",
    (0.30, 0.40, 0.28, 1.0),
    roughness=0.72,
    metallic=0.0,
    specular=0.35
)

GROUND = make_material(
    "Ground_Mat",
    (0.96, 0.96, 0.95, 1.0),
    roughness=0.96,
    metallic=0.0,
    specular=0.20
)

LABEL = make_material(
    "Label_Dark",
    (0.25, 0.26, 0.25, 1.0),
    roughness=0.45,
    metallic=0.0,
    specular=0.35
)

SAUCE = make_material(
    "SauceCup",
    (0.54, 0.50, 0.44, 1.0),
    roughness=0.50,
    metallic=0.0,
    specular=0.45
)


# ------------------------------------------------------------
# PART FACTORIES
# ------------------------------------------------------------
def build_lower_body(name, x, y, z=None):
    if z is None:
        z = BASE_H / 2.0
    o = open_container(name, (L, W, BASE_H), WALL, BASE_FLOOR, (x, y, z), R)
    set_mat(o, IVORY)
    return o

def build_guide_ring(name, x, y, z=None):
    if z is None:
        z = GUIDE_H / 2.0
    o = rectangular_ring(name, (L - 8, W - 8, GUIDE_H), GUIDE_T, (x, y, z), R - 2)
    set_mat(o, DARK)
    return o

def build_sliding_wall(name, x, y, z=None):
    if z is None:
        z = SLIDER_H / 2.0
    o = rectangular_ring(name, (L - 10, W - 10, SLIDER_H), SLIDER_T, (x, y, z), R - 3)
    set_mat(o, GREEN)
    return o

def build_inner_tray(name, x, y, z=None):
    if z is None:
        z = INNER_TRAY_H / 2.0
    o = open_container(
        name,
        (L - 18, W - 18, INNER_TRAY_H),
        INNER_TRAY_T,
        2.2,
        (x, y, z),
        R - 4
    )
    set_mat(o, IVORY)
    return o

def build_gasket(name, x, y, z=None):
    if z is None:
        z = GASKET_H / 2.0
    o = rectangular_ring(name, (L - 10, W - 10, GASKET_H), GASKET_T, (x, y, z), R - 3)
    set_mat(o, SILICONE)
    return o

def build_lid(name, x, y, z=None, add_logo=True):
    if z is None:
        z = LID_H / 2.0

    lid_obj = rounded_box(name, (L + 6, W + 6, LID_H), (x, y, z), R + 2)
    set_mat(lid_obj, IVORY)

    # top recessed plaque
    plaque = rounded_box(
        name + "_Plaque",
        (64, 24, 1.4),
        (x, y, z + LID_H / 2.0 - 0.7),
        radius=3.0,
        segments=4
    )
    set_mat(plaque, DARK)

    if add_logo:
        logo = add_logo_text_on_top(
            name + "_Logo",
            "EVEN",
            x,
            y,
            z + LID_H / 2.0 + 0.25,
            size=11.0,
            extrude=0.45
        )
        set_mat(logo, IVORY)

    return lid_obj

def build_lock_clip(name, x, y, z=None):
    if z is None:
        z = CLIP_H / 2.0

    outer = rounded_box(name, (CLIP_W, CLIP_L, CLIP_H), (x, y, z), 3.0, 4)
    set_mat(outer, DARK)

    # Optional inner notch
    notch = rounded_box(
        name + "_CUT",
        (CLIP_W + 2.0, CLIP_L - 12.0, CLIP_H - 8.0),
        (x, y, z + 1.0),
        1.5,
        3
    )
    boolean_diff(outer, notch)
    return outer

def tray_shell(name, x, y):
    o = open_container(
        name,
        (TRAY_L, TRAY_W, TRAY_H),
        TRAY_WALL,
        2.5,
        (x, y, TRAY_H / 2.0),
        11.0
    )
    set_mat(o, GREEN)
    return o

def build_tray_1(name, x, y):
    return tray_shell(name, x, y)

def build_tray_2(name, x, y):
    o = tray_shell(name, x, y)
    d = divider(name + "_D1", 88, 2.3, TRAY_H - 5, (x, y, TRAY_H / 2.0 + 1.0), 'Y')
    set_mat(d, GREEN)
    return o

def build_tray_3(name, x, y):
    o = tray_shell(name, x, y)
    d1 = divider(name + "_D1", 88, 2.3, TRAY_H - 5, (x + 18, y, TRAY_H / 2.0 + 1.0), 'Y')
    d2 = divider(name + "_D2", 70, 2.3, TRAY_H - 5, (x - 35, y, TRAY_H / 2.0 + 1.0), 'X')
    set_mat(d1, GREEN)
    set_mat(d2, GREEN)
    return o

def build_tray_4(name, x, y):
    o = tray_shell(name, x, y)
    d1 = divider(name + "_D1", 88, 2.3, TRAY_H - 5, (x, y, TRAY_H / 2.0 + 1.0), 'Y')
    d2 = divider(name + "_D2", 138, 2.3, TRAY_H - 5, (x, y, TRAY_H / 2.0 + 1.0), 'X')
    set_mat(d1, GREEN)
    set_mat(d2, GREEN)
    return o

def build_tray_sauce(name, x, y):
    o = tray_shell(name, x, y)

    d1 = divider(name + "_D1", 88, 2.3, TRAY_H - 5, (x - 18, y, TRAY_H / 2.0 + 1.0), 'Y')
    d2 = divider(name + "_D2", 88, 2.3, TRAY_H - 5, (x + 30, y, TRAY_H / 2.0 + 1.0), 'Y')
    d3 = divider(name + "_D3", 48, 2.3, TRAY_H - 5, (x - 42, y + 12, TRAY_H / 2.0 + 1.0), 'X')
    d4 = divider(name + "_D4", 48, 2.3, TRAY_H - 5, (x - 42, y - 18, TRAY_H / 2.0 + 1.0), 'X')
    for d in (d1, d2, d3, d4):
        set_mat(d, GREEN)

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=mm(20),
        depth=mm(20),
        location=(mm(x + 48), mm(y), mm(10))
    )
    cup = bpy.context.object
    cup.name = name + "_SauceCup"
    set_mat(cup, SAUCE)

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=mm(21.2),
        depth=mm(2.5),
        location=(mm(x + 48), mm(y), mm(20.8))
    )
    cup_lid = bpy.context.object
    cup_lid.name = name + "_SauceCupLid"
    set_mat(cup_lid, DARK)

    return o


# ------------------------------------------------------------
# FLAT-LAY PARTS
# ------------------------------------------------------------
# Top row
build_lid("01_Lid", COMP_X[0], COMP_Y_TOP)
build_gasket("02_Gasket", COMP_X[1], COMP_Y_TOP)
build_inner_tray("03_InnerTray", COMP_X[2], COMP_Y_TOP)

# Bottom row
build_sliding_wall("04_SlidingWall", COMP_X[0], COMP_Y_BOTTOM)
build_guide_ring("05_GuideRing", COMP_X[1], COMP_Y_BOTTOM)
build_lower_body("06_LowerBody", COMP_X[2], COMP_Y_BOTTOM)

# Clips
build_lock_clip("07_LockClip_L", CLIP1_X, CLIP_Y)
build_lock_clip("08_LockClip_R", CLIP2_X, CLIP_Y)


# ------------------------------------------------------------
# TRAY VARIANTS
# ------------------------------------------------------------
build_tray_1("Tray_A_1Comp", TRAY_XS[0], TRAY_Y)
build_tray_2("Tray_B_2Comp", TRAY_XS[1], TRAY_Y)
build_tray_3("Tray_C_3Comp", TRAY_XS[2], TRAY_Y)
build_tray_4("Tray_D_4Comp", TRAY_XS[3], TRAY_Y)
build_tray_sauce("Tray_E_Sauce", TRAY_XS[4], TRAY_Y)


# ------------------------------------------------------------
# ASSEMBLED UNIT
# ------------------------------------------------------------
asm_base = build_lower_body("ASM_LowerBody", ASM_X, ASM_Y, BASE_H / 2.0)

asm_slider_z = BASE_H + SLIDER_H / 2.0 - 8.0
asm_slider = build_sliding_wall("ASM_SlidingWall", ASM_X, ASM_Y, asm_slider_z)

asm_gasket_z = BASE_H + SLIDER_H - 7.0 + GASKET_H / 2.0
asm_gasket = build_gasket("ASM_Gasket", ASM_X, ASM_Y, asm_gasket_z)

asm_lid_z = BASE_H + SLIDER_H - 7.0 + GASKET_H + LID_H / 2.0
asm_lid = build_lid("ASM_Lid", ASM_X, ASM_Y, asm_lid_z, add_logo=True)

build_lock_clip("ASM_Clip_L", ASM_X - L / 2.0 - 7.0, ASM_Y, asm_lid_z - 1.0)
build_lock_clip("ASM_Clip_R", ASM_X + L / 2.0 + 7.0, ASM_Y, asm_lid_z - 1.0)

# Optional center strap on assembled sample
strap = rounded_box(
    "ASM_CenterStrap",
    (22, W + 16, BASE_H + SLIDER_H + LID_H - 2),
    (ASM_X, ASM_Y, (BASE_H + SLIDER_H + LID_H) / 2.0 - 3.0),
    radius=3.0,
    segments=4
)
set_mat(strap, DARK)


# ------------------------------------------------------------
# LABELS
# ------------------------------------------------------------
labels = []

# Main part labels
labels.append(add_flat_label("LBL_01", "Lid", COMP_X[0], COMP_Y_TOP - 95, size=12))
labels.append(add_flat_label("LBL_02", "Silicone Gasket", COMP_X[1], COMP_Y_TOP - 95, size=10))
labels.append(add_flat_label("LBL_03", "Inner Tray", COMP_X[2], COMP_Y_TOP - 95, size=11))

labels.append(add_flat_label("LBL_04", "Sliding Wall", COMP_X[0], COMP_Y_BOTTOM - 95, size=11))
labels.append(add_flat_label("LBL_05", "Guide Ring", COMP_X[1], COMP_Y_BOTTOM - 95, size=11))
labels.append(add_flat_label("LBL_06", "Lower Body", COMP_X[2], COMP_Y_BOTTOM - 95, size=11))

labels.append(add_flat_label("LBL_07", "Lock Clip", CLIP1_X, CLIP_Y - 55, size=10))
labels.append(add_flat_label("LBL_08", "Lock Clip", CLIP2_X, CLIP_Y - 55, size=10))

# Tray labels
tray_names = [
    "1 Compartment",
    "2 Compartment",
    "3 Compartment",
    "4 Compartment",
    "Sauce Tray"
]
for idx, tx in enumerate(TRAY_XS):
    labels.append(add_flat_label(
        f"LBL_TRAY_{idx+1}",
        tray_names[idx],
        tx,
        TRAY_Y - 78,
        size=10
    ))

# Assembled label
labels.append(add_flat_label("LBL_ASM", "Assembled EVEN Lunchbox", ASM_X, ASM_Y - 105, size=12))

# Title
title = add_flat_label("LBL_TITLE", "EVEN MODULAR LUNCHBOX SYSTEM", 0, 360, z=1.2, size=17)
labels.append(title)

for lbl in labels:
    set_mat(lbl, LABEL)


# ------------------------------------------------------------
# ROOT EMPTY
# ------------------------------------------------------------
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
root = bpy.context.object
root.name = "EVEN_MODULUNCH_ROOT"

for obj in list(bpy.context.scene.objects):
    if obj != root and obj.type in {'MESH', 'FONT'}:
        obj.parent = root


# ------------------------------------------------------------
# GROUND
# ------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(
    size=1.0,
    location=(0, 0, mm(-1))
)
ground = bpy.context.object
ground.name = "Ground"
ground.dimensions = (mm(GROUND_X), mm(GROUND_Y), 0)
apply_transform(ground)
set_mat(ground, GROUND)


# ------------------------------------------------------------
# CAMERA — orthographic near top view
# ------------------------------------------------------------
bpy.ops.object.camera_add(
    location=(0, mm(-120), mm(1050))
)
cam = bpy.context.object
cam.name = "Camera"
bpy.context.scene.camera = cam
cam.data.type = 'ORTHO'
cam.data.ortho_scale = mm(1260)
look_at(cam, (0, mm(15), 0))


# ------------------------------------------------------------
# LIGHTS
# ------------------------------------------------------------
bpy.ops.object.light_add(
    type='AREA',
    location=(mm(0), mm(-150), mm(930))
)
key = bpy.context.object
key.name = "Key_Light"
key.data.energy = 1200
key.data.size = mm(900)
look_at(key, (0, 0, 0))

bpy.ops.object.light_add(
    type='AREA',
    location=(mm(-430), mm(230), mm(560))
)
fill = bpy.context.object
fill.name = "Fill_Light"
fill.data.energy = 450
fill.data.size = mm(420)
look_at(fill, (0, 0, 0))

bpy.ops.object.light_add(
    type='AREA',
    location=(mm(430), mm(260), mm(520))
)
rim = bpy.context.object
rim.name = "Rim_Light"
rim.data.energy = 300
rim.data.size = mm(340)
look_at(rim, (0, 0, 0))


# ------------------------------------------------------------
# WORLD
# ------------------------------------------------------------
world = bpy.context.scene.world
if world:
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        try:
            bg.inputs["Color"].default_value = (0.965, 0.965, 0.955, 1.0)
        except:
            pass
        try:
            bg.inputs["Strength"].default_value = 0.8
        except:
            pass


# ------------------------------------------------------------
# FINAL SELECTION
# ------------------------------------------------------------
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.name not in {"Ground", "Camera", "Key_Light", "Fill_Light", "Rim_Light"}:
        obj.select_set(True)

print("")
print("=========================================================")
print("EVEN MODULAR LUNCHBOX — FINAL COMPLETE MODEL GENERATED")
print("=========================================================")
print("Included:")
print("- Flat-lay components")
print("- Tray variants (1, 2, 3, 4, sauce)")
print("- Assembled lunchbox")
print("- EVEN logo")
print("- Color-matched materials")
print("- Labels and clean orthographic presentation")
print("")
print("If not visible in viewport:")
print("1) Move mouse over 3D Viewport")
print("2) Press Home")
print("or View > Frame All")
print("")
# Optional save:
# bpy.ops.wm.save_as_mainfile(filepath='//EVEN_modular_lunchbox_final.blend')
