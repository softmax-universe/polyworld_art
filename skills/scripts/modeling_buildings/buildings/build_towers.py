"""Build the approved LvD tower variants with the existing shared trim."""

import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

Root = Path(__file__).resolve().parent
source = (Root/'build_scene.py').read_text()
helpers, setup = source.split('bpy.ops.wm.read_factory_settings(use_empty=True)',1)
exec(compile(helpers,str(Root/'build_scene.py'),'exec'),globals())
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(compile(setup.split('wing=makeWing()')[0],
  str(Root/'build_scene.py'),'exec'),globals())
Scale = 1.4

def timber(name, start, end, width=.16, mirrored=False):
  """Align the painted timber grain along a structural member."""
  obj = beam(name,start,end,width,mirrored=mirrored)
  axis = (Vector(end)-Vector(start)).normalized()
  for face in obj.data.polygons:
    points = [obj.data.vertices[index].co for index in face.vertices]
    values = [point.dot(axis) for point in points]
    low,high = min(values),max(values)
    if high-low < .01:
      continue
    side = face.normal.cross(axis).normalized()
    across = [point.dot(side) for point in points]
    left,right = min(across),max(across)
    for loop in face.loop_indices:
      point = obj.data.vertices[obj.data.loops[loop].vertex_index].co
      u = .29+.33*(point.dot(side)-left)/max(.001,right-left)
      v = .035+.93*(point.dot(axis)-low)/(high-low)
      obj.data.uv_layers.active.data[loop].uv = tileUv('wood',u,v)
  return obj

def observation(stage='complete'):
  """Build the same grounded post layout at three construction stages."""
  group = useCollection('Observation '+stage)
  for x in (-1,1):
    for y in (-1,1):
      box('Observation stone foot',(x,y,.12),(.43,.43,.24),
        'stone',edge=.04)
  if stage == 'foundation':
    return group
  for y in (-1,1):
    timber('Observation mirrored splayed legs',(.99,y,.20),
      (.83,y*.83,2.42),.28,mirrored=True)
  for y in (-1,1):
    timber('Observation front rear X brace',(-.96,y*.96,.70),
      (.87,y*.87,2.05),.17)
    timber('Observation front rear X brace',(.96,y*.96,.70),
      (-.87,y*.87,2.05),.17)
  for x in (-1,1):
    timber('Observation side X brace',(x*.96,-.96,.70),
      (x*.87,.87,2.05),.17)
    timber('Observation side X brace',(x*.96,.96,.70),
      (x*.87,-.87,2.05),.17)
  for y in (-.90,.90):
    box('Observation platform bearer',(0,y,2.36),(2.12,.19,.24),'wood')
  for x in (-.94,.94):
    box('Observation side bearer',(x,0,2.36),(.20,2.12,.24),'wood')
  for x in (-.95,.95):
    for y in (-.95,.95):
      box('Observation railing post',(x,y,2.88),(.19,.19,.90),'wood')
  if stage == 'walls':
    return group
  for row in range(7):
    box('Observation deck plank',(0,(row-3)*.28,2.49),
      (2.12,.275,.12),'wood',edge=.008)
  for y in (-.95,.95):
    for z in (2.80,3.20):
      box('Observation front rear rail',(0,y,z),(1.90,.13,.13),'wood')
    for x in (-.48,.48):
      box('Observation front rear baluster',(x,y,3.0),(.10,.10,.40),'wood')
  for z in (2.80,3.20):
    box('Observation left rail',(-.95,0,z),(.13,1.90,.13),'wood')
    for y in (-.65,.65):
      box('Observation right opening rail',(.95,y,z),(.13,.60,.13),'wood')
  for y in (-.48,.48):
    box('Observation left baluster',(-.95,y,3.0),(.10,.10,.40),'wood')
  for y in (-.34,.34):
    box('Observation ladder opening post',(.95,y,2.92),(.13,.13,.82),'wood')
    timber('Observation ladder stile',(1.33,y,.01),(1.01,y,2.68),.10)
  for rung in range(9):
    z = .23+rung*.265
    x = 1.33-(z-.01)/2.67*.32
    timber('Observation ladder rung',(x,-.34,z),(x,.34,z),.09)
  for x in (-1,1):
    for y in (-1,1):
      box('Observation iron leg strap',(x*.94,y*.94,1.03),
        (.31,.31,.11),'gray',edge=.01,material=Iron)
  banner('Observation front faction banner',0,-1.075,2.49,.43,.68)
  group['design'] = 'Approved roofless four-post observation platform.'
  return group

def crown():
  """Form a connected hexagonal parapet ring with six corner merlons."""
  verts,faces = [],[]
  for z,r in [(3.25,1.11),(3.48,1.11),(3.25,.86),(3.48,.86)]:
    verts.extend([(r*math.cos(i*Pi/3),r*math.sin(i*Pi/3),z)
      for i in range(6)])
  for i in range(6):
    j = (i+1)%6
    faces += [(i,j,6+j,6+i),(12+j,12+i,18+i,18+j),
      (6+i,6+j,18+j,18+i),(j,i,12+i,12+j)]
  bevel(meshObject('Cannon continuous open crown',verts,faces,'stone'),.015)
  for sector in range(6):
    angle = sector*Pi/3
    footprint = []
    for radius,theta in [(1.13,angle-Pi/12),(1.13,angle+Pi/12),
      (.83,angle+Pi/12),(.83,angle-Pi/12)]:
      footprint.append((radius*math.cos(theta),radius*math.sin(theta)))
    vertices = [(x,y,z) for z in (3.45,3.97) for x,y in footprint]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
      (2,3,7,6),(3,0,4,7)]
    bevel(meshObject('Cannon crown corner merlon',vertices,faces,'stone'),.025)

def barrel():
  """Lathe a low-poly cannon with a real recessed muzzle and bands."""
  profile = [(.43,.08),(.34,.22),(.18,.245),(-.10,.235),
    (-.52,.19),(-.78,.185),(-.88,.245),(-1.03,.245),
    (-1.03,.145),(-.78,.145)]
  vertices,faces = [],[]
  for y,radius in profile:
    for i in range(12):
      angle = i*2*Pi/12
      vertices.append((radius*math.cos(angle),y,3.68+radius*math.sin(angle)))
  for ring in range(len(profile)-1):
    for i in range(12):
      j = (i+1)%12
      a,b = ring*12+i,ring*12+j
      faces.append((a,b,b+12,a+12))
  faces.append(tuple(reversed(range(12))))
  meshObject('Cannon hollow iron barrel',vertices,faces,'gray',material=Steel)
  disk = cylinder('Cannon recessed muzzle shadow',.142,.012,material=Dark)
  disk.rotation_euler.x = Pi/2
  disk.location = (0,-.777,3.68)
  ember = cylinder('Cannon recessed warm bore',.078,.014,material=Ember)
  ember.rotation_euler.x = Pi/2
  ember.location = (0,-.79,3.68)
  for y,r in [(.16,.267),(-.54,.212)]:
    vertices,faces = [],[]
    for depth in (y-.035,y+.035):
      for i in range(12):
        angle=i*2*Pi/12
        vertices.append((r*math.cos(angle),depth,3.68+r*math.sin(angle)))
    for i in range(12):
      j=(i+1)%12
      faces.append((i,j,12+j,12+i))
    meshObject('Cannon raised iron hoop',vertices,faces,'gray',material=Iron)

def cannon():
  """Reuse the archer masonry below its crown for the rook-shaped upgrade."""
  group = makeTower()
  group.name = 'Cannon tower'
  removed = ('Tower windowed lookout','Tower arched window',
    'Tower blue roof','Tower roof radial timber','Tower crenellation')
  for obj in list(group.objects):
    if obj.name.startswith(removed):
      bpy.data.objects.remove(obj,do_unlink=True)
  crown()
  box('Cannon carriage base',(0,.02,3.36),(.82,.85,.12),'wood')
  for x in (-.32,.32):
    box('Cannon carriage cheek',(x,.04,3.57),(.14,.70,.43),'wood',edge=.035)
    pin=cylinder('Cannon trunnion',.105,.045,material=Iron)
    pin.rotation_euler.y=Pi/2
    pin.location=(x*1.26,-.03,3.68)
  barrel()
  group['design'] = 'Approved roofless sixfold rook with low fire cannon.'
  return group

groups = [observation(),cannon(),observation('foundation'),observation('walls')]
slugs = ['tower_observation','tower_cannon',
  'tower_observation_foundation','tower_observation_walls']
for group in groups:
  for obj in group.objects:
    assert obj.parent is None
    obj.matrix_basis = Matrix.Scale(Scale,4) @ obj.matrix_basis
  group['door_scale_factor'] = Scale
  group['preview_height'] = 2.4
  group['preview_scale'] = 7.4
  group.asset_mark()
makeAssetScenes(groups)
bpy.context.window.scene = bpy.data.scenes[groups[0].name+' - Edit source']
bpy.ops.wm.save_as_mainfile(filepath=str(Root/'tower-variants.blend'))
sourceHash = hashlib.sha256((Root/'tower-variants.blend').read_bytes()).hexdigest()
exportSource = (Root/'export_glbs.py').read_text().split('sourcePath = Path')[0]
exec(compile(exportSource,str(Root/'export_glbs.py'),'exec'),globals())
Output = Root/'exports'/'tower_additions'
records,evidence = [],[]
origin = None
for index,(slug,group) in enumerate(zip(slugs,groups)):
  stage = ['foundation','walls'][index-2] if index >= 2 else ''
  record,item = exportAsset(slug,group.name,
    origin=origin if stage else None,
    subdirectory='construction/'+stage if stage else '')
  if index == 0:
    origin = item['blender_origin_offset']
  if stage:
    low,high = item['blender_bounds']
    record.update(building='tower_observation',stage=stage,
      completed_model='models/tower_observation.glb',
      placement_offset_after_polyworld_centering=[
        (low[0]+high[0])/2,low[2],-(low[1]+high[1])/2])
  records.append(record)
  evidence.append(item)
(Output/'tower-manifest.json').write_text(json.dumps({
  'models':records,'texture_source':'textures/buildings-atlas.png',
  'source_blend':'tower-variants.blend','source_sha256':sourceHash,
  'existing_archer_model':'models/tower.glb'},indent=2)+'\n')
(Root/'reviews/tower-export.json').write_text(json.dumps({
  'models':evidence,'source_sha256':sourceHash},indent=2)+'\n')
assert hashlib.sha256((Root/'tower-variants.blend').read_bytes()).hexdigest() == sourceHash
print('Exported two new tower forms and two observation construction stages.')
