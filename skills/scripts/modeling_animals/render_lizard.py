"""Render isolated native Blender lizard review angles without changing assets."""
import bpy, math
from pathlib import Path
from mathutils import Vector
ART=Path(__file__).resolve().parents[3]
SOURCE=ART/'characters/mounts/source/lizard'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE/'lizard-animated.blend'))
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=24
scene.render.resolution_x=900;scene.render.resolution_y=700;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Review world');scene.world.color=(.65,.65,.65)
scene.view_settings.view_transform='Standard'
scene.view_settings.look='Medium High Contrast' if 'Medium High Contrast' in [] else 'None'
for obj in bpy.data.collections['Removable riding tack'].objects:obj.hide_render=True
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.015))
floor=bpy.context.object
mat=bpy.data.materials.new('Review floor');mat.diffuse_color=(.72,.70,.65,1);floor.data.materials.append(mat)
for pos,energy,size in [((3,-4,7),700,5),((-4,-1,4),450,5),((1,5,5),500,4)]:
 bpy.ops.object.light_add(type='AREA',location=pos);lamp=bpy.context.object;lamp.data.energy=energy;lamp.data.shape='DISK';lamp.data.size=size;lamp.rotation_euler=(Vector((0,0,1))-lamp.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();camera=bpy.context.object;scene.camera=camera;camera.data.type='ORTHO';camera.data.ortho_scale=6.2
for view,pos in [('three-quarter',(4,-6,3.3)),('side',(7,0,2.0)),('front',(0,-7,2.4)),('rear',(0,7,2.7))]:
 camera.location=pos;camera.rotation_euler=(Vector((0,.45,.84))-camera.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(SOURCE/('review-'+view+'.png'));bpy.ops.render.render(write_still=True)
