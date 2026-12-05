"""Check the saved rider source and actual spear/head clearance at 30 fps."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ART=Path(__file__).resolve().parents[3]
SOURCE=ART/'characters/mounts/source/lizard-rider'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE/'lizard-rider.blend'))
rig=bpy.data.objects['LizardRiderRig'];scene=bpy.context.scene
required={'Idle_Loop','Walk_Loop','Trot_Loop','Thrust','Death'}
assert required <= set(bpy.data.actions.keys()), 'Saved source lost required actions'
rig.animation_data.action=bpy.data.actions['Thrust'];rig.animation_data.action_slot=rig.animation_data.action.slots[0]
spear=bpy.data.objects['Lancer Spear']
body_names=['Lizard continuous body legs and tail','Lizard broad wedge head','Lizard angular upper eyelids']
report=[]
minimum=1000
for frame in range(23):
    scene.frame_set(frame);deps=bpy.context.evaluated_depsgraph_get()
    obstacles={name:BVHTree.FromObject(bpy.data.objects[name],deps) for name in body_names}
    mesh=spear.evaluated_get(deps).data
    # The existing eight-sided shaft has nine profile rings. Sample its full
    # centerline between rings so long timber segments cannot hide a collision.
    centers=[sum((spear.matrix_world@mesh.vertices[j*8+i].co for i in range(8)),Vector())/8 for j in range(9)]
    radii=[max((spear.matrix_world@mesh.vertices[j*8+i].co-centers[j]).length for i in range(8)) for j in range(9)]
    closest={'clearance':1000}
    for j in range(8):
        count=max(2,math.ceil((centers[j+1]-centers[j]).length/.015))
        for sample in range(count+1):
            t=sample/count;co=centers[j].lerp(centers[j+1],t);radius=radii[j]*(1-t)+radii[j+1]*t
            for name,bvh in obstacles.items():
                hit,normal,index,distance=bvh.find_nearest(co)
                if hit is None:continue
                signed=distance
                clearance=signed-radius
                if clearance<closest['clearance']:closest={'clearance':clearance,'object':name,'point':list(co),'segment':j,'t':t}
    # The leaf tip itself is wider than the shaft and must also remain clear.
    for vertex in mesh.vertices[72:]:
        co=spear.matrix_world@vertex.co
        for name,bvh in obstacles.items():
            hit,normal,index,distance=bvh.find_nearest(co)
            if hit is None:continue
            signed=distance
            if signed<closest['clearance']:closest={'clearance':signed,'object':name,'point':list(co),'vertex':vertex.index}
    minimum=min(minimum,closest['clearance']);report.append({'frame':frame,**closest})

# Check posed-rest vertex weights independently of the authoring recipe.
mesh_count=0;triangles=0
for obj in scene.objects:
    if obj.type!='MESH' or not any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers):continue
    mesh_count+=1;triangles+=sum(len(p.vertices)-2 for p in obj.data.polygons)
    for vertex in obj.data.vertices:
        groups=[g for g in vertex.groups if g.weight>1e-8]
        assert 1<=len(groups)<=4,(obj.name,vertex.index,'joint influence count')
        assert abs(sum(g.weight for g in groups)-1)<.0001,(obj.name,vertex.index,'weight sum')
        assert all(math.isfinite(x) for x in vertex.co),(obj.name,vertex.index,'nonfinite vertex')
        assert all(obj.vertex_groups[g.group].name in rig.data.bones for g in groups)
result={'required_actions':sorted(required),'bones':len(rig.data.bones),'mesh_count':mesh_count,'triangles':triangles,'strike_frame':8,'sampled_attack_frames':23,'clearance_method':'nearest-surface distance of shaft centerline sampled every0.015 authoring units minus interpolated shaft radius; all spearhead vertices; against body, head and eyelid surfaces','minimum_clearance':minimum,'samples':report}
(SOURCE/'spear-clearance.json').write_text(json.dumps(result,indent=2)+'\n')
print('SPEAR HEAD MINIMUM CLEARANCE',minimum)
print('SOURCE CHECK',mesh_count,'meshes',triangles,'triangles',len(rig.data.bones),'bones')
assert minimum>.015, 'Spear needs at least0.015 authoring units clearance from the mount'
