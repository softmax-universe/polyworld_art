"""Render the actual assembly and project its visible edges onto the approved art.

Run with Blender in background mode. No screen capture or image synthesis.
Both passes use the same evaluated meshes and a single orthographic camera.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
# Original 1774 x 887 alignment: floor, px/unit, front/profile/back center columns.
VIEWS = {
    "iron_guardian": (828, 253.5, (338, 890, 1434)),
    "venom_archer": (835, 251, (324, 874, 1448)),
    "stormcaller": (841, 216, (341, 863, 1429)),
    "frost_warden": (864, 264.5, (330, 874, 1443)),
    "hexcaster": (831, 244, (327, 857, 1446)),
}
DECALS = ("Eyes_", "Mouth_", "Brow_")


def linear(value):
    """Chargen stores material factors in the game's display palette."""
    return value / 12.92 if value < .04045 else ((value + .055) / 1.055) ** 2.4


def set_pose(rig):
    rig.animation_data_clear()
    rig.data.pose_position = 'POSE'
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
    bpy.context.view_layer.update()
    for side, sign in [('Left', 1), ('Right', -1)]:
        arm = rig.pose.bones[side + 'Arm']
        pivot = arm.head.copy()
        arm.matrix = (Matrix.Translation(pivot) @
                      Matrix.Rotation(math.radians(35 * sign), 4, 'Y') @
                      Matrix.Translation(-pivot) @ arm.matrix)
    bpy.context.view_layer.update()


def wire_shader(image, thickness, alpha):
    """Project reference colors onto actual triangle surfaces in screen space."""
    mat = bpy.data.materials.new('Trace' if thickness else 'Paper')
    mat.use_nodes = True
    tree = mat.node_tree
    node, link = tree.nodes.new, tree.links.new
    tex = node('ShaderNodeTexImage')
    tex.image = image
    tex.extension = 'EXTEND'
    link(node('ShaderNodeTexCoord').outputs['Window'], tex.inputs['Vector'])
    color = tex.outputs['Color']
    if thickness:
        wire = node('ShaderNodeWireframe')
        wire.use_pixel_size = True
        wire.inputs['Size'].default_value = thickness
        mask = node('ShaderNodeMath')
        mask.operation = 'MULTIPLY'
        mask.inputs[1].default_value = alpha
        link(wire.outputs[0], mask.inputs[0])
        # Contrast the same wire on midnight cloth and white outfits.
        ink = node('ShaderNodeValToRGB')
        ramp = ink.color_ramp
        ramp.elements[0].color = (.14, .93, 1, 1)
        ramp.interpolation = 'CONSTANT'
        ramp.elements[1].color = (.001, .023, .072, 1)
        ramp.elements[1].position = .235
        link(color, ink.inputs[0])
        mix = node('ShaderNodeMixRGB')
        link(mask.outputs[0], mix.inputs[0])
        link(color, mix.inputs[1])
        link(ink.outputs[0], mix.inputs[2])
        color = mix.outputs[0]
    emit = node('ShaderNodeEmission')
    link(color, emit.inputs['Color'])
    link(emit.outputs[0], tree.nodes['Material Output'].inputs['Surface'])
    return mat


def studio(scene, width, height, size, samples):
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 1
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.use_adaptive_sampling = False
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('Neutral studio')
    scene.world.use_nodes = True
    world = scene.world.node_tree
    light = world.nodes.new('ShaderNodeMixRGB')
    light.inputs[1].default_value = (.39, .423, .47, 1)
    light.inputs[2].default_value = (.82, .855, .91, 1)
    world.links.new(world.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'], light.inputs[0])
    world.links.new(light.outputs[0], world.nodes['Background'].inputs[0])
    camera = bpy.data.cameras.new('Orthographic')
    camera.type = 'ORTHO'
    camera.ortho_scale = size
    scene.camera = bpy.data.objects.new('Turnaround', camera)
    scene.collection.objects.link(scene.camera)
    scene.camera.location = (size / 2, -14, size / 4)
    scene.camera.rotation_euler.x = math.pi / 2
    for name, loc, power, span in [
            ('Key', (-1, -4, 7), 222, 5), ('Fill', (8, -3, 3.5), 82, 6),
            ('Top', (4, 2, 6), 148, 4)]:
        lamp = bpy.data.lights.new(name, 'AREA')
        lamp.energy, lamp.shape, lamp.size = power, 'DISK', span
        light = bpy.data.objects.new(name, lamp)
        scene.collection.objects.link(light)
        light.location = loc
        light.rotation_euler = (Vector((size / 2, 0, 1.5)) - light.location).to_track_quat('-Z', 'Y').to_euler()


def render(args, slug):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    ref = bpy.data.images.load(str(HERE.parent / slug / 'turnaround.png'))
    w, h = ref.size
    assert (w, h) == (1774, 887)
    bpy.ops.import_scene.gltf(filepath=str(args.directory / (slug + '.glb')),
                              import_pack_images=True)
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    set_pose(rig)
    evaluated = bpy.context.evaluated_depsgraph_get()
    parts = []
    for ob in list(scene.objects):
        if ob.type == 'MESH' and not ob.name.startswith('Icosphere'):
            mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(evaluated))
            mesh.transform(ob.matrix_world)
            parts.append((ob.name, mesh))
        ob.hide_render = True
    for mat in bpy.data.materials:
        if mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    base = n.inputs['Base Color']
                    base.default_value = (*[linear(x) for x in base.default_value[:3]], 1)
                    n.inputs['Specular IOR Level'].default_value = .12
                    n.inputs['Roughness'].default_value = .89
    points = [v.co for _, mesh in parts for v in mesh.vertices]
    floor, ppu, centers = VIEWS[slug]
    bottom, top = min(v.z for v in points), max(v.z for v in points)
    # Fit a tall hair tuft or drum rig with a single uniform scale across all views.
    scale = min(ppu, (floor - 8) / (top - bottom))
    copies = []
    for center, angle in zip(centers, (0, -math.pi / 2, math.pi)):
        pose = (Matrix.Translation((center / scale, 0, (h - floor) / scale - bottom)) @
                Matrix.Rotation(angle, 4, 'Z'))
        for name, mesh in parts:
            shown = bpy.data.objects.new(name, mesh)
            scene.collection.objects.link(shown)
            shown.matrix_world = pose
            copies.append((name, shown))
    print('ALIGN', slug, 'px/unit', scale, 'floor', bottom, 'top', top, flush=True)
    studio(scene, w * args.scale, h * args.scale, w / scale, args.samples)
    if not args.wire_only:
        scene.render.filepath = str(args.output / (slug + '-model.png'))
        bpy.ops.render.render(write_still=True)
    if args.solid_only:
        return
    # Make the reference a physical camera-aligned backdrop and project it
    # through the same camera. Front surfaces occlude edges on the far side.
    bpy.ops.mesh.primitive_plane_add(size=16, location=(w / (2*scale), 3, h / (2*scale)),
                                     rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(wire_shader(ref, 0, 0))
    ink = wire_shader(ref, args.scale * .78, .81)
    for name, obj in copies:
        if name.startswith(DECALS):
            # The transparent UV carrier grids are not part of the head surface.
            obj.hide_render = True
    for _, mesh in parts:
        for i in range(len(mesh.materials)):
            mesh.materials[i] = ink
    scene.cycles.use_denoising = False
    scene.cycles.samples = max(8, args.samples)
    scene.render.filepath = str(args.output / (slug + '-wire.png'))
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('heroes', nargs='*')
    parser.add_argument('--scale', type=int, default=2)
    parser.add_argument('--samples', type=int, default=12)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--solid-only', action='store_true')
    mode.add_argument('--wire-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.directory = args.directory.resolve()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    for hero in args.heroes or VIEWS:
        render(args, hero)


if __name__ == '__main__':
    main()
