"""Audit exported-source weights, gait leg volume, and closed anatomical mesh."""
import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector
ART=Path(__file__).resolve().parents[3];SOURCE=ART/'characters/mounts/source/lizard'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE/'lizard-animated.blend'))
rig=bpy.data.objects['LizardRig'];body=bpy.data.objects['Lizard continuous body legs and tail']
report={'topology':{},'samples':[]}
bm=bmesh.new();bm.from_mesh(body.data)
report['topology']={'vertices':len(bm.verts),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'zero_area_faces':sum(f.calc_area()<1e-10 for f in bm.faces)}
bm.free()
assert report['topology']['nonmanifold_edges']==0,report['topology']
assert report['topology']['zero_area_faces']==0,report['topology']
for obj in bpy.data.objects:
 if obj.type!='MESH' or obj.parent!=rig:continue
 for v in obj.data.vertices:
  assert 0<len(v.groups)<=4,(obj.name,v.index,len(v.groups))
  assert abs(sum(g.weight for g in v.groups)-1)<1e-5
  if abs(v.co.x)>.65 and 'body legs' in obj.name:
   expected='.L' if v.co.x>0 else '.R'
   assert all(not obj.vertex_groups[g.group].name.endswith('.R' if expected=='.L' else '.L') for g in v.groups if g.weight>.001),(v.index,v.co[:],[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups])
for clip,count in [('Idle_Loop',60),('Walk_Loop',36),('Trot_Loop',24)]:
 rig.animation_data.action=bpy.data.actions[clip];rig.animation_data.action_slot=rig.animation_data.action.slots[0]
 for f in range(count+1):
  bpy.context.scene.frame_set(f);deps=bpy.context.evaluated_depsgraph_get();eval_body=body.evaluated_get(deps)
  sample={'clip':clip,'frame':f,'bounds':[],'max_rigidity_error':0}
  coords=[v.co for v in eval_body.data.vertices]
  sample['bounds']=[[min(v[a] for v in coords),max(v[a] for v in coords)] for a in range(3)]
  for v in body.data.vertices:
   if len(v.groups)!=1 or abs(v.groups[0].weight-1)>1e-5:continue
   name=body.vertex_groups[v.groups[0].group].name
   predicted=rig.pose.bones[name].matrix@rig.data.bones[name].matrix_local.inverted()@v.co
   err=(predicted-coords[v.index]).length;sample['max_rigidity_error']=max(sample['max_rigidity_error'],err)
  assert sample['max_rigidity_error']<1e-4,sample
  report['samples'].append(sample)
(SOURCE/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('LIZARD CHECK PASSED',report['topology'],len(report['samples']),'sampled poses')
