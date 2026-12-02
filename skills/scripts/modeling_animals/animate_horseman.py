"""Mount the exact current LvD Vanguard assembly on the original animated horse.

Read-only inputs: approved animated horse and runtime-assembled knight. Mounted
rest copies preserve materials and UVs; original gait curves stay unchanged.
"""
import bpy, json, math, hashlib
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion
ART=Path(__file__).resolve().parents[3]
ROOT=ART/'characters/mounts'
SOURCE=ROOT/'source/horseman'
SOURCE.mkdir(parents=True,exist_ok=True)
KNIGHT=SOURCE/'current-knight-blue.glb'
HORSE=ROOT/'source/horse/horse-animated.blend'
INPUTS=[KNIGHT,HORSE,ROOT/'horse-animated.glb']
HASHES={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in INPUTS}
SCALE=.56
HIP=Vector((0,.065,1.91))
FPS=30
bpy.ops.wm.open_mainfile(filepath=str(HORSE))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
rig=bpy.data.objects['HorseRig']
rig.data.pose_position='REST'
horse_meshes=[o for o in scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)]
horse_bones=set(rig.data.bones.keys())
old_objects=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(KNIGHT))
new_objects=[o for o in bpy.data.objects if o not in old_objects]
rider=next(o for o in new_objects if o.type=='ARMATURE')
rider_meshes=[o for o in new_objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rider for m in o.modifiers)]
rest={b.name:rider.matrix_world@b.matrix_local for b in rider.data.bones}
lengths={b.name:b.length for b in rider.data.bones}
parents={b.name:b.parent.name if b.parent else None for b in rider.data.bones}
# Direction-constrained posed rest keeps every authored bone length intact.
def rot_map(a,b):
 return Vector(a).normalized().rotation_difference(Vector(b).normalized()).to_matrix().to_4x4()
def transform_at(head,rotation,old):
 m=rotation@old
 m.translation=Vector(head)
 return m
base=Matrix.Translation(HIP)@Matrix.Diagonal((SCALE,SCALE,SCALE,1))@Matrix.Translation(-rest['Hips'].translation)
posed={n:base@m for n,m in rest.items()}
# Slightly forward elbows and splayed, flexed legs straddle the narrow saddle.
for side,sign in [('Left',1),('Right',-1)]:
 hip=posed[side+'UpLeg'].translation
 direction=Vector((sign*.78,-.28,-.56)).normalized()
 knee=hip+direction*lengths[side+'UpLeg']*SCALE
 ankle=knee+Vector((sign*.12,.32,-.94)).normalized()*lengths[side+'Leg']*SCALE
 for name,head,tail in [(side+'UpLeg',hip,knee),(side+'Leg',knee,ankle)]:
  rotation=rot_map(rest[name].to_3x3().col[1],tail-head)
  posed[name]=transform_at(head,rotation,rest[name])
  posed[name]=posed[name]@Matrix.Diagonal((SCALE,SCALE,SCALE,1))
 foot=side+'Foot'
 posed[foot]=rest[foot].copy();posed[foot].translation=ankle
 posed[foot]=posed[foot]@Matrix.Diagonal((SCALE,SCALE,SCALE,1))
 toe=side+'ToeBase'
 offset=(rest[toe].translation-rest[foot].translation)*SCALE
 posed[toe]=rest[toe].copy();posed[toe].translation=ankle+offset
 posed[toe]=posed[toe]@Matrix.Diagonal((SCALE,SCALE,SCALE,1))
 # Arm directions preserve limb lengths; left carries shield and gathered reins.
 shoulder=posed[side+'Arm'].translation
 upper=Vector((sign*.50,-.22,-.84)).normalized() if side=='Left' else Vector((sign*.75,.02,-.66)).normalized()
 elbow=shoulder+upper*lengths[side+'Arm']*SCALE
 lower=Vector((-.38,-.87,-.30)).normalized() if side=='Left' else Vector((-.58,-.70,.41)).normalized()
 wrist=elbow+lower*lengths[side+'ForeArm']*SCALE
 for name,head,tail in [(side+'Arm',shoulder,elbow),(side+'ForeArm',elbow,wrist)]:
  rotation=rot_map(rest[name].to_3x3().col[1],tail-head)
  if side=='Left' and name.endswith('ForeArm'):
   # Shield's face follows the outboard side of the forearm, with a forward cant.
   axis=(tail-head).normalized(); current=rotation.to_3x3()@Vector((0,-1,0))
   wanted=Vector((1,-.4,0));wanted=(wanted-axis*wanted.dot(axis)).normalized()
   current=(current-axis*current.dot(axis)).normalized()
   angle=math.atan2(axis.dot(current.cross(wanted)),current.dot(wanted))
   rotation=Matrix.Rotation(angle,4,axis)@rotation
  posed[name]=transform_at(head,rotation,rest[name])@Matrix.Diagonal((SCALE,SCALE,SCALE,1))
 hand=side+'Hand'
 if side=='Right':
  # The socket-correct sword points safely upward and outboard.
  rotation=Matrix.Rotation(math.radians(-90),4,'X')
  posed[hand]=transform_at(wrist,rotation,rest[hand])@Matrix.Diagonal((SCALE,SCALE,SCALE,1))
 else:
  posed[hand]=posed[side+'ForeArm']@rest[side+'ForeArm'].inverted()@rest[hand]
# Set imported rig pose directly; scale in these matrices poses all parts together.
for b in rider.pose.bones:
 n=b.name;p=parents[n]
 rest_local=rest[p].inverted()@rest[n] if p else rest[n]
 pose_local=posed[p].inverted()@posed[n] if p else posed[n]
 b.matrix_basis=rest_local.inverted()@pose_local
bpy.context.view_layer.update()
for n,target in posed.items():
 actual=rider.matrix_world@rider.pose.bones[n].matrix
 assert max(abs(actual[r][c]-target[r][c]) for r in range(4) for c in range(4))<2e-5,(n,'posed matrix does not match intended uniform-scale hierarchy')
# Copy evaluated meshes now, while per-part socket inverse binds are respected.
deps=bpy.context.evaluated_depsgraph_get()
weights={}
mesh_report=[]
for obj in rider_meshes:
 weights[obj.name]=[{obj.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>1e-8} for v in obj.data.vertices]
 data=bpy.data.meshes.new_from_object(obj.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
 data.transform(obj.matrix_world)
 obj.modifiers.clear();obj.parent=None;obj.matrix_world=Matrix.Identity(4);obj.data=data
 obj.name='Rider '+obj.name
 # Cape keeps its upper attachment and lifts clear of the cantle and rump.
 if 'Cape26' in obj.name:
  for v in data.vertices:
   t=max(0,min(1,(2.22-v.co.z)/.60))
   v.co.y+=.29*t*t
   v.co.z+=.12*t*t
 obj.vertex_groups.clear()
 original=obj.name.removeprefix('Rider ')
 for n in rest:obj.vertex_groups.new(name='Rider_'+n)
 for index,weight in enumerate(weights[original]):
  total=sum(weight.values())
  for n,w in weight.items():obj.vertex_groups['Rider_'+n].add([index],w/total,'REPLACE')
 mesh_report.append({'name':obj.name,'original_name':original,'vertices':len(data.vertices),'polygons':len(data.polygons)})
# Append the seated bones to the horse's original armature, never rename its bones.
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for n,m in posed.items():
 b=rig.data.edit_bones.new('Rider_'+n)
 # Uniform scale belongs to the new rest mesh, not the final bone basis.
 loc,rot,scale=m.decompose();b.matrix=Matrix.Translation(loc)@rot.to_matrix().to_4x4();b.length=lengths[n]*SCALE
for n,parent in parents.items():
 rig.data.edit_bones['Rider_'+n].parent=rig.data.edit_bones['Rider_'+parent] if parent else rig.data.edit_bones['RiderSocket']
bpy.ops.object.mode_set(mode='OBJECT')
for obj in rider_meshes:
 modifier=obj.modifiers.new('Current Vanguard mounted skin','ARMATURE');modifier.object=rig
 obj.parent=rig;obj.matrix_parent_inverse=rig.matrix_world.inverted()
# The import's armature and empty scaffolding must never export as a second rig.
for obj in new_objects:
 if obj not in rider_meshes and obj.name in bpy.data.objects:bpy.data.objects.remove(obj,do_unlink=True)
# Raise only this asset's stirrups for the current knight's short legs.
stirrup_report=[]
for obj in horse_meshes:
 if 'stirrup' in obj.name.lower():
  for v in obj.data.vertices:
   # Keep top suspension points while shortening the original hanging leathers.
   v.co.z=1.76+(v.co.z-1.76)*.335
   v.co.x*=.85
   v.co.y+=.10
  stirrup_report.append(obj.name)
# Original relaxed reins become gathered in the rider's left fist. Their front
# bridle endpoints remain unchanged; only the saddle-end segment is refitted.
reins=next(o for o in horse_meshes if o.name=='Relaxed reins')
left_grip=posed['LeftHand']@Vector((0,.065,0))
rein_path=[Vector(p) for p in [( .19,-1.40,1.705),(.245,-1.11,1.56),(.27,-.78,1.52),(.265,-.48,1.62),(.19,-.25,1.81)]]
rein_progress=[]
for v in reins.data.vertices:
 sign=1 if v.co.x>=0 else -1
 centers=[Vector((sign*p.x,p.y,p.z)) for p in rein_path]
 index=min(range(len(centers)),key=lambda i:(v.co-centers[i]).length_squared)
 t=index/(len(centers)-1)
 target=left_grip+Vector((sign*.005,0,0))
 v.co+=(target-centers[-1])*t*t
 rein_progress.append(t)
# Preserve cross-section and original path parameter during the refit. Bit end
# rings stay wholly Head-bound; the gathered rear end is wholly hand-bound.
for g in reins.vertex_groups:g.remove(list(range(len(reins.data.vertices))))
reins.vertex_groups.new(name='Rider_LeftHand')
for v,t in zip(reins.data.vertices,rein_progress):
 for n,w in {'Head':1-t,'Rider_LeftHand':t}.items():
  if w>1e-8:reins.vertex_groups[n].add([v.index],w,'REPLACE')
# Add subtle mounted compensation to copies of existing actions. Horse fcurves
# are never edited, so both approved gaits retain exact local transforms.
rig.data.pose_position='POSE'
clips=[('Walk_Loop',36,1.2,.65),('Trot_Loop',24,.8,1.25)]
for name,frames,duration,speed in clips:
 action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
 for f in range(frames+1):
  scene.frame_set(f);p=0 if f==frames else f/frames
  for n in rest:
   pb=rig.pose.bones['Rider_'+n];pb.rotation_mode='QUATERNION';pb.location=(0,0,0);pb.rotation_quaternion=(1,0,0,0);pb.scale=(1,1,1)
   if n in ['Spine','Spine1','Spine2']:
    amp=.009 if name=='Walk_Loop' else .017
    pb.rotation_quaternion=Quaternion((1,0,0),amp*math.sin(4*math.pi*p))
   if n=='Head':pb.rotation_quaternion=Quaternion((1,0,0),-.008*math.sin(4*math.pi*p))
   pb.keyframe_insert('location',frame=f,group='Rider_'+n);pb.keyframe_insert('rotation_quaternion',frame=f,group='Rider_'+n)
 for layer in action.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     for key in fc.keyframe_points:key.interpolation='LINEAR'
 action['mounted_rider']='Current LvD Vanguard, original rider compensation'
rig.animation_data.action=bpy.data.actions['Walk_Loop'];rig.animation_data.action_slot=rig.animation_data.action.slots[0]
scene.frame_start=0;scene.frame_end=36;scene.frame_set(0)
rig.name='HorsemanRig'
scene['mounted_source']='Current LvD Vanguard with original horse Walk_Loop and Trot_Loop'
scene['rider_uniform_scale']=SCALE
scene.render.fps=FPS
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/'horseman-animated.blend'))
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
for obj in horse_meshes+rider_meshes:obj.select_set(True)
bpy.context.view_layer.objects.active=rig
out=ROOT/'.building-horseman-animated.glb'
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_apply=False,export_texcoords=True,export_normals=True,export_materials='EXPORT',export_yup=True,export_extras=True,export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,export_force_sampling=True,export_skins=True,export_all_influences=False,export_rest_position_armature=True)
out.replace(ROOT/'horseman-animated.glb')
report={'format':1,'input_hashes':HASHES,'knight_preset':'LvD Armored knight A','faction':'PeterRiver','rider_scale':SCALE,'rider_hip':list(HIP),'bone_count':len(rig.data.bones),'rider_bone_prefix':'Rider_','attachment':'Rider_Hips parented to RiderSocket','horse_original_bones':sorted(horse_bones),'clips':[{'name':n,'duration':d,'fps':30,'samples':f+1,'speed':s,'loop':True}for n,f,d,s in clips],'rider_meshes':mesh_report,'mounted_only_tack_adjustments':stirrup_report+['Relaxed reins'],'cape_adjustment':'Lower cape swept rearward and raised to clear saddle cantle','source_preserved':True}
(SOURCE/'animation-report.json').write_text(json.dumps(report,indent=2)+'\n')
for p in INPUTS:assert hashlib.sha256(p.read_bytes()).hexdigest()==HASHES[str(p)]
print('HORSEMAN READY',len(rider_meshes),'rider meshes',len(rig.data.bones),'bones')
