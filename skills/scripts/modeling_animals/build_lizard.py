"""Build an original mirrored riding lizard, removable tack, and planted gaits.

Run using Blender --background --python-exit-code 1 --python this_file.py.
The approved concept is a design reference, never an imported geometry source.
"""
import bpy, bmesh, math, json, hashlib
from pathlib import Path
from mathutils import Vector, Matrix

ART = Path(__file__).resolve().parents[3]
ROOT = ART / 'characters/mounts'
SOURCE = ROOT / 'source/lizard'
SOURCE.mkdir(parents=True, exist_ok=True)
TAU = math.tau
FPS = 30
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.render.fps = FPS
anatomy = bpy.data.collections.new('Lizard anatomy')
tack = bpy.data.collections.new('Removable riding tack')
refs = bpy.data.collections.new('Modeling references - not exported')
for c in [anatomy,tack,refs]: scene.collection.children.link(c)
PALETTE = {'body':(0,0),'light':(0,1),'patch':(0,2),'belly':(0,3),
 'tan':(1,0),'ridge':(1,1),'leather':(1,2),'darkleather':(1,3),
 'bronze':(2,0),'iron':(2,1),'claw':(2,2),'black':(2,3),
 'cloth':(3,0),'shadow':(3,1),'amber':(3,2),'highlight':(3,3)}
FALLBACK = {'body':(.31,.37,.10),'light':(.43,.48,.17),'patch':(.18,.25,.08),
 'belly':(.68,.47,.17),'tan':(.65,.47,.24),'ridge':(.23,.29,.09),
 'leather':(.24,.12,.055),'darkleather':(.13,.06,.026),'bronze':(.48,.33,.15),
 'iron':(.19,.20,.20),'claw':(.7,.61,.40),'black':(.018,.018,.006),
 'cloth':(.7,.7,.7),'shadow':(.17,.23,.055),'amber':(.95,.54,.05),'highlight':(.96,.86,.59)}
atlas_path = SOURCE/'lizard-atlas.png'
atlas = bpy.data.images.load(str(atlas_path)) if atlas_path.exists() else None
if atlas: atlas.pack()
materials={}
for name,color in FALLBACK.items():
 m=bpy.data.materials.new('Lizard | '+name);m.diffuse_color=(*color,1);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.88
 bs.inputs['Base Color'].default_value=(*color,1)
 if atlas:
  tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=atlas
  m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
 materials[name]=m

def clamp(t): return min(1,max(0,t))
def blend(a,b,t):
 t=clamp(t);r={n:v*(1-t) for n,v in a.items()}
 for n,v in b.items():r[n]=r.get(n,0)+v*t
 return {n:v for n,v in r.items() if v>1e-6}
def body_weights(p):
 y=p[1]
 if y>2.6:return blend({'TailTip':1},{'TailEnd':1},(y-2.6)/.4)
 if y>2.0:return blend({'TailMid':1},{'TailTip':1},(y-2.0)/.6)
 if y>1.4:return blend({'TailBase':1},{'TailMid':1},(y-1.4)/.6)
 if y>.85:return blend({'Hips':1},{'TailBase':1},(y-.85)/.55)
 if y<-.7:return blend({'Neck':1},{'Head':1},(-y-.86)/.27)
 if y<-.43:return blend({'Chest':1},{'Neck':1},(-y-.43)/.30)
 return blend({'Chest':1},{'Hips':1},(y+.25)/.82)

BONES=[]
def bone(n,h,t,p=None):BONES.append(dict(name=n,head=h,tail=t,parent=p))
bone('Root',(0,0,0),(0,0,.2))
bone('Hips',(0,.52,.95),(0,.05,.95),'Root')
bone('Chest',(0,.05,.95),(0,-.55,1.02),'Hips')
bone('Neck',(0,-.55,1.02),(0,-1.04,1.43),'Chest')
bone('Head',(0,-1.04,1.43),(0,-1.90,1.43),'Neck')
for side,sign in [('L',1),('R',-1)]:
 bone('ForeUpper.'+side,(sign*.44,-.46,1.03),(sign*.82,-.27,.59),'Chest')
 bone('ForeLower.'+side,(sign*.82,-.27,.59),(sign*.82,-.73,.18),'ForeUpper.'+side)
 bone('ForeFoot.'+side,(sign*.82,-.73,.18),(sign*.82,-1.03,.10),'ForeLower.'+side)
 bone('HindUpper.'+side,(sign*.46,.62,1.04),(sign*.88,.94,.56),'Hips')
 bone('HindLower.'+side,(sign*.88,.94,.56),(sign*.85,.64,.18),'HindUpper.'+side)
 bone('HindFoot.'+side,(sign*.85,.64,.18),(sign*.85,.32,.10),'HindLower.'+side)
bone('TailBase',(0,.88,.88),(0,1.50,.71),'Hips')
bone('TailMid',(0,1.50,.71),(0,2.08,.52),'TailBase')
bone('TailTip',(0,2.08,.52),(0,2.65,.32),'TailMid')
bone('TailEnd',(0,2.65,.32),(0,3.13,.22),'TailTip')
bone('RiderSocket',(0,.10,1.48),(0,.10,1.65),'Chest')
specs={b['name']:b for b in BONES}

def make(name,verts,faces,cells='body',collection=anatomy,weights=None,mirror=False,smooth=True):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 bm=bmesh.new();bm.from_mesh(mesh)
 folded=[]
 for f in bm.faces:
  if len(f.verts)==4:
   a,b,c,d=[v.co for v in f.verts];n1=(b-a).cross(c-a);n2=(c-a).cross(d-a)
   if n1.length and n2.length and n1.normalized().dot(n2.normalized())<.15:folded.append(f)
 if folded:bmesh.ops.triangulate(bm,faces=folded,quad_method='BEAUTY')
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
 obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj)
 for mat in materials.values():mesh.materials.append(mat)
 names=list(materials)
 uv=mesh.uv_layers.new(name='Painted lizard atlas')
 for p in mesh.polygons:
  # Palette assignment is geometric where triangulation changed polygon count.
  cell=cells(p,mesh) if callable(cells) else cells
  p.material_index=names.index(cell);p.use_smooth=smooth
  row,col=PALETTE[cell];co=[mesh.vertices[i].co for i in p.vertices]
  axis=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=axis]
  lo=[min(v[a] for v in co) for a in axes];hi=[max(v[a] for v in co) for a in axes]
  for li,v in zip(p.loop_indices,co):
   u=(v[axes[0]]-lo[0])/max(1e-6,hi[0]-lo[0]);w=(v[axes[1]]-lo[1])/max(1e-6,hi[1]-lo[1])
   # A common broad planar patch avoids repeating a whole brush tile per quad.
   u=.49+v[axes[0]]*.035;w=.49+v[axes[1]]*.035
   uv.data[li].uv=((col+u)/4,1-(row+w)/4)
 groups={n:obj.vertex_groups.new(name=n) for n in specs}
 for v in mesh.vertices:
  w=weights(v.co,v.index) if callable(weights) else weights or body_weights(v.co)
  for n,value in w.items():groups[n].add([v.index],value,'REPLACE')
 if mirror:
  mod=obj.modifiers.new('Bilateral anatomical symmetry','MIRROR');mod.use_clip=True;mod.merge_threshold=.0001
  bpy.context.view_layer.objects.active=obj;obj.select_set(True)
  bpy.ops.object.modifier_apply(modifier=mod.name);obj.select_set(False)
 return obj

def loft(name,rings,cell='body',sides=12,collection=anatomy,weights=None,mirror=False,half=False,smooth=True):
 v=[];f=[];count=sides+1 if half else sides
 for center,rx,radial in rings:
  for j in range(count):
   a=math.pi*j/sides if half else TAU*j/sides
   v.append(tuple(Vector(center)+Vector((rx*math.sin(a),0,0))+Vector(radial)*math.cos(a)))
 for i in range(len(rings)-1):
  for j in range(count-1 if half else count):
   k=j+1 if half else (j+1)%count;f.append((i*count+j,i*count+k,(i+1)*count+k,(i+1)*count+j))
 for i in [0,len(rings)-1]:
  ci=len(v);v.append(rings[i][0])
  for j in range(count-1 if half else count):
   k=j+1 if half else (j+1)%count;f.append((ci,i*count+j,i*count+k))
 return make(name,v,f,cell,collection,weights,mirror,smooth)

def tube(name,points,radii,cell,collection=anatomy,weights=None,sides=8,mirror=False,smooth=True):
 points=[Vector(p) for p in points];v=[];f=[]
 for i,p in enumerate(points):
  tangent=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
  guide=Vector((1,0,0)) if abs(tangent.x)<.9 else Vector((0,0,1))
  u=tangent.cross(guide).normalized();w=tangent.cross(u).normalized();r=radii[i] if isinstance(radii,list) else radii
  for j in range(sides):v.append(tuple(p+r*(u*math.cos(TAU*j/sides)+w*math.sin(TAU*j/sides))))
 for i in range(len(points)-1):
  for j in range(sides):k=(j+1)%sides;f.append((i*sides+j,i*sides+k,(i+1)*sides+k,(i+1)*sides+j))
 f.extend([tuple(reversed(range(sides))),tuple((len(points)-1)*sides+j for j in range(sides))])
 return make(name,v,f,cell,collection,weights,mirror,smooth)

# One connected extrusion holds torso, neck, tail, and the two mirrored legs.
rings=[(3.13,.22,.012,.010),(2.85,.28,.045,.035),(2.53,.37,.085,.065),
 (2.17,.48,.15,.11),(1.80,.62,.23,.17),(1.42,.76,.31,.25),
 (1.08,.87,.37,.32),(.82,.93,.46,.40),(.48,.94,.54,.46),
 (.10,.94,.57,.46),(-.25,.96,.55,.45),(-.55,1.02,.44,.42),
 (-.75,1.18,.36,.35),(-.94,1.37,.31,.30),(-1.10,1.43,.26,.25)]
v=[];f=[];weights=[];count=9
for y,z,rx,rz in rings:
 for j in range(count):
  a=math.pi*j/8;p=(rx*math.sin(a),y,z+rz*math.cos(a));v.append(p);weights.append(body_weights(p))
for i in range(len(rings)-1):
 for j in range(8):
  if i in [7,10] and j in [3,4,5]:continue
  f.append((i*count+j,i*count+j+1,(i+1)*count+j+1,(i+1)*count+j))
for i in [0,len(rings)-1]:
 ci=len(v);v.append((0,rings[i][0],rings[i][1]));weights.append(body_weights(v[-1]))
 for j in range(8):f.append((ci,i*count+j,i*count+j+1))

def grow_leg(index,centers,prefix):
 prev=[index*count+j for j in range(3,7)]+[(index+1)*count+j for j in range(6,2,-1)]
 for row,(x,y,z,rx,ry,w) in enumerate(centers):
  cur=[]
  for j in range(8):
   a=math.radians(22.5+j*45);cur.append(len(v));v.append((x+rx*math.cos(a),y+ry*math.sin(a),z));weights.append(w)
  for j in range(8):k=(j+1)%8;f.append((prev[j],prev[k],cur[k],cur[j]))
  prev=cur
 f.append(tuple(prev))
grow_leg(10,[
 (.53,-.44,.93,.24,.23,blend({'Chest':1},{'ForeUpper.L':1},.72)),
 (.70,-.34,.76,.22,.21,{'ForeUpper.L':1}),
 (.82,-.27,.59,.19,.18,blend({'ForeUpper.L':1},{'ForeLower.L':1},.5)),
 (.84,-.43,.43,.14,.16,{'ForeLower.L':1}),
 (.83,-.62,.27,.14,.15,blend({'ForeLower.L':1},{'ForeFoot.L':1},.3)),
 (.82,-.73,.16,.18,.19,{'ForeFoot.L':1}),
 (.82,-.82,.07,.22,.27,{'ForeFoot.L':1})],'Fore')
grow_leg(7,[
 (.55,.65,.94,.28,.27,blend({'Hips':1},{'HindUpper.L':1},.72)),
 (.74,.81,.76,.27,.26,{'HindUpper.L':1}),
 (.88,.94,.56,.22,.20,blend({'HindUpper.L':1},{'HindLower.L':1},.5)),
 (.88,.83,.39,.16,.18,{'HindLower.L':1}),
 (.86,.69,.23,.15,.16,blend({'HindLower.L':1},{'HindFoot.L':1},.35)),
 (.85,.59,.12,.20,.22,{'HindFoot.L':1}),
 (.85,.52,.065,.24,.29,{'HindFoot.L':1})],'Hind')
def body_cell(p,mesh):
 center=p.center
 if center.z<.94 and p.normal.z<-.25:return 'belly'
 return 'body'
body=make('Lizard continuous body legs and tail',v,f,body_cell,weights=lambda p,i:weights[i],mirror=True)
# Preserve broad shoulder/thigh volume around the existing skeletal centers.
for vertex in body.data.vertices:
 groups={body.vertex_groups[g.group].name:g.weight for g in vertex.groups}
 for prefix in ['Fore','Hind']:
  side='L' if vertex.co.x>=0 else 'R';upper=prefix+'Upper.'+side;lower=prefix+'Lower.'+side
  strength=groups.get(upper,0)+groups.get(lower,0)
  if strength>.4:
   sign=1 if side=='L' else -1
   center_x=sign*(.76 if prefix=='Fore' else .79)
   vertex.co.x=center_x+(vertex.co.x-center_x)*(1+.16*strength)
   center_y=(-.43 if prefix=='Fore' else .78)
   vertex.co.y=center_y+(vertex.co.y-center_y)*(1+.13*strength)

# Flattened broad gecko-like face, with a generous jaw and a long closed smile.
head_rings=[((0,-.98,1.43),.23,(0,0,.24)),((0,-1.19,1.47),.37,(0,0,.29)),
 ((0,-1.43,1.46),.47,(0,0,.30)),((0,-1.70,1.43),.43,(0,0,.26)),
 ((0,-1.94,1.40),.33,(0,0,.19)),((0,-2.04,1.39),.24,(0,0,.13))]
def head_cell(p,mesh):return 'belly' if p.center.z<1.34 else 'light' if p.normal.z>.45 else 'body'
loft('Lizard broad wedge head',head_rings,head_cell,sides=8,half=True,mirror=True,weights={'Head':1})
# Deliberate crease follows the cheek and closes across the flat front muzzle.
tube('Lizard mouth crease',[(.05,-2.045,1.345),(.24,-2.015,1.332),(.35,-1.91,1.323),(.425,-1.72,1.327),(.454,-1.49,1.337),(.38,-1.30,1.39)],.010,'black',weights={'Head':1},sides=5,mirror=True)
tube('Lizard raised cheek rim',[(.08,-2.047,1.367),(.24,-2.02,1.356),(.36,-1.91,1.347),(.439,-1.70,1.351),(.46,-1.49,1.365)],.014,'light',weights={'Head':1},sides=6,mirror=True)

def almond(name,center,normal,width,height,cell,depth=.012):
 c=Vector(center);n=Vector(normal).normalized();u=n.cross(Vector((0,0,1))).normalized();up=u.cross(n).normalized()
 outline=[(-1,0),(-.55,.80),(.1,.70),(.72,.28),(1,-.1),(.5,-.72),(-.2,-.8),(-.7,-.45)]
 verts=[tuple(c+n*depth)]+[tuple(c+u*a*width+up*b*height) for a,b in outline]
 faces=[(0,j+1,(j+1)%8+1) for j in range(8)]
 return make(name,verts,faces,cell,weights={'Head':1},mirror=True,smooth=False)
eye_center=Vector((.405,-1.53,1.562));eye_normal=Vector((.88,-.46,.10)).normalized()
almond('Lizard dark recessed eye socket',eye_center,eye_normal,.245,.135,'shadow',.017)
almond('Lizard amber slit eyes',eye_center+eye_normal*.012,eye_normal,.217,.106,'amber',.024)
u=eye_normal.cross(Vector((0,0,1))).normalized();up=u.cross(eye_normal).normalized();c=eye_center+eye_normal*.042
make('Lizard vertical slit pupils',[tuple(c+up*.073),tuple(c+u*.021),tuple(c-up*.078),tuple(c-u*.021)],[(0,1,2,3)],'black',weights={'Head':1},mirror=True,smooth=False)
gc=c+u*.033+up*.045+eye_normal*.003
make('Lizard eye glints',[tuple(gc+up*.012),tuple(gc+u*.009),tuple(gc-up*.012),tuple(gc-u*.009)],[(0,1,2,3)],'highlight',weights={'Head':1},mirror=True,smooth=False)
tube('Lizard angular upper eyelids',[tuple(eye_center-u*.245+up*.015),tuple(eye_center-u*.12+up*.12),tuple(eye_center+u*.05+up*.112),tuple(eye_center+u*.22+up*.015)], [.042,.052,.045,.028],'ridge',weights={'Head':1},sides=5,mirror=True,smooth=False)
almond('Lizard nostrils',(.245,-1.962,1.478),(.55,-.80,.2),.045,.025,'black',.004)

# Three toes on each foot have actual thick claw wedges, independent of the leg.
for prefix,x,y in [('Fore',.82,-.84),('Hind',.85,.51)]:
 for j,offset in enumerate([-.14,0,.14]):
  endy=y-.24-(.045 if j==1 else 0)
  tube('Lizard '+prefix+' toe '+str(j),[(x+offset*.7,y,.13),(x+offset,y-.15,.105),(x+offset,endy,.075)], [.092,.080,.045],'body',weights={prefix+'Foot.L':1},sides=7,mirror=True)
  loft('Lizard '+prefix+' claw '+str(j),[((x+offset,endy+.035,.078),.060,(0,0,.055)),((x+offset,endy-.075,.055),.040,(0,0,.035)),((x+offset,endy-.15,.025),.006,(0,0,.006))],'claw',sides=6,weights={prefix+'Foot.L':1},mirror=True,smooth=False)

# Modest dorsal scales clear the saddle and articulate with the neck or tail.
for i,(y,z,w,h) in enumerate([(-1.10,1.72,.11,.14),(-.85,1.62,.12,.16),
 (.77,1.34,.14,.16),(1.07,1.18,.14,.18),(1.39,1.01,.12,.18),
 (1.73,.80,.10,.16),(2.05,.62,.08,.12),(2.35,.48,.06,.09)]):
 verts=[(-w,y-.10,z),(w,y-.10,z),(w,y+.14,z),(-w,y+.14,z),(-w*.18,y+.075,z+h),(w*.18,y+.075,z+h)]
 make('Lizard dorsal ridge %02d'%i,verts,[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4),(3,2,1,0)],'ridge',weights=lambda p,i:body_weights(p),smooth=False)

# A separate curved leather seat sits over the back without covering the animal.
sv=[];sf=[];ys=[-.24,-.12,.10,.31,.43]
for y in ys:
 for x in [0,.15,.30,.40]:sv.append((x,y,1.46+.07*(abs(y-.10)/.34)**2-.15*(x/.40)**2))
for i in range(4):
 for j in range(3):a=i*4+j;sf.append((a,a+1,a+5,a+4))
seat=make('Lizard saddle seat',sv,sf,'leather',tack,{'Chest':1},mirror=True)
mod=seat.modifiers.new('Shaped leather thickness','SOLIDIFY');mod.thickness=.045
for label,y in [('pommel',-.235),('cantle',.425)]:
 tube('Lizard saddle '+label,[(-.39,y,1.35),(-.25,y,1.51),(0,y,1.57),(.25,y,1.51),(.39,y,1.35)],.035,'darkleather',tack,{'Chest':1},sides=7)
# Saddle flaps and girth use fitted continuous sections around the barrel.
for label,y in [('front',-.17),('rear',.31)]:
 path=[]
 for i in range(17):
  a=TAU*i/16;path.append((.595*math.sin(a),y,.94+.49*math.cos(a)))
 tube('Lizard saddle girth '+label,path,.033,'darkleather',tack,{'Chest':1},sides=6)
flap=[(.31,-.18,1.43),(.45,-.20,1.35),(.59,-.19,1.12),(.62,-.13,.92),(.59,.29,.90),(.56,.35,1.17),(.42,.33,1.39)]
obj=make('Lizard saddle leather side flaps',flap,[(0,1,2,3,4,5,6)],'leather',tack,{'Chest':1},mirror=True,smooth=False)
obj.modifiers.new('Leather flap thickness','SOLIDIFY').thickness=.022
for side in [-1,1]:
 x=side*.64
 tube('Lizard stirrup leather '+str(side),[(side*.37,-.08,1.41),(side*.58,-.08,1.11),(x,-.08,.78)],.026,'darkleather',tack,{'Chest':1},sides=5)
 tube('Lizard stirrup '+str(side),[(x,-.08,.79),(x,-.19,.73),(x,-.21,.57),(x,.05,.57),(x,.03,.73),(x,-.08,.79)],.021,'bronze',tack,{'Chest':1},sides=5)
 tube('Lizard stirrup tread '+str(side),[(x,-.21,.575),(x,.05,.575)],.027,'iron',tack,{'Chest':1},sides=5)
# Broad but restrained head harness with rings for hand-fitted reins.
tube('Lizard bridle cheek straps',[(.31,-1.17,1.70),(.40,-1.17,1.43),(.445,-1.40,1.32),(.445,-1.57,1.33),(.36,-1.82,1.35)],.025,'leather',tack,{'Head':1},sides=6,mirror=True)
path=[]
for j in range(17):
 a=TAU*j/16;path.append((.405*math.sin(a),-1.76,1.43+.242*math.cos(a)))
tube('Lizard nose harness',path,.025,'leather',tack,{'Head':1},sides=6)
for label,(x,y,z) in [('bit',(.455,-1.57,1.38)),('cheek',(.44,-1.31,1.52))]:
 path=[(x,y-.045,z-.045),(x,y+.045,z-.045),(x,y+.045,z+.045),(x,y-.045,z+.045),(x,y-.045,z-.045)]
 tube('Lizard bridle '+label+' rings',path,.013,'bronze',tack,{'Head':1},sides=5,mirror=True,smooth=False)

# Enlarge the face and attached tack together around its neck junction.
for collection in [anatomy,tack]:
 for obj in collection.objects:
  if obj.type!='MESH':continue
  head_only=all(len(v.groups)==1 and obj.vertex_groups[v.groups[0].group].name=='Head' for v in obj.data.vertices)
  if head_only:
   for vertex in obj.data.vertices:
    vertex.co.x*=1.18
    vertex.co.y=-1.04+(vertex.co.y+1.04)*1.10
    vertex.co.z=1.43+(vertex.co.z-1.43)*1.18

# Bake non-armature modifiers while preserving editable component separation.
meshes=[o for c in [anatomy,tack] for o in c.objects if o.type=='MESH']
for o in meshes:
 bpy.context.view_layer.objects.active=o
 for mod in list(o.modifiers):bpy.ops.object.modifier_apply(modifier=mod.name)
def frame(h,t):
 h,t=Vector(h),Vector(t);y=(t-h).normalized();x=Vector((1,0,0));x=(x-y*x.dot(y)).normalized();z=x.cross(y).normalized()
 m=Matrix((x,y,z)).transposed().to_4x4();m.translation=h;return m
arm=bpy.data.armatures.new('Original lizard skeleton');rig=bpy.data.objects.new('LizardRig',arm);scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for b in BONES:
 eb=arm.edit_bones.new(b['name']);eb.matrix=frame(b['head'],b['tail']);eb.length=(Vector(b['tail'])-Vector(b['head'])).length
 if b['parent']:eb.parent=arm.edit_bones[b['parent']]
bpy.ops.object.mode_set(mode='OBJECT')
rest={b.name:b.matrix_local.copy() for b in arm.bones}
for o in meshes:
 mod=o.modifiers.new('Lizard skeletal deformation','ARMATURE');mod.object=rig;o.parent=rig
 # A mirrored group may be empty, but nonzero influences must be normalized.
 for v in o.data.vertices:
  s=sum(g.weight for g in v.groups)
  if abs(s-1)>1e-5:
   for g in v.groups:o.vertex_groups[g.group].add([v.index],g.weight/s,'REPLACE')
rig['forward']='Blender -Y; glTF +Z';rig['rider_socket']='RiderSocket';rig['authoring']='Original procedural CC0 model and animation'

# Camera-aligned reference boards retain the approved orthographic modeling cues.
refpath=SOURCE/'turnaround.png'
if refpath.exists():
 refimage=bpy.data.images.load(str(refpath));refimage.pack()
 refmat=bpy.data.materials.new('Modeling reference - excluded from export');refmat.use_nodes=True
 refshader=refmat.node_tree.nodes.get('Principled BSDF');reftex=refmat.node_tree.nodes.new('ShaderNodeTexImage');reftex.image=refimage
 refmat.node_tree.links.new(reftex.outputs['Color'],refshader.inputs['Base Color'])
 boards=[('Front',[(-1.4,-2.5,0),(1.4,-2.5,0),(1.4,-2.5,2.5),(-1.4,-2.5,2.5)],(0,.5,.5,1)),
 ('Right',[(-1.8,3.2,0),(-1.8,-2.3,0),(-1.8,-2.3,2.4),(-1.8,3.2,2.4)],(.5,.5,1,1)),
 ('Rear',[(1.4,3.5,0),(-1.4,3.5,0),(-1.4,3.5,2.5),(1.4,3.5,2.5)],(0,0,.5,.5)),
 ('Top',[(-1.5,3.2,-.15),(1.5,3.2,-.15),(1.5,-2.3,-.15),(-1.5,-2.3,-.15)],(.5,0,1,.5))]
 for label,verts,rect in boards:
  mesh=bpy.data.meshes.new(label+' reference board');mesh.from_pydata(verts,[],[(0,1,2,3)]);mesh.materials.append(refmat)
  obj=bpy.data.objects.new(label+' modeling reference',mesh);refs.objects.link(obj);obj.hide_render=True;obj.hide_set(True)
  uv=mesh.uv_layers.new(name='Reference panel');u0,v0,u1,v1=rect
  for li,co in zip(mesh.polygons[0].loop_indices,[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]):uv.data[li].uv=co
  obj['not_exported']=True;obj['reference_role']='Approved design modeling reference'

def around(p,r):return Matrix.Translation(Vector(p))@r@Matrix.Translation(-Vector(p))
def length(n):return (Vector(specs[n]['tail'])-Vector(specs[n]['head'])).length
def solve(a,b,l1,l2,pole):
 d=b-a;dist=d.length
 if not abs(l1-l2)+1e-5<dist<l1+l2-1e-5:raise ValueError(('Unreachable lizard foot',dist,l1+l2,a[:],b[:]))
 e=d/dist;pole=(pole-e*pole.dot(e)).normalized();x=(l1*l1-l2*l2+dist*dist)/(2*dist)
 return a+e*x+pole*math.sqrt(max(0,l1*l1-x*x))

CLIPS=[dict(name='Walk_Loop',duration=1.2,frames=36,speed=.65,stance=.68,lift=.13,bob=.014,offsets={'LH':0,'LF':.25,'RH':.5,'RF':.75}),
 dict(name='Trot_Loop',duration=.8,frames=24,speed=1.25,stance=.51,lift=.20,bob=.026,offsets={'LF':0,'RH':0,'RF':.5,'LH':.5})]
def foot_target(clip,phase,label):
 p=(phase-clip['offsets'][label])%1;duty=clip['stance'];dist=clip['speed']*clip['duration']*duty;half=dist/2;lift=0;pitch=0
 if p<duty:offset=-half+dist*p/duty;contact=True
 else:
  s=(p-duty)/(1-duty);h00=2*s**3-3*s*s+1;h10=s**3-2*s*s+s;h01=-2*s**3+3*s*s;h11=s**3-s*s;vel=clip['speed']*clip['duration']*(1-duty)
  offset=h00*half+h10*vel-h01*half+h11*vel;lift=clip['lift']*math.sin(math.pi*s)**2;pitch=.16*math.sin(math.pi*s)**2;contact=False
 name=('Fore' if label[1]=='F' else 'Hind')+'Foot.'+label[0];target=Vector(specs[name]['head']);target.y+=offset;target.z+=lift
 return target,pitch,contact

def pose_for(clip,phase):
 d={n:m.copy() for n,m in rest.items()};bob=-.025+clip['bob']*math.cos(2*TAU*phase)
 torso=Matrix.Translation((0,0,bob))@around((0,.1,.95),Matrix.Rotation(.022*math.sin(TAU*phase),4,'Z')@Matrix.Rotation(.018*math.sin(TAU*phase),4,'Y'))
 d['Root']=Matrix.Translation((0,0,bob))@rest['Root']
 for n in ['Hips','Chest','RiderSocket']:d[n]=torso@rest[n]
 neck=torso@around(specs['Neck']['head'],Matrix.Rotation(.022*math.sin(TAU*phase+.4),4,'X'))
 d['Neck']=neck@rest['Neck'];d['Head']=neck@rest['Head']
 contacts={}
 for label in ['LF','RF','LH','RH']:
  prefix='Fore' if label[1]=='F' else 'Hind';side=label[0];up=prefix+'Upper.'+side;low=prefix+'Lower.'+side;foot=prefix+'Foot.'+side
  target,pitch,contact=foot_target(clip,phase,label);hip=torso@Vector(specs[up]['head'])
  basehip=Vector(specs[up]['head']);baseknee=Vector(specs[low]['head']);basefoot=Vector(specs[foot]['head'])
  basedirection=(basefoot-basehip).normalized()
  pole=baseknee-basehip-basedirection*(baseknee-basehip).dot(basedirection)
  pole=torso.to_3x3()@pole
  knee=solve(hip,target,length(up),length(low),pole)
  def aim(n,h,t):
   old=(Vector(specs[n]['tail'])-Vector(specs[n]['head'])).normalized();new=(t-h).normalized()
   matrix=old.rotation_difference(new).to_matrix().to_4x4()@rest[n];matrix.translation=h;return matrix
  d[up]=aim(up,hip,knee);d[low]=aim(low,knee,target)
  m=Matrix.Rotation(pitch,4,'X')@rest[foot].to_3x3().to_4x4();m.translation=target;d[foot]=m
  contacts[label]={'contact':contact,'ankle':list(target)}
 tail=torso
 for i,n in enumerate(['TailBase','TailMid','TailTip','TailEnd']):
  tail=tail@around(specs[n]['head'],Matrix.Rotation(.11*math.sin(TAU*phase-i*.6),4,'Z')@Matrix.Rotation(.018*math.sin(TAU*phase-i*.4),4,'X'));d[n]=tail@rest[n]
 return d,contacts

rig.animation_data_create()
def action(n):
 a=bpy.data.actions.new(n);a.use_fake_user=True;rig.animation_data.action=a;return a
def key_pose(d,f,previous):
 for b in BONES:
  n=b['name'];p=b['parent'];local=rest[p].inverted()@rest[n] if p else rest[n];posed=d[p].inverted()@d[n] if p else d[n]
  loc,rot,scale=(local.inverted()@posed).decompose();rot.normalize()
  if n in previous and previous[n].dot(rot)<0:rot.negate()
  previous[n]=rot.copy();pb=rig.pose.bones[n];pb.rotation_mode='QUATERNION';pb.location=loc;pb.rotation_quaternion=rot;pb.scale=(1,1,1)
  pb.keyframe_insert('location',frame=f,group=n);pb.keyframe_insert('rotation_quaternion',frame=f,group=n)
def linear(a):
 for layer in a.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='LINEAR'
report_clips=[]
for clip in CLIPS:
 a=action(clip['name']);prev={};samples=[]
 for f in range(clip['frames']+1):
  phase=0 if f==clip['frames'] else f/clip['frames'];d,feet=pose_for(clip,phase);key_pose(d,f,prev);samples.append({'frame':f,'feet':feet})
 linear(a);a['loop']=True;a['forward_speed']=clip['speed'];report_clips.append({**clip,'contact_samples':samples,'stride_length':clip['speed']*clip['duration']})
a=action('Idle_Loop');prev={}
for f in range(61):
 phase=0 if f==60 else f/60;d={n:m.copy() for n,m in rest.items()}
 for n in ['Neck','Head']:d[n]=around(specs['Neck']['head'],Matrix.Rotation(.012*math.sin(TAU*phase),4,'X'))@rest[n]
 tail=Matrix.Identity(4)
 for i,n in enumerate(['TailBase','TailMid','TailTip','TailEnd']):
  tail=tail@around(specs[n]['head'],Matrix.Rotation(.045*math.sin(TAU*phase-i*.35),4,'Z'));d[n]=tail@rest[n]
 key_pose(d,f,prev)
linear(a);a['loop']=True
a=action('Death');prev={}
for f in range(49):
 t=min(1,f/36);q=t*t*(3-2*t);roll=Matrix.Rotation(math.radians(76)*q,4,'Y');d={n:roll@m for n,m in rest.items()}
 key_pose(d,f,prev);scene.frame_set(f);bpy.context.view_layer.update()
 deps=bpy.context.evaluated_depsgraph_get();minz=min((o.matrix_world@v.co).z for o in meshes for v in o.evaluated_get(deps).data.vertices)
 trans=Matrix.Translation((.13*q,0,max(0,-minz)));d={n:trans@m for n,m in d.items()};key_pose(d,f,prev)
linear(a);a['loop']=False;a['hold_last_frame']=True

# Keep original rest geometry available as bare and tack-only static exports.
def export(filename,with_tack=True,with_body=True,animated=True):
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
 for c in ([anatomy] if with_body else [])+([tack] if with_tack else []):
  for o in c.objects:
   if o.type=='MESH':o.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.ops.export_scene.gltf(filepath=str(ROOT/filename),export_format='GLB',use_selection=True,export_apply=False,export_texcoords=True,export_normals=True,export_materials='EXPORT',export_yup=True,export_extras=True,export_animations=animated,export_animation_mode='ACTIONS',export_frame_range=False,export_force_sampling=True,export_skins=True,export_all_influences=False,export_rest_position_armature=True)
rig.animation_data.action=bpy.data.actions['Idle_Loop'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_start=0;scene.frame_end=60;scene.frame_set(0)
scene['rider_socket']='LizardRig / RiderSocket';scene['forward']='Blender -Y; glTF +Z'
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/'lizard-animated.blend'))
export('lizard-animated.glb');export('lizard-bare-animated.glb',False);export('lizard-saddle.glb',True,False,False)
rig.data.pose_position='REST';export('lizard.glb',True,True,False);export('lizard-bare.glb',False,True,False);rig.data.pose_position='POSE'
geometry=[]
for o in meshes:
 o.data.calc_loop_triangles();geometry.append({'name':o.name,'vertices':len(o.data.vertices),'triangles':len(o.data.loop_triangles),'collection':'anatomy' if o in anatomy.objects[:] else 'tack'})
report={'format':1,'bones':BONES,'bone_count':len(BONES),'clips':report_clips,'geometry':geometry,'rider_socket':{'bone':'RiderSocket','position':[0,.1,1.48]},'forward':{'blender':'-Y','gltf':'+Z'},'fps':FPS,'root_motion':False,'source_speed_units_per_second':{'walk':.65,'trot':1.25},'atlas':str(atlas_path.relative_to(ART)) if atlas else None}
(SOURCE/'animation-report.json').write_text(json.dumps(report,indent=2)+'\n')
(SOURCE/'license.md').write_text('# Original Polyworld riding lizard\n\nOriginal mesh, rig, animations, and removable tack created for the Polyworld project with procedural Blender authoring. Dedicated under CC0-1.0. The generated design reference and painted atlas are recorded alongside their prompts. No third-party mesh or animation inputs. Authoring code uses the repository LICENSE-CODE.\n')
inputs=[]
for name in ['concept.png','concept-prompt.txt','turnaround.png','turnaround-prompt.txt','lizard-atlas.png','lizard-atlas-prompt.txt']:
 path=SOURCE/name
 if path.exists():inputs.append({'path':str(path.relative_to(ART)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,'source':'Original imagegen concept/reference/painted texture for this project','license':'CC0-1.0'})
(SOURCE/'provenance.json').write_text(json.dumps({'title':'Polyworld giant riding lizard','creator':'Polyworld project with OpenAI Codex','license':'CC0-1.0','process':'Original mirrored procedural Blender geometry, manually specified skeletal weights, analytic planted quadruped gaits, original low-poly tack.','concept':'concept.png','atlas':'lizard-atlas.png','source_script':'skills/scripts/modeling_animals/build_lizard.py','inputs':inputs,'dependencies':[]},indent=2)+'\n')
print('LIZARD BUILT',sum(o['triangles'] for o in geometry),'triangles',len(BONES),'bones')
