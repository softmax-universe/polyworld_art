"""Check the saved wardrobe against raw Chargen assemblies. No edits are saved.

blender -b WARDROBE.blend --python-exit-code 1 --python verify_workshop.py -- RAW_DIR
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

import bpy
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render_turnarounds import DECALS, VIEWS  # noqa: E402


def rgb(col):
    return tuple(
        round(255 * (v * 12.92 if v <= 0.0031308 else (1.055 * v ** (1 / 2.4) - 0.055))) for v in col[:3]
    )


def asset(path):
    data = path.read_bytes()
    offset = 20 + struct.unpack_from("<I", data, 12)[0]
    glb = json.loads(data[20:offset])
    glb["bin"] = data[offset + 8 :]
    return glb


def glb_vertices(dat, reference):
    for prim in reference:
        a = dat["accessors"][prim["attributes"]["POSITION"]]
        assert a["type"] == "VEC3" and a["componentType"] == 5126
        view = dat["bufferViews"][a["bufferView"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = view.get("byteStride") or 12
        for i in range(a["count"]):
            x, y, z = struct.unpack_from("<3f", dat["bin"], start + i * stride)
            yield x, -z, y


def verify_decal(dat, reference, ob):
    (prim,) = reference
    pbr = dat["materials"][prim["material"]]["pbrMetallicRoughness"]
    texture = dat["textures"][pbr["baseColorTexture"]["index"]]
    source = dat["images"][texture["source"]]
    view = dat["bufferViews"][source["bufferView"]]
    start = view.get("byteOffset", 0)
    png = dat["bin"][start : start + view["byteLength"]]
    nodes = ob.material_slots[0].material.node_tree.nodes
    (image,) = [n.image for n in nodes if n.type == "TEX_IMAGE"]
    assert image.packed_file.data == png, ob.name


def compare_points(blender, glb):
    def distance(first, other):
        tree = KDTree(len(first))
        for i, v in enumerate(first):
            tree.insert(v, i)
        tree.balance()
        return max(tree.find(v)[2] for v in other)

    return max(distance(blender, glb), distance(glb, blender))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Folder of raw Chargen assemblies")
    parser.add_argument("--library", type=Path, default=HERE.parents[2], help="Chargen library root")
    parser.add_argument("--render", type=Path, help="Optional directory for front-view render checks")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    assert len(bpy.data.armatures) == 1
    assert not bpy.data.actions
    assert not bpy.data.libraries
    assert "START HERE" in bpy.data.texts
    assert len(bpy.data.scenes) == len(VIEWS)
    expected_parts = set()
    for slug in VIEWS:
        source = args.library / "source/gota" / slug / "parts.json"
        expected_parts.update(p["id"] for p in json.loads(source.read_text()))
    assert expected_parts == {c["Part ID"] for c in bpy.data.collections if "Part ID" in c}
    for img in bpy.data.images:
        assert img.packed_file and min(img.size) > 0, (img.name, img.filepath, list(img.size))
    (rig,) = [ob for ob in bpy.data.objects if ob.type == "ARMATURE"]
    assert len(rig.pose.bones) == 22
    for side in ["Left", "Right"]:
        arm = rig.pose.bones[side + "Arm"]
        assert abs(arm.matrix_basis.to_quaternion().angle - math.radians(35)) < 0.0001, (
            arm.name,
            arm.matrix_basis,
        )
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            assert space.region_3d.is_orthographic_side_view and space.shading.type == "MATERIAL"
    for sc in bpy.data.scenes:
        bpy.context.window.scene = sc
        bpy.context.view_layer.update()
        name = sc.name[5:]
        slug = name.lower().replace(" ", "_")
        dat = asset(args.input / (slug + ".glb"))
        reference = {
            n["name"]: dat["meshes"][n["mesh"]]["primitives"] for n in dat["nodes"] if "mesh" in n
        }
        visible = {ob["Chargen node"]: ob for ob in bpy.context.visible_objects if ob.type == "MESH"}
        assert set(visible) == set(reference), (slug, visible.keys() ^ reference.keys())
        guides = [ob for ob in sc.objects if ob.type == "EMPTY"]
        assert len(guides) == 3
        assert all(
            o.empty_display_type == "IMAGE" and o.show_empty_image_only_axis_aligned and o.hide_render
            for o in guides
        )
        (image,) = set(o.data for o in guides)
        original = args.library / "source/gota" / slug / "turnaround.png"
        assert (
            hashlib.sha256(image.packed_file.data).digest()
            == hashlib.sha256(original.read_bytes()).digest()
        )
        guide = next(
            c for c in bpy.context.view_layer.layer_collection.children if c.name.startswith("90")
        )
        assert guide.hide_viewport
        guide.hide_viewport = False
        bpy.context.view_layer.update()
        assert set(guides) <= set(bpy.context.visible_objects)
        guide.hide_viewport = True
        bpy.context.view_layer.update()
        body = next(
            c for c in bpy.context.view_layer.layer_collection.children if c.name.startswith("01")
        )
        decals = next(c for c in body.children if c.name.endswith("Expression"))
        assert {o for o in decals.collection.objects} == {
            ob for k, ob in visible.items() if k.startswith(DECALS)
        }
        assert not [ob for ob in bpy.context.visible_objects if ob.type != "MESH"]
        tris = quads = 0
        verts = []
        deps = bpy.context.evaluated_depsgraph_get()
        for k, ob in visible.items():
            assert ob.parent == rig
            assert any(mod.type == "ARMATURE" and mod.object == rig for mod in ob.modifiers)
            assert all(v.groups for v in ob.data.vertices), k
            tris += len(ob.data.loop_triangles)
            quads += len([p for p in ob.data.polygons if len(p.vertices) == 4])
            reftri = sum(dat["accessors"][p["indices"]]["count"] // 3 for p in reference[k])
            assert len(ob.data.loop_triangles) == reftri, (
                k,
                reftri,
                len(ob.data.loop_triangles),
            )
            expected = {
                tuple(
                    round(255 * t)
                    for t in dat["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorFactor"][
                        :3
                    ]
                )
                for p in reference[k]
            }
            material_indices = {p.material_index for p in ob.data.polygons}
            actual = {rgb(ob.material_slots[i].material.diffuse_color) for i in material_indices}
            coords = [tuple(ob.matrix_world @ v.co) for v in ob.data.vertices]
            error = compare_points(coords, list(glb_vertices(dat, reference[k])))
            assert error < 1e-5, (k, error)
            if k.startswith(DECALS):
                verify_decal(dat, reference[k], ob)
            else:
                assert expected == actual, (k, expected - actual, actual - expected)
            evaluated = ob.evaluated_get(deps)
            verts.extend(evaluated.matrix_world @ v.co for v in evaluated.data.vertices)
        extents = [
            (round(min(p[i] for p in verts), 3), round(max(p[i] for p in verts), 3)) for i in range(3)
        ]
        print("CHECK", slug, len(visible), "objects", tris, "triangles", quads, "quads", extents)
        if args.render:
            sc.render.resolution_percentage = 40
            sc.cycles.samples = 5
            sc.cycles.use_denoising = True
            sc.render.filepath = str(args.render.resolve() / (slug + ".png"))
            bpy.ops.render.render(write_still=True)
    # Check every garment against all five body sets.
    checks = 0
    for sc in bpy.data.scenes:
        bpy.context.window.scene = sc
        ly = bpy.context.view_layer
        skin = next(
            o for o in bpy.context.visible_objects if o.get("Chargen node") == "Head"
        ).data.materials[0]
        initial = set(bpy.context.visible_objects)
        for slot in ly.layer_collection.children:
            if not 2 <= int(slot.name[:2]) < 90:
                continue
            current = next((c for c in slot.children if not c.exclude), None)
            bare = slot.children[-1]
            bare_set = (
                {o["Chargen node"] for o in bare.collection.objects}
                if bare.name.startswith("Bare")
                else set()
            )
            if current:
                current.exclude = True
            for part in slot.children:
                part.exclude = False
                ly.update()
                actual = set(bpy.context.visible_objects)
                expected = (initial - (set(current.collection.objects) if current else set())) | set(
                    part.collection.objects
                )
                assert actual == expected, (part.name, len(actual), len(expected))
                cover = part.collection.get("Covered skin", "None").split(", ")
                nodes = {ob["Chargen node"] for ob in actual}
                assert bare_set.intersection(nodes) == bare_set.difference(cover), part.name
                for ob in part.collection.objects:
                    if ob.get("Tint to wearer"):
                        assert all(s.material == skin for s in ob.material_slots), (ob.name, skin.name)
                checks += 1
                part.exclude = True
            if current:
                current.exclude = False
            ly.update()
            assert set(bpy.context.visible_objects) == initial
    print("SWAP VERIFIED", checks, "garment and skin choices")
    print(
        "Validated",
        len(set(c["Part ID"] for c in bpy.data.collections if "Part ID" in c)),
        "parts in",
        len(bpy.data.scenes),
        "scenes",
    )


if __name__ == "__main__":
    main()
