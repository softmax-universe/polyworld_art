"""Derive an original gameplay lancer from the approved mounted Vanguard.

Approved source files remain unchanged. The hand-bound spear and seated thrust
are authored here; horse locomotion, anatomy, and current knight identity stay.
"""
import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion
ART=Path(__file__).resolve().parents[3]
assert '/lvd-mounted-siege/' in str(ART), 'Run only in the isolated integration worktree'
ROOT=ART/'characters/mounts';SOURCE=ROOT/'source/horseman-lancer';SOURCE.mkdir(parents=True,exist_ok=True)
INPUT=ROOT/'source/horseman/horseman-animated.blend'
HASH=hashlib.sha256(INPUT.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(INPUT));bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene;scene.render.fps=30
rig=bpy.data.objects['HorsemanRig'];rig.data.pose_position='REST'
rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
parent={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
bones=list(rest)
for o in list(bpy.data.objects):
 if o.name=='Rider GotaWeapon_vanguard_knight_right_hand':bpy.data.objects.remove(o,do_unlink=True)
# Dedicated neutral cloth texture permits saturated faction colors at runtime.
cloth=bpy.data.objects['Blue saddlecloth'];mat=cloth.data.materials[0].copy();mat.name='Faction cloth | Horse';cloth.data.materials[0]=mat
tex=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE');old=tex.image
image=bpy.data.images.new('Horse faction cloth neutral atlas',width=old.size[0],height=old.size[1],alpha=True)
from array import array
pixels=array('f',[0])*(old.size[0]*old.size[1]*4);old.pixels.foreach_get(pixels)
for i in range(0,len(pixels),4):
 gray=min(1,max(pixels[i:i+3])*1.12)
 pixels[i]=pixels[i+1]=pixels[i+2]=gray
image.pixels.foreach_set(pixels);image.filepath_raw=str(SOURCE/'horse-faction-cloth.png');image.file_format='PNG';image.save();image.pack();tex.image=image
mat['faction_tint']=True;cloth['faction_region']='horse_saddlecloth'
# Keep exact current rider node names; mark the already-blue material regions.
faction_regions=[]
for o in bpy.data.objects:
 if o.type!='MESH' or not o.name.startswith('Rider '):continue
 for index,m in enumerate(o.data.materials):
  if not m.use_nodes:continue
  p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
  if not p:continue
  c=p.inputs['Base Color'].default_value
  if c[2]>c[0]*1.7 and c[1]>c[0]*1.3:
   m['faction_tint']=True;faction_regions.append({'node':o.name,'primitive':index,'material':m.name,'value':1 if c[2]>.8 else .8})
# One continuous eight-sided shaft plus a deliberate diamond-section leaf blade.
def material(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=1
 return m
wood=material('Lancer spear | warm ash wood',(.31,.17,.075));steel=material('Lancer spear | matte steel',(.66,.73,.79));gold=material('Lancer spear | old gold',(.72,.49,.12));leather=material('Lancer spear | leather grip',(.14,.075,.035))
# The approved hand palm lies along its local Y; the grip stays rigid to it.
HAND='Rider_RightHand'
palm=bpy.data.objects['Rider GotaHand.Right'].data.vertices
grip=sum((v.co for v in palm),Vector())/len(palm)
axis=Vector((.16,-.84,.52)).normalized();across=Vector((1,0,0));across=(across-axis*across.dot(axis)).normalized();normal=axis.cross(across).normalized()
verts=[];faces=[];mats=[]
def ring(s,radius,count=8):
 start=len(verts)
 for i in range(count):
  a=math.tau*i/count;verts.append(tuple(grip+axis*s+radius*(across*math.cos(a)+normal*math.sin(a))))
 return start
# Timber, wrapped grip, gold ferrules are connected bands on the same shaft.
sections=[(-.70,.023),(-.66,.028),(-.12,.028),(-.10,.034),(.12,.034),(.14,.027),(1.86,.023),(1.89,.035),(1.98,.035)]
rings=[ring(s,r) for s,r in sections]
for j in range(len(rings)-1):
 mi=3 if j in [2,3,4] else 2 if j in [0,6,7] else 0
 for i in range(8):faces.append((rings[j]+i,rings[j]+(i+1)%8,rings[j+1]+(i+1)%8,rings[j+1]+i));mats.append(mi)
faces.append(tuple(reversed(range(8))));mats.append(2)
faces.append(tuple(rings[-1]+i for i in range(8)));mats.append(2)
# Closed, beveled diamond cross-section spearhead, not a flat triangle.
start=len(verts)
for s,w,d in [(1.95,.036,.020),(2.04,.115,.035),(2.22,.085,.026)]:
 for offset in [across*w,normal*d,-across*w,-normal*d]:verts.append(tuple(grip+axis*s+offset))
for j in range(2):
 for i in range(4):faces.append((start+j*4+i,start+j*4+(i+1)%4,start+(j+1)*4+(i+1)%4,start+(j+1)*4+i));mats.append(1)
faces.append(tuple(start+i for i in reversed(range(4))));mats.append(1)
tip=grip+axis*2.49;tip_index=len(verts);verts.append(tuple(tip))
for i in range(4):faces.append((start+8+i,start+8+(i+1)%4,tip_index));mats.append(1)
data=bpy.data.meshes.new('Original long ash spear');data.from_pydata(verts,[],faces);data.update()
obj=bpy.data.objects.new('Lancer Spear',data);scene.collection.objects.link(obj)
for m in [wood,steel,gold,leather]:data.materials.append(m)
for p,mi in zip(data.polygons,mats):p.material_index=mi
# Simple cylindrical UVs retain export consistency even with solid colors.
uv=data.uv_layers.new(name='UVMap')
for p in data.polygons:
 for li in p.loop_indices:uv.data[li].uv=(.5,.5)
g=obj.vertex_groups.new(name=HAND);g.add(list(range(len(data.vertices))),1,'REPLACE')
mod=obj.modifiers.new('Rigid right-hand spear socket','ARMATURE');mod.object=rig;obj.parent=rig
obj['role']='mounted_stabbing_spear';obj['grip_bone']=HAND;obj['tip_vertex']=tip_index
# Spear-tip joint is useful for gameplay hit effects and analytic reach checks.
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
b=rig.data.edit_bones.new('SpearTip');b.head=tip;b.tail=tip+axis*.10;b.parent=rig.data.edit_bones[HAND]
bpy.ops.object.mode_set(mode='OBJECT')
rest={b.name:b.matrix_local.copy()for b in rig.data.bones};parent={b.name:b.parent.name if b.parent else None for b in rig.data.bones};bones=list(rest)
rig.data.pose_position='POSE'

def around(p,r):return Matrix.Translation(p)@r@Matrix.Translation(-p)
def descendant(n,ancestor):
 while n:
  if n==ancestor:return True
  n=parent[n]
 return False

def set_pose(desired):
 for n in bones:
  p=parent[n];a=rest[p].inverted()@rest[n] if p else rest[n];b=desired[p].inverted()@desired[n] if p else desired[n]
  pb=rig.pose.bones[n];pb.matrix_basis=a.inverted()@b
 bpy.context.view_layer.update()

def key_pose(action,f,desired):
 set_pose(desired)
 for n in bones:
  pb=rig.pose.bones[n];pb.rotation_mode='QUATERNION';loc,rot,scale=pb.matrix_basis.decompose();pb.location=loc;pb.rotation_quaternion=rot;pb.scale=scale
  pb.keyframe_insert('location',frame=f,group=n);pb.keyframe_insert('rotation_quaternion',frame=f,group=n);pb.keyframe_insert('scale',frame=f,group=n)

def make_action(name):
 a=bpy.data.actions.new(name);rig.animation_data.action=a
 return a

def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def motion(t):
 if t<.10:return -.12*smooth(t/.10)
 if t<8/30:return -.12+1.12*smooth((t-.10)/(8/30-.10))
 if t<.34:return 1
 return 1-smooth((t-.34)/(22/30-.34))

def two_bone(a,c,l1,l2,pole):
 delta=c-a;d=delta.length;assert d<l1+l2-.00001,(d,l1+l2)
 e=delta/d;v=pole-e*pole.dot(e);v.normalize();x=(l1*l1-l2*l2+d*d)/(2*d);return a+e*x+v*math.sqrt(max(0,l1*l1-x*x))

def aim_bone(n,new_head,old_vector,new_vector):
 r=old_vector.normalized().rotation_difference(new_vector.normalized()).to_matrix().to_4x4();m=r@rest[n];m.translation=new_head;return m
# Add quiet loaded idle. Feet and seated pelvis remain fully stationary.
a=make_action('Idle_Loop')
for f in range(61):
 phase=0 if f==60 else f/60;d={n:m.copy()for n,m in rest.items()}
 breath=around(rest['Neck'].translation,Matrix.Rotation(.009*math.sin(math.tau*phase),4,'X'))
 for n in bones:
  if descendant(n,'Neck'):d[n]=breath@d[n]
 swish=around(rest['TailBase'].translation,Matrix.Rotation(.035*math.sin(math.tau*phase),4,'Z'))
 for n in bones:
  if descendant(n,'TailBase'):d[n]=swish@d[n]
 key_pose(a,f,d)
a['loop']=True
# Aiming stays steady; two-bone reach advances the spear through the target.
a=make_action('Thrust');tip_samples=[]
shoulder=rest['Rider_RightArm'].translation;elbow=rest['Rider_RightForeArm'].translation;wrist=rest[HAND].translation
l1=(elbow-shoulder).length;l2=(wrist-elbow).length
for f in range(23):
 t=f/30;q=motion(t);d={n:m.copy()for n,m in rest.items()}
 lean=around(rest['Rider_Hips'].translation,Matrix.Rotation(.10*q,4,'X'))
 for n in bones:
  if descendant(n,'Rider_Spine'):d[n]=lean@d[n]
 a0=d['Rider_RightArm'].translation
 # Bring the fist slightly inboard as it reaches, avoiding an overextended arm.
 target=lean@(wrist+Vector((.13*q,-.205*q,-.015*q)))
 knee=two_bone(a0,target,l1,l2,Vector((-1,.4,-.2)))
 d['Rider_RightArm']=aim_bone('Rider_RightArm',a0,elbow-shoulder,knee-a0)
 d['Rider_RightForeArm']=aim_bone('Rider_RightForeArm',knee,wrist-elbow,target-knee)
 aim=smooth(t/.10) if t<.10 else 1 if t<.34 else 1-smooth((t-.34)/(22/30-.34))
 rotation=Quaternion().slerp(axis.rotation_difference(Vector((.16,-1,-.16)).normalized()),aim).to_matrix().to_4x4()
 d[HAND]=rotation@rest[HAND];d[HAND].translation=target
 d['SpearTip']=d[HAND]@rest[HAND].inverted()@rest['SpearTip']
 key_pose(a,f,d)
 point=d[HAND]@rest[HAND].inverted()@tip
 tip_samples.append({'frame':f,'time':t,'tip_blender':list(point),'tip_gltf':[point.x,point.z,-point.y],'forward_world_at_scale_half':-point.y*.5})
a['loop']=False;a['strike_time']=8/30
# Mounted knockdown: whole connected mount rolls onto its side, settling on
# ground. It holds the final pose; no looping or disappearing body shortcut.
a=make_action('Death');all_meshes=[o for o in scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)]
for f in range(49):
 t=f/30;q=smooth(t/1.20);angle=math.radians(82)*q
 d={n:m.copy()for n,m in rest.items()}
 fall=Matrix.Rotation(angle,4,'Y')
 for n in bones:d[n]=fall@d[n]
 set_pose(d)
 deps=bpy.context.evaluated_depsgraph_get();minz=min((o.matrix_world@v.co).z for o in all_meshes for v in o.evaluated_get(deps).data.vertices)
 correction=Matrix.Translation((.20*q,0,max(0,-minz)))
 for n in bones:d[n]=correction@d[n]
 key_pose(a,f,d)
a['loop']=False;a['hold_last_frame']=True
# Linear sample interpolation and exact end poses are the game contract.
for a in bpy.data.actions:
 for layer in a.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='LINEAR'
rig.animation_data.action=bpy.data.actions['Idle_Loop'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_start=0;scene.frame_end=60;scene.frame_set(0)
scene['gameplay_variant']='Mounted Vanguard lancer';scene['runtime_uniform_scale']=.5
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/'horseman-lancer.blend'))
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
for o in all_meshes:o.select_set(True)
bpy.context.view_layer.objects.active=rig
out=ROOT/'.building-horseman-lancer.glb'
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_apply=False,export_materials='EXPORT',export_normals=True,export_texcoords=True,export_yup=True,export_extras=True,export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,export_force_sampling=True,export_skins=True,export_all_influences=False,export_rest_position_armature=True)
out.replace(ROOT/'horseman-lancer.glb')
report={'format':1,'input':str(INPUT.relative_to(ART)),'input_sha256':HASH,'runtime_scale':.5,'bone_count':len(bones),'clips':[{'name':'Idle_Loop','duration':2,'loop':True},{'name':'Walk_Loop','duration':1.2,'loop':True,'speed_authored':.65},{'name':'Trot_Loop','duration':.8,'loop':True,'speed_authored':1.25},{'name':'Thrust','duration':22/30,'loop':False,'strike_time':8/30},{'name':'Death','duration':1.6,'loop':False,'hold_last':True}],'spear':{'node':'Lancer Spear','hand_bone':HAND,'tip_bone':'SpearTip','grip_blender':list(grip),'length':3.19,'tip_samples':tip_samples},'faction_cloth':{'node':'Blue saddlecloth','material':'Faction cloth | Horse','texture':'horse-faction-cloth.png','neutral':True},'rider_faction_regions':faction_regions,'preserved':'All horse meshes and Walk/Trot channels; current rider except replaced right-hand sword. No edits to approved sources.'}
(SOURCE/'animation-report.json').write_text(json.dumps(report,indent=2)+'\n')
assert hashlib.sha256(INPUT.read_bytes()).hexdigest()==HASH
print('LANCER READY',len(bones),'bones; strike',tip_samples[8])
