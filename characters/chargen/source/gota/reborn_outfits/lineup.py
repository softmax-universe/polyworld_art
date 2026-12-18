"""Show five standard outfits and five cross-hero selections from the .blend."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

NAMES = ('Iron Guardian', 'Venom Archer', 'Stormcaller', 'Frost Warden', 'Hexcaster')
# Tops, gloves and footwear. Retain each wearer's hair, belt and trousers.
DONORS = (2, 4, 0, 1, 3)
SLOTS = ('Tops', 'Gloves', 'Footwear')


def switch(layer, donor):
    # The high scarf replaces the ruff. Use its matching crystal back.
    slots = SLOTS + ('Backs',) if donor == 'Frost Warden' else SLOTS
    for slot in slots:
        choice, = [c for c in layer.layer_collection.children if slot in c.name]
        for item in choice.children:
            item.exclude = not item.name.startswith(donor)
        assert sum(not c.exclude for c in choice.children) == 1
    layer.update()


def main():
    dest = sys.argv[sys.argv.index('--') + 1]
    models = sorted(bpy.data.scenes, key=lambda s: s.name)
    scene = bpy.data.scenes.new('Fittings')
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 10
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 1
    scene.cycles.transparent_max_bounces = 8
    scene.render.resolution_x, scene.render.resolution_y = 2880, 1850
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    scene.world = models[0].world.copy()
    world = scene.world.node_tree
    mix = world.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = (.39, .414, .46, 1)
    mix.inputs[2].default_value = (.82, .855, .91, 1)
    bg = world.nodes['Background']
    bg.inputs['Strength'].default_value = 1
    world.links.new(world.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'], mix.inputs[0])
    world.links.new(mix.outputs[0], bg.inputs[0])
    cam = models[0].camera.copy()
    cam.data = cam.data.copy()
    cam.data.ortho_scale = 13.4
    cam.location = (0, -15, 3.995)
    scene.collection.objects.link(cam)
    scene.camera = cam
    for direction, power in [((.46, .76, -.78), 1.85), ((-.7, .63, -.13), .47),
                             ((-.45, -.6, -.74), 1.6)]:
        sun = bpy.data.lights.new('Softbox', 'SUN')
        sun.energy, sun.angle = power, .51
        light = bpy.data.objects.new('Softbox', sun)
        scene.collection.objects.link(light)
        light.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    for i, model in enumerate(models):
        assert NAMES[i] in model.name
        bpy.context.window.scene = model
        for row in range(2):
            if row:
                switch(bpy.context.view_layer, NAMES[DONORS[i]])
            deps = bpy.context.evaluated_depsgraph_get()
            turn = (22, 13, 0, -13, -22)[i]
            pose = (Matrix.Translation(((i - 2) * 2.62, 0, 4.20 * (1 - row))) @
                    Matrix.Rotation(math.radians(turn), 4, 'Z'))
            for obj in bpy.context.visible_objects:
                if obj.type == 'MESH':
                    data = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
                    for index, slot in enumerate(obj.material_slots):
                        data.materials[index] = slot.material
                    display = bpy.data.objects.new(obj.name, data)
                    display.matrix_world = pose @ obj.matrix_world
                    scene.collection.objects.link(display)
    bpy.context.window.scene = scene
    scene.render.filepath = str(Path(dest).resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
