"""Derive game clips from the approved original catapult animation.

This builder reads approved source assets without modifying them. The in-game
stone visual is handed off to gameplay at .8 seconds; this asset never draws a
second ballistic projectile. All new files live in the gameplay variant folder.
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ART=Path(__file__).resolve().parents[4]
ROOT=ART/'vehicles'
SOURCE=ROOT/'source/catapult-game'
SOURCE.mkdir(parents=True,exist_ok=True)
APPROVED=ROOT/'source/catapult/catapult-animated.blend'
APPROVED_REPORT=ROOT/'source/catapult/animation-report.json'
INPUTS=[APPROVED,APPROVED_REPORT,ROOT/'catapult-animated.glb',
        ART/'terrain/lvd_buildings/textures/buildings-atlas.png']
INPUT_HASHES={str(p.relative_to(ART)):hashlib.sha256(p.read_bytes()).hexdigest() for p in INPUTS}
original=json.loads(APPROVED_REPORT.read_text())
FPS=30
RELEASE=.8
FIRE_DURATION=2.6
RELOAD_DURATION=1.4
DEATH_DURATION=1.4
STOP_ANGLE=original['fire']['arm_stop_angle']
ARM_PIVOT=Vector(original['fire']['arm_pivot_blender'])
WINCH_PIVOT=Vector((0,.85,1.04))
ROPE_POINTS=[Vector(p) for p in original['rope']['bind_centers']]
ROPE_LENGTH=original['rope']['rest_length']

bpy.ops.wm.open_mainfile(filepath=str(APPROVED))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.fps=FPS
rig=bpy.data.objects['CatapultRig']
rig.name='CatapultGameRig'
meshes=[o for o in scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)]
rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
projectile=bpy.data.objects['Removable stone projectile']
stone_center=rest['Projectile'].translation.copy()
stone_min=Vector(tuple(min(v.co[i] for v in projectile.data.vertices) for i in range(3)))
stone_max=Vector(tuple(max(v.co[i] for v in projectile.data.vertices) for i in range(3)))
stone_radius=max((v.co-stone_center).length for v in projectile.data.vertices)

# Separate a neutral cloth image/material only for explicitly marked faction
# surfaces. Original wood, stone, metal, gold and shared trim stay unchanged.
cloth_nodes=['Blue banner cloth','Blue padded arm stop']
original_material=bpy.data.objects[cloth_nodes[0]].data.materials[0]
cloth_material=original_material.copy()
cloth_material.name='Faction cloth | Catapult'
cloth_material['faction_region']='neutral_cloth'
cloth_material['runtime_tint']='baseColorFactor = faction RGB'
image_node=next(n for n in cloth_material.node_tree.nodes if n.type=='TEX_IMAGE')
source_image=image_node.image
neutral=source_image.copy()
neutral.name='Catapult faction-neutral shared trim'
pixels=list(neutral.pixels[:])
for i in range(0,len(pixels),4):
 gray=max(pixels[i:i+3])
 pixels[i]=pixels[i+1]=pixels[i+2]=gray
neutral.pixels[:]=pixels
neutral.filepath_raw=str(SOURCE/'catapult-faction-neutral.png')
neutral.file_format='PNG'
neutral.save()
# Image.copy retains the original packed-file payload. Reload the saved neutral
# PNG into a new datablock before packing so GLB embeds the grayscale pixels.
neutral=bpy.data.images.load(str(SOURCE/'catapult-faction-neutral.png'),check_existing=False)
neutral.name='Catapult faction-neutral atlas - verified grayscale'
neutral.pack()
image_node.image=neutral
principled=next(n for n in cloth_material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
# A white neutral default lets each runtime faction supply its own diffuse tint.
principled.inputs['Base Color'].default_value=(1,1,1,1)
for name in cloth_nodes:
 obj=bpy.data.objects[name]
 obj.data.materials.clear();obj.data.materials.append(cloth_material)
 obj['faction_region']='cloth'
 obj['faction_material']='Faction cloth | Catapult'


def around(point,rotation):
 point=Vector(point)
 return Matrix.Translation(point)@rotation@Matrix.Translation(-point)


def bone_frame(head,tail):
 head,tail=Vector(head),Vector(tail)
 y=(tail-head).normalized()
 guide=Vector((1,0,0))
 if abs(y.dot(guide))>.9:guide=Vector((0,0,1))
 x=(guide-y*guide.dot(y)).normalized()
 z=x.cross(y).normalized()
 m=Matrix((x,y,z)).transposed().to_4x4();m.translation=head
 return m


rope_direct=ROPE_POINTS[-1]-ROPE_POINTS[0]
rope_parameters=[0]
for i in range(3):rope_parameters.append(rope_parameters[-1]+(ROPE_POINTS[i+1]-ROPE_POINTS[i]).length/ROPE_LENGTH)
rope_offsets=[p-(ROPE_POINTS[0]+rope_direct*t) for p,t in zip(ROPE_POINTS,rope_parameters)]


def shaft_distance(points):
 distance=100.
 for a,b in zip(points,points[1:]):
  a=Vector((a.y,a.z-ARM_PIVOT.z));b=Vector((b.y,b.z-ARM_PIVOT.z));d=b-a
  t=max(0,min(1,-a.dot(d)/max(d.length_squared,1e-12)))
  distance=min(distance,(a+d*t).length)
 return distance


def upper_tangent(point,radius=.19):
 v=Vector((point.y,point.z-ARM_PIVOT.z));d=v.length_squared
 base=v*(radius*radius/d)
 offset=Vector((-v.y,v.x))*radius*math.sqrt(d-radius*radius)/d
 p=max([base+offset,base-offset],key=lambda p:p.y)
 return Vector((0,p.x,p.y+ARM_PIVOT.z))


def rope_pose(transform):
 # Same approved tangent routing as the original firing animation.
 start=ROPE_POINTS[0];end=transform@ROPE_POINTS[-1];direct=end-start
 rotation=rope_direct.rotation_difference(direct)
 points=[start+direct*t+rotation@offset for t,offset in zip(rope_parameters,rope_offsets)]
 distance=shaft_distance(points)
 if distance<.30:
  rear,front=upper_tangent(start),upper_tangent(end)
  rear_distance=(Vector((start.y,start.z))-Vector((rear.y,rear.z))).length
  middle=(front-rear).length
  front_distance=(Vector((end.y,end.z))-Vector((front.y,front.z))).length
  total=rear_distance+middle+front_distance
  rear.x=start.x+(end.x-start.x)*rear_distance/total
  front.x=start.x+(end.x-start.x)*(rear_distance+middle)/total
  guided=[start,rear,front,end]
  f=max(0,min(1,(.30-distance)/.135));f=f*f*(3-2*f)
  points0=points
  points=[p.lerp(q,f) for p,q in zip(points0,guided)]
  while shaft_distance(points)<.165 and f<1:
   f=min(1,f+.025);points=[p.lerp(q,f) for p,q in zip(points0,guided)]
  assert shaft_distance(points)>.16
 return points,sum((points[i+1]-points[i]).length for i in range(3))


def mechanism_pose(angle):
 desired={k:m.copy() for k,m in rest.items()}
 transform=around(ARM_PIVOT,Matrix.Rotation(angle,4,'X'))
 desired['Arm']=transform@rest['Arm']
 points,length=rope_pose(transform)
 desired['Winch']=around(WINCH_PIVOT,Matrix.Rotation((length-ROPE_LENGTH)/.19,4,'X'))@rest['Winch']
 for i in range(3):
  factor=(points[i+1]-points[i]).length/(ROPE_POINTS[i+1]-ROPE_POINTS[i]).length
  desired['Rope'+str(i)]=bone_frame(points[i],points[i+1])@Matrix.Diagonal((1,factor,1,1))
 desired['Projectile']=transform@rest['Projectile']
 return desired,points


def select_action(action):
 rig.animation_data.action=action
 if action.slots:rig.animation_data.action_slot=action.slots[0]


def curves(action):
 for layer in action.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    yield from bag.fcurves


def set_basis(name,matrix,frame,previous,visibility=1):
 loc,rot,scale=matrix.decompose();rot.normalize()
 if name in previous and previous[name].dot(rot)<0:rot.negate()
 previous[name]=rot.copy()
 pb=rig.pose.bones[name];pb.rotation_mode='QUATERNION'
 pb.location=loc;pb.rotation_quaternion=rot;pb.scale=scale*visibility
 for channel in ['location','rotation_quaternion','scale']:pb.keyframe_insert(channel,frame=frame,group=name)


def key_desired(desired,frame,previous,stone_visibility=1):
 for name in rest:
  parent=parents[name]
  local_rest=rest[parent].inverted()@rest[name] if parent else rest[name]
  local_pose=desired[parent].inverted()@desired[name] if parent else desired[name]
  set_basis(name,local_rest.inverted()@local_pose,frame,previous,stone_visibility if name=='Projectile' else 1)


def finish_action(action,loop,duration):
 for curve in curves(action):
  for key in curve.keyframe_points:
   key.interpolation='CONSTANT' if curve.data_path=='pose.bones["Projectile"].scale' else 'LINEAR'
 action['loop']=loop;action['hold_last_frame']=not loop;action['root_motion']=False
 action['duration_seconds']=duration


# Keep existing Move_Loop and every non-projectile Fire curve intact.
fire=bpy.data.actions['Fire'];select_action(fire)
arm_transforms=[]
for frame in range(79):
 scene.frame_set(frame)
 arm_transforms.append(rig.pose.bones['Arm'].matrix.copy()@rest['Arm'].inverted())
for layer in fire.layers:
 for strip in layer.strips:
  for bag in strip.channelbags:
   for curve in list(bag.fcurves):
    if curve.data_path.startswith('pose.bones["Projectile"]'):bag.fcurves.remove(curve)
previous={}
release_pose=arm_transforms[24]@rest['Projectile']
for frame in range(79):
 desired=arm_transforms[frame]@rest['Projectile'] if frame<24 else release_pose.copy()
 # Projectile is parented to fixed Root, so local-basis conversion is direct.
 local_rest=rest['Root'].inverted()@rest['Projectile']
 local_pose=rest['Root'].inverted()@desired
 set_basis('Projectile',local_rest.inverted()@local_pose,frame,previous,1 if frame<24 else 0)
finish_action(fire,False,FIRE_DURATION)
fire['projectile_handoff_time']=RELEASE
fire['projectile_after_release']='hidden; gameplay owns target-directed flight'

clips=[]
for name,duration,loop in [('Idle_Loop',1.2,True),('Reload',RELOAD_DURATION,False),('Death',DEATH_DURATION,False)]:
 action=bpy.data.actions.new(name);action.use_fake_user=True;select_action(action)
 frames=round(duration*FPS);previous={};samples=[]
 for frame in range(frames+1):
  t=frame/frames
  if name=='Idle_Loop':angle=0;visible=1
  elif name=='Reload':
   # Winch steadily recovers the unloaded mechanism; restore stone only seated.
   q=t*t*(3-2*t);angle=STOP_ANGLE*(1-q);visible=1 if frame==frames else 0
  else:
   # Disabled siege mechanism falls against its safe padded stop, then holds.
   u=min(1,t/.76);q=u*u*(3-2*u);angle=STOP_ANGLE*q;visible=0
  desired,points=mechanism_pose(angle)
  key_desired(desired,frame,previous,visible)
  samples.append({'frame':frame,'time':frame/FPS,'arm_angle':angle,'projectile_visible':bool(visible),'rope_points':[list(p)for p in points]})
 finish_action(action,loop,duration)
 clips.append({'name':name,'duration':duration,'fps':FPS,'samples':frames+1,'loop':loop,'hold_last_frame':not loop,'frame_samples':samples})

move=bpy.data.actions['Move_Loop']
move['loop']=True;move['forward_speed']=original['move']['speed']
select_action(bpy.data.actions['Idle_Loop']);scene.frame_start=0;scene.frame_end=36;scene.frame_set(0)
rig['projectile_handoff_time']=RELEASE
rig['projectile_mesh']='Removable stone projectile'
rig['projectile_socket']='Projectile'
rig['required_reload_after_fire']=True
scene['gameplay_contract']='Fire release at .8s -> runtime projectile; Fire end -> Reload -> Idle_Loop'
scene['approved_assets_preserved']=True
scene['faction_material']='Faction cloth | Catapult'
bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/'catapult-game.blend'))
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
for obj in meshes:obj.select_set(True)
temporary=ROOT/'.building-catapult-game.glb'
bpy.ops.export_scene.gltf(filepath=str(temporary),export_format='GLB',use_selection=True,
 export_apply=False,export_texcoords=True,export_normals=True,export_materials='EXPORT',
 export_yup=True,export_extras=True,export_animations=True,export_animation_mode='ACTIONS',
 export_frame_range=False,export_force_sampling=True,export_skins=True,
 export_all_influences=False,export_rest_position_armature=True)
temporary.replace(ROOT/'catapult-game.glb')
release=release_pose.translation
report={'format':1,'source':'Gameplay variant of approved original LvD catapult','input_hashes':INPUT_HASHES,
 'bone_count':len(rest),'bones':original['bones'],'geometry':original['geometry'],'fps':FPS,
 'forward':{'blender':'-Y','gltf':'+Z'},'clips':[
 {'name':'Move_Loop','duration':2,'samples':61,'fps':FPS,'loop':True,'source_preserved':True},
 {'name':'Fire','duration':FIRE_DURATION,'samples':79,'fps':FPS,'loop':False,'mechanism_channels_preserved':True},*clips],
 'move':original['move'],
 'fire':{'release_time':RELEASE,'release_frame':24,'duration':FIRE_DURATION,
         'projectile_bone':'Projectile','projectile_mesh':'Removable stone projectile',
         'release_position_blender':list(release),'release_position_gltf':[release.x,release.z,-release.y],
         'projectile_radius_authored':stone_radius,'projectile_bounds_blender':[list(stone_min),list(stone_max)],
         'projectile_after_release':'Scale zero; no baked ballistic flight. Runtime spawns the sole target-directed projectile.',
         'runtime_sequence':['Fire','Reload','Idle_Loop'],'reload_duration':RELOAD_DURATION,
         'stone_restored_at_reload_end':True,'arm_stop_angle':STOP_ANGLE},
 'death':{'duration':DEATH_DURATION,'hold_last_frame':True,'description':'Disabled mechanism lowers against padded stop; grounded chassis stays intact; projectile absent.'},
 'faction':{'material':'Faction cloth | Catapult','meshes':cloth_nodes,
            'neutral_texture':'vehicles/source/catapult-game/catapult-faction-neutral.png',
            'tint_contract':'Set baseColorFactor RGB to faction color; atlas pixels are grayscale max-component preserving alpha.',
            'untinted':'All wood, gold, metal, rope and stone use original materials.'},
 'approved_asset_geometry_preserved':True,'rig_weights_preserved':True,'input_files_preserved':True}
(SOURCE/'animation-report.json').write_text(json.dumps(report,indent=2)+'\n')
for path in INPUTS:assert hashlib.sha256(path.read_bytes()).hexdigest()==INPUT_HASHES[str(path.relative_to(ART))]
print('CATAPULT GAME READY',ROOT/'catapult-game.glb',list(bpy.data.actions.keys()))
