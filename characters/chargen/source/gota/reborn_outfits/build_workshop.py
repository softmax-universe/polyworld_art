"""Build the GotA wardrobe from authored modules, game faces and skin.

    blender -b --factory-startup --python-exit-code 1 --python build_workshop.py -- RAW_DIR WARDROBE.blend

Use the raw Chargen assemblies before portable color conversion. Scene switches
reuse one armature and one copy of each authored mesh. Per-scene collections
select outfit parts and the appropriate skin coverage.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render_turnarounds import DECALS, VIEWS, linear, set_pose  # noqa: E402

AXES = [
    ("Front", (1, 0, 0), (0, -1, 0)),
    ("Right", (0, 1, 0), (1, 0, 0)),
    ("Back", (-1, 0, 0), (0, 1, 0)),
]
SLOTS = [
    ("Hair", "Hair"),
    ("Beard", "Beard"),
    ("Headgear", "Headgear"),
    ("Chest", "Tops"),
    ("Jacket", "Outerwear"),
    ("Hand", "Gloves"),
    ("Belt", "Belts"),
    ("Leg", "Legwear"),
    ("Foot", "Footwear"),
    ("Back", "Backs"),
    ("Earring", "Earrings"),
    ("Eyewear", "Eyewear"),
    ("Suspenders", "Suspenders"),
]
COLORS = [2, 4, 3, 5, 6]
BODY = {
    "GotaSkinUpper",
    "GotaSkinLower",
    "GotaHand.Left",
    "GotaHand.Right",
    "GotaFoot.Left",
    "GotaFoot.Right",
}
BASE = ("Head", *DECALS, "Ears_", "Nose_", "GotaSkin", "GotaHand.", "GotaFoot.")


def child(parent, name, color=0):
    c = bpy.data.collections.new(name)
    if color:
        c.color_tag = "COLOR_%02d" % color
    if parent is not None:
        parent.children.link(c)
    return c


def color(rgb):
    return tuple(linear(v) for v in rgb[:3]) + (1.0,)


def read_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(
        filepath=str(path),
        import_pack_images=True,
        disable_bone_shape=True,
        import_select_created_objects=False,
    )
    imported = [o for o in bpy.data.objects if o not in before]
    (arm,) = [o for o in imported if o.type == "ARMATURE"]
    arm.animation_data_clear()
    for p in arm.pose.bones:
        p.matrix_basis.identity()
    assert len(arm.pose.bones) == 22
    objs = {ob.name: ob for ob in imported if ob.type == "MESH"}
    return arm, objs


def bind(ob, target, name, group):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    group.objects.link(ob)
    ob.hide_render = False
    ob.hide_viewport = False
    ob.hide_select = False
    ob.parent = target
    ob.matrix_parent_inverse.identity()
    ob.animation_data_clear()
    mods = [m for m in ob.modifiers if m.type == "ARMATURE"]
    assert len(mods) == 1, (ob.name, mods)
    mods[0].object = target
    mods[0].show_in_editmode = True
    mods[0].show_on_cage = True
    ob.name = name


def matte(m, col):
    m.diffuse_color = col
    if m.node_tree:
        sh = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if sh:
            sh.inputs["Base Color"].default_value = col
            sh.inputs["Roughness"].default_value = 0.88
            sh.inputs["Metallic"].default_value = 0
            sh.inputs["Specular IOR Level"].default_value = 0.13


def adjust_face(o, name, src):
    for m in o.data.materials:
        m.name = f"{name} · {src.split('_')[0]}"
        if not src.startswith(DECALS):
            matte(m, color(m.diffuse_color))
            continue
        for n in m.node_tree.nodes:
            if n.type == "MIX":
                for k in n.inputs:
                    if k.name == "B" and k.type == "RGBA" and not k.is_linked:
                        k.default_value = color(k.default_value)
            if n.type == "TEX_IMAGE":
                img = n.image
                assert img.packed_file, img.name
                img.filepath_raw = "//faces/" + img.name
                m.node_tree.nodes.active = n


def cleanup(ob):
    bpy.data.objects.remove(ob, do_unlink=True)


def load_basics(library):
    rig = None
    master = {}
    for n in ["skin", "hand_left", "hand_right", "foot_left", "foot_right"]:
        arm, objs = read_glb(library / "body" / ("gota_" + n + ".glb"))
        if not rig:
            rig = arm
            rig.name = "CharGen   ·   22 joints"
            rig.data.name = "GotA shared humanoid"
            rig.data.display_type = "STICK"
            rig.show_in_front = True
            rig["Rest pose"] = "Original T-pose"
            rig["Pose"] = "A-pose, upper arms lowered by 35 degrees"
            for c in list(rig.users_collection):
                c.objects.unlink(rig)
        for key, ob in objs.items():
            assert key in BODY, key
            master[key] = ob
            ob.parent = rig
            ob.name = "SOURCE  " + key
            for m in ob.modifiers:
                if m.type == "ARMATURE":
                    m.object = rig
        if arm != rig:
            cleanup(arm)
    assert set(master) == set(BODY)
    return rig, master


def append_authored(folder, mods):
    names = {n for part in mods for n in part["nodes"]}
    # Appending only the selected objects retains the artist's quads, rim loops,
    # poly groups and split normals, without pulling in the old outfit library.
    with bpy.data.libraries.load(str(folder / "hero.blend"), link=False) as (a, b):
        assert names <= set(a.objects), (folder, names - set(a.objects))
        b.objects = sorted(names)
    return dict(zip(sorted(names), b.objects))


def read_wardrobe(arg, slug, number, rig, master, slots, staging):
    name = slug.replace("_", " ").title()
    folder = arg.library / "source/gota" / slug
    arm, imported = read_glb(arg.input / (slug + ".glb"))
    body = child(None, "01   Body   ·   " + name, 8)
    face = child(body, name + "   ·   Head", COLORS[number])
    decals = child(body, name + "   ·   Expression", COLORS[number])
    skin = imported["Head"].data.materials[0]
    for key in BODY:
        if key in imported:
            continue
        copy = master[key].copy()
        copy.data = master[key].data.copy()
        copy.data.materials.clear()
        copy.data.materials.append(skin)
        imported[key] = copy
    skin_objects = {}
    for key, ob in list(imported.items()):
        if not key.startswith(BASE):
            continue
        if key in BODY:
            group = staging
            ob.data.materials.clear()
            ob.data.materials.append(skin)
            skin_objects[key] = ob
        else:
            group = decals if key.startswith(DECALS) else face
            adjust_face(ob, name, key)
        bind(ob, rig, name + "   /   " + key, group)
        ob["Chargen node"] = key
        del imported[key]
    skin.name = name + "   ·   Skin"
    mods = json.loads((folder / "parts.json").read_text())
    for n, ob in imported.items():
        ob.name = "TMP   " + n
    authored = append_authored(folder, mods)
    assert imported.keys() == authored.keys(), (name, imported.keys() ^ authored.keys())
    slotnames = dict(SLOTS)
    active = []
    done = set()
    for mod in mods:
        slot = mod["category"]
        holder = slots[slot]
        group = child(holder, name + "   ·   " + slotnames[slot], COLORS[number])
        group["Chargen item"] = mod["name"]
        group["Chargen slot"] = slot
        group["Part ID"] = mod["id"]
        group["Covered skin"] = ", ".join(h for h in mod.get("hides", []) if h in BODY) or "None"
        active.append(group)
        for key in mod["nodes"]:
            ob = authored[key]
            glb = imported[key]
            assert ob.type == "MESH", key
            ob.data.calc_loop_triangles()
            count = len(ob.data.loop_triangles)
            refcount = len(glb.data.polygons)
            assert count == refcount, (key, count, refcount)
            for m in ob.data.materials:
                if m is not None and m not in done:
                    matte(m, color(m.diffuse_color))
                    done.add(m)
            bind(ob, rig, key, group)
            ob["Chargen node"] = key
            ob["Chargen slot"] = slot
            ob["Chargen item"] = mod["name"]
            if key in mod.get("skinNodes", []):
                ob["Tint to wearer"] = True
        assert len(group.objects) > 0, mod["id"]
    for ob in imported.values():
        cleanup(ob)
    cleanup(arm)
    return body, skin_objects, active, skin


# Body coverage is part of the garment choice in each recipient's scene.
# Independent object-linked material overrides let a donor's custom arms
# retain their own editable topology and use the new wearer's skin.
COVER = {
    "Chest": ("Upper body", ["GotaSkinUpper"]),
    "Hand": ("Hands", ["GotaHand.Left", "GotaHand.Right"]),
    "Leg": ("Lower body", ["GotaSkinLower"]),
    "Foot": ("Feet", ["GotaFoot.Left", "GotaFoot.Right"]),
}


def dress(sc, index, skin_objects, active, skin, slots):
    menu = []
    visible = []
    receiver = f"{index + 1:02d}"
    for key, slot in slots.items():
        if not slot.children:
            continue
        if key not in COVER:
            sc.collection.children.link(slot)
            menu.append(slot)
            visible.extend(p for p in slot.children if p in active)
            continue
        label, keys = COVER[key]
        layer = child(sc.collection, slot.name + "   /   " + receiver, 1)
        menu.append(layer)
        for p in slot.children:
            group = child(layer, p.name + "   /   " + receiver)
            group.color_tag = p.color_tag
            for attr, val in p.items():
                group[attr] = val
            for o in p.objects:
                if o.get("Tint to wearer", False):
                    # Share the authored mesh and weights but assign the material per wearer.
                    item = o.copy()
                    item.name = o.name + "   /   " + receiver
                    for material in item.material_slots:
                        material.link = "OBJECT"
                        material.material = skin
                else:
                    item = o
                group.objects.link(item)
            for k in keys:
                if k not in p["Covered skin"].split(", "):
                    group.objects.link(skin_objects[k])
            if p in active:
                visible.append(group)
        bare = child(layer, "Bare   ·   " + label + "   /   " + receiver, 8)
        for k in keys:
            bare.objects.link(skin_objects[k])
        if not any(p in active for p in slot.children):
            visible.append(bare)
    return menu, visible


def refs(sc, name, slug, source, layers):
    # Use the same unwarped registration as the rendered wire overlays.
    sole, ppu, centers = VIEWS[slug]
    deps = bpy.context.evaluated_depsgraph_get()
    heights = [
        (ob.matrix_world @ v.co).z
        for layer in layers
        for ob in layer.all_objects
        for v in ob.evaluated_get(deps).data.vertices
    ]
    bottom, top = min(heights), max(heights)
    ppu = min(ppu, (sole - 8) / (top - bottom))
    guide = child(sc.collection, "90   Guides   ·   " + name, 7)
    guide.hide_select = True
    sc["Pixels per unit"] = ppu
    sc["Floor scanline"] = sole
    sc["Center columns"] = list(centers)
    im = bpy.data.images.load(str(source / slug / "turnaround.png"), check_existing=True)
    im.name = name + "   ·   Turnaround"
    w, h = im.size
    assert w == 1774 and h == 887
    im.pack()
    im.filepath_raw = "//turnarounds/" + slug + ".png"
    for (tag, ax, normal), x in zip(AXES, centers):
        ob = bpy.data.objects.new(name + "   /   " + tag, None)
        guide.objects.link(ob)
        ob.empty_display_type = "IMAGE"
        ob.data = im
        ob.empty_display_size = w / ppu
        ob.empty_image_offset = (-x / w, -(h - sole) / h)
        ob.empty_image_depth = "BACK"
        ob.empty_image_side = "FRONT"
        ob.show_empty_image_only_axis_aligned = True
        ob.show_empty_image_orthographic = True
        ob.show_empty_image_perspective = False
        ob.use_empty_image_alpha = True
        ob.color = (1, 1, 1, 1)
        ob.hide_render = True
        ob.hide_select = True
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = Matrix((ax, (0, 0, 1), normal)).transposed().to_quaternion()
        ob.location = Vector(normal) * -1.6 + Vector((0, 0, bottom))
        ob["Center from left in pixels"] = x
    return guide


def studio():
    group = child(None, "99   Studio", 8)
    world = bpy.data.worlds.new("Daylight")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.770, 0.806, 0.855, 1)
    bg.inputs["Strength"].default_value = 0.8
    camera = bpy.data.cameras.new("Front elevation")
    camera.type = "ORTHO"
    camera.ortho_scale = 4.55
    front = bpy.data.objects.new("Front elevation", camera)
    group.objects.link(front)
    front.location = (0, -12, 1.74)
    front.rotation_euler = (math.pi / 2, 0, 0)
    for name, location, watts, width in [("Key", (-3, -4, 6), 200, 5), ("Rim", (3, 2, 5), 160, 4)]:
        source = bpy.data.lights.new(name, "AREA")
        source.energy = watts
        source.shape = "DISK"
        source.size = width
        light = bpy.data.objects.new(name, source)
        group.objects.link(light)
        light.location = location
        light.rotation_euler = (Vector((0, 0, 1.7)) - light.location).to_track_quat("-Z", "Y").to_euler()
    return group, world, front


def display():
    for a in bpy.context.screen.areas:
        if a.type == "OUTLINER":
            sp = a.spaces.active
            sp.show_restrict_column_select = True
            sp.show_restrict_column_enable = True
        if a.type != "VIEW_3D":
            continue
        sp = a.spaces.active
        sp.shading.type = "MATERIAL"
        sp.overlay.show_floor = False
        sp.overlay.show_ortho_grid = False
        sp.overlay.show_axis_x = False
        sp.overlay.show_axis_y = False
        sp.overlay.show_axis_z = False
        sp.overlay.show_cursor = False
        sp.overlay.show_relationship_lines = False
        sp.overlay.show_object_origins = False
        sp.overlay.show_extras = True
        r = sp.region_3d
        r.view_perspective = "ORTHO"
        r.view_rotation = (math.sqrt(0.5), math.sqrt(0.5), 0, 0)
        reg = next(reg for reg in a.regions if reg.type == "WINDOW")
        with bpy.context.temp_override(area=a, region=reg):
            bpy.ops.view3d.view_axis(type="FRONT", align_active=False)
        r.view_distance = 5.0
        r.view_location = (0, 0, 1.73)


def help_text():
    note = bpy.data.texts.new("START HERE")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "TEXT_EDITOR":
                area.spaces.active.text = note
    note.write("""GotA Reborn   /   Wardrobe

Use the scene menu at the top right to switch heroes.
Each scene has a distinct face, skin and starting outfit.

SWAP A PIECE
Expand a numbered garment collection in the Outliner.
Clear the checkbox for the current piece and tick another hero’s piece.
Each checkbox affects only the current scene. Use the Bare option for uncovered
arms, hands, legs or feet. Leave cosmetic slots unticked to remove that accessory.
Skin follows the wearer automatically, including arms built for specific tops.
A collection's final number identifies the receiving scene.
Chargen item and slot are recorded in the collection’s Custom Properties.
Pieces have a common fit. Accents, wide cuffs and overlapping layers can still need adjustment.
Mesh edits and pose changes are shared across scenes.

MODEL AGAINST THE ART
Click the eye on 90 Guides. Use front, right and back orthographic views
(numpad 1, 3 and Ctrl 1). Zoom out to see the full sheet.
Use Z > Wireframe or toggle X-Ray to compare contours against the artwork.
Hide Expression in 01 Body to remove the eye, mouth and brow grids when tracing.
Z > Material Preview displays the packed face graphics. F12 renders a front view.

POSE
Show 00 Armature and enter Pose Mode. Both upper arms start lowered by 35 degrees.
The original 22-joint T-pose remains the rest pose. Geometry, weights and normals
are editable, with a shared rig across all five scenes.
""")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Folder of raw Chargen assemblies")
    parser.add_argument("output", type=Path, help="Destination .blend file")
    parser.add_argument("--library", type=Path, default=HERE.parents[2], help="Chargen library root")
    arg = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    arg.input = arg.input.resolve()
    arg.library = arg.library.resolve()
    arg.output = arg.output.resolve()
    if arg.output.suffix != ".blend":
        parser.error("The wardrobe filename must end in .blend")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.view.smooth_view = 0
    home = bpy.context.scene
    staging = child(home.collection, "Import")
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[
        staging.name
    ]
    slots = {}
    rig, master = load_basics(arg.library)
    rc = child(home.collection, "00   Armature", 8)
    rc.objects.link(rig)
    for i, (cat, label) in enumerate(SLOTS):
        slots[cat] = child(None, f"{i + 2:02d}   {label}", 1)
    outfits = []
    for i, slug in enumerate(VIEWS):
        outfits.append(read_wardrobe(arg, slug, i, rig, master, slots, staging))
    for ob in master.values():
        cleanup(ob)
    set_pose(rig)
    studio_group, world, front = studio()
    for i, slug in enumerate(VIEWS):
        name = slug.replace("_", " ").title()
        body, skin_objects, active, skin = outfits[i]
        title = f"{i + 1:02d}   {name}"
        sc = bpy.data.scenes.new(title) if i else home
        sc.name = title
        if i:
            sc.collection.children.link(rc)
        sc.collection.children.link(body)
        menu, visible = dress(sc, i, skin_objects, active, skin, slots)
        sc.collection.children.link(studio_group)
        sc.camera = front
        sc.world = world
        sc.render.engine = "CYCLES"
        sc.cycles.samples = 24
        sc.cycles.use_denoising = True
        sc.render.resolution_x = 1200
        sc.render.resolution_y = 1320
        sc.render.resolution_percentage = 100
        sc.render.filepath = "//" + slug + ".png"
        sc.view_settings.view_transform = "Standard"
        bpy.context.window.scene = sc
        bpy.context.view_layer.update()
        ly = sc.view_layers[0]
        ly.name = "Wardrobe"
        base = ly.layer_collection.children
        for slot in menu:
            for part in slot.children:
                base[slot.name].children[part.name].exclude = part not in visible
        ly.update()
        guide = refs(sc, name, slug, arg.library / "source/gota", [body, *visible])
        ly.update()
        for c in (rc, guide, studio_group):
            ly.layer_collection.children[c.name].hide_viewport = True
        ly.active_layer_collection = ly.layer_collection.children[body.name]
        ly.objects.active = None
        bpy.context.window.scene = sc
        bpy.ops.object.select_all(action="DESELECT")
        print("SCENE", title)
    bpy.context.window.scene = home
    bpy.data.collections.remove(staging)
    display()
    help_text()
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    assert len(bpy.data.armatures) == 1
    assert all(im.packed_file for im in bpy.data.images)
    arg.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(arg.output), compress=True)
    print("SAVED", arg.output)


if __name__ == "__main__":
    main()
