"""Rig copies of the smooth LvD horse and author original in-place gaits.

The approved static source is read-only. Analytic planted-hoof trajectories
drive a new quadruped skeleton; no third-party rigs or animation are imported.
"""

import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


ART = Path(__file__).resolve().parents[3]
ROOT = ART / "characters/mounts"
SOURCE = ROOT / "source/horse"
FPS = 30
TAU = math.tau
STATIC_PATHS = [SOURCE/"horse.blend", ROOT/"horse.glb", ROOT/"horse-bare.glb"]
INPUT_HASHES = {str(path.relative_to(ART)): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in STATIC_PATHS}
CLIPS = [
    {"name":"Walk_Loop", "duration":1.2, "frames":36, "speed":.65,
     "stance":.68, "lift":.12, "lowering":-.055, "bob":.012,
     "offsets":{"LH":0, "LF":.25, "RH":.5, "RF":.75}},
    {"name":"Trot_Loop", "duration":.8, "frames":24, "speed":1.25,
     "stance":.48, "lift":.20, "lowering":-.080, "bob":.028,
     "offsets":{"LF":0, "RH":0, "RF":.5, "LH":.5}},
]

bpy.ops.wm.open_mainfile(filepath=str(SOURCE/"horse.blend"))
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.render.fps = FPS
anatomy = bpy.data.collections["Horse anatomy"]
tack = bpy.data.collections["Removable riding tack"]
meshes = [obj for collection in [anatomy,tack] for obj in collection.objects
          if obj.type == "MESH"]

# Freeze the approved evaluated geometry on copies before asymmetric weighting.
# This preserves UVs, vertex positions, face smooth flags, and materials.
depsgraph = bpy.context.evaluated_depsgraph_get()
geometry_before = {}
for obj in meshes:
    evaluated = obj.evaluated_get(depsgraph)
    data = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True,
                                         depsgraph=depsgraph)
    geometry_before[obj.name] = {
        "vertices":len(data.vertices), "polygons":len(data.polygons),
        "smooth_polygons":sum(poly.use_smooth for poly in data.polygons),
    }
    obj.modifiers.clear()
    obj.data = data
    obj.data.name = obj.name + " - rig-ready evaluated copy"
    obj.vertex_groups.clear()
for obj in list(anatomy.objects):
    if obj.type == "EMPTY" and obj.name == "Mount seat socket":
        bpy.data.objects.remove(obj,do_unlink=True)


def frame(head, tail):
    """Return a stable bone frame with local Y along the bone and lateral X."""
    head,tail = Vector(head),Vector(tail)
    y = (tail-head).normalized()
    x = Vector((1,0,0))
    x = (x-y*x.dot(y)).normalized()
    z = x.cross(y).normalized()
    matrix = Matrix((x,y,z)).transposed().to_4x4()
    matrix.translation = head
    return matrix


BONES = []
def add_bone(name, head, tail, parent=None):
    BONES.append({"name":name,"head":tuple(head),"tail":tuple(tail),"parent":parent})


add_bone("Root",(0,0,0),(0,0,.20))
add_bone("Hips",(0,.55,1.30),(0,.05,1.30),"Root")
add_bone("Chest",(0,.05,1.30),(0,-.53,1.40),"Hips")
add_bone("Neck",(0,-.53,1.40),(0,-.84,1.90),"Chest")
add_bone("Head",(0,-.84,1.90),(0,-1.38,1.70),"Neck")
for side,x in [("L",.29),("R",-.29)]:
    add_bone("ForeUpper."+side,(x,-.44,1.25),(x,-.48,.64),"Chest")
    add_bone("ForeLower."+side,(x,-.48,.64),(x,-.54,.17),"ForeUpper."+side)
    add_bone("ForeHoof."+side,(x,-.54,.17),(x,-.68,.12),"ForeLower."+side)
    add_bone("HindUpper."+side,(x,.60,1.25),(x,.53,.88),"Hips")
    add_bone("HindLower."+side,(x,.53,.88),(x,.66,.58),"HindUpper."+side)
    add_bone("HindCannon."+side,(x,.66,.58),(x,.57,.17),"HindLower."+side)
    add_bone("HindHoof."+side,(x,.57,.17),(x,.43,.12),"HindCannon."+side)
add_bone("TailBase",(0,.88,1.46),(0,1.10,1.15),"Hips")
add_bone("TailMid",(0,1.10,1.15),(0,1.18,.86),"TailBase")
add_bone("TailTip",(0,1.18,.86),(0,1.30,.56),"TailMid")
add_bone("RiderSocket",(0,.06,1.81),(0,.06,1.96),"Chest")

armature = bpy.data.armatures.new("Original LvD quadruped skeleton")
rig = bpy.data.objects.new("HorseRig",armature)
scene.collection.objects.link(rig)
rig.show_in_front = True
rig["forward"] = "Blender -Y; exported glTF +Z"
rig["source"] = "Original procedural quadruped rig and gait, CC0-1.0"
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for spec in BONES:
    bone = armature.edit_bones.new(spec["name"])
    bone.head = spec["head"]
    bone.tail = spec["tail"]
    bone.matrix = frame(spec["head"],spec["tail"])
    bone.length = (Vector(spec["tail"])-Vector(spec["head"])).length
    if spec["parent"]:
        bone.parent = armature.edit_bones[spec["parent"]]
bpy.ops.object.mode_set(mode="OBJECT")
rest = {bone.name:bone.matrix_local.copy() for bone in armature.bones}
specs = {item["name"]:item for item in BONES}


def saturate(value):
    return max(0,min(1,value))


def mix_weights(first, second, t):
    """Blend two small weight maps, dropping numerical crumbs."""
    t = saturate(t)
    result = {name:weight*(1-t) for name,weight in first.items()}
    for name,weight in second.items():
        result[name] = result.get(name,0)+weight*t
    return {name:weight for name,weight in result.items() if weight>1e-6}


def torso_weights(point):
    return mix_weights({"Chest":1},{"Hips":1},(point.y+.28)/.86)


def neck_weights(point):
    start = Vector((0,-.53,1.40))
    end = Vector((0,-.84,1.90))
    t = (point-start).dot(end-start)/(end-start).length_squared
    if t<.40:
        return mix_weights(torso_weights(point),{"Neck":1},t/.40)
    return mix_weights({"Neck":1},{"Head":1},(t-.86)/.34)


def limb_weights(point, hind):
    side = "L" if point.x>=0 else "R"
    z = point.z
    if hind:
        if z>.78:
            value=mix_weights({"HindLower."+side:1},{"HindUpper."+side:1},(z-.78)/.20)
        elif z>.48:
            value=mix_weights({"HindCannon."+side:1},{"HindLower."+side:1},(z-.48)/.20)
        else:
            value=mix_weights({"HindHoof."+side:1},{"HindCannon."+side:1},(z-.14)/.16)
    else:
        if z>.54:
            value=mix_weights({"ForeLower."+side:1},{"ForeUpper."+side:1},(z-.54)/.20)
        else:
            value=mix_weights({"ForeHoof."+side:1},{"ForeLower."+side:1},(z-.14)/.16)
    if z>.98:
        value=mix_weights(value,torso_weights(point),(z-.98)/.24)
    return value


def weights_for(obj,point):
    name=obj.name
    if name=="Horse continuous body, neck and legs":
        if point.z<1.22 and abs(point.x)>.13:
            if point.y<-.245:
                return limb_weights(point,False)
            if point.y>.34:
                return limb_weights(point,True)
        if point.y<-.43 and point.z>1.40:
            return neck_weights(point)
        return torso_weights(point)
    if name in {"Fore hoof","Hind hoof"}:
        return {("ForeHoof." if name.startswith("Fore") else "HindHoof.")+
                ("L" if point.x>=0 else "R"):1}
    if name=="Swept faceted tail":
        if point.z>1.28:
            return mix_weights({"TailBase":1},{"Hips":1},(point.z-1.28)/.21)
        if point.z>1.02:
            return mix_weights({"TailMid":1},{"TailBase":1},(point.z-1.02)/.26)
        return mix_weights({"TailTip":1},{"TailMid":1},(point.z-.73)/.29)
    if name.startswith("Mane"):
        return neck_weights(point)
    if name=="Relaxed reins":
        return mix_weights({"Head":1},{"Chest":1},(point.y+1.24)/.99)
    if obj in tack.objects[:]:
        if any(part in name.lower() for part in ["bridle","browband","noseband","bit rings"]):
            return {"Head":1}
        return torso_weights(point)
    return {"Head":1}


weight_report=[]
for obj in meshes:
    groups={name:obj.vertex_groups.new(name=name) for name in rest}
    max_influences=0
    for vertex in obj.data.vertices:
        weights=weights_for(obj,vertex.co)
        if len(weights)>4:
            weights=dict(sorted(weights.items(),key=lambda item:item[1],reverse=True)[:4])
        total=sum(weights.values())
        assert total>0
        for name,value in weights.items():
            groups[name].add([vertex.index],value/total,"REPLACE")
        max_influences=max(max_influences,len(weights))
    modifier=obj.modifiers.new("Original quadruped skin","ARMATURE")
    modifier.object=rig
    obj.parent=rig
    obj.matrix_parent_inverse=rig.matrix_world.inverted()
    weight_report.append({"name":obj.name,"vertices":len(obj.data.vertices),
                          "max_influences":max_influences,
                          "anatomy":obj in anatomy.objects[:]})


def around(point,rotation):
    point=Vector(point)
    return Matrix.Translation(point) @ rotation @ Matrix.Translation(-point)


def solve_two_bone(a,b,l1,l2,pole_sign=-1):
    """Solve a physical knee position while preserving both segment lengths."""
    a,b=Vector(a),Vector(b)
    delta=b-a
    distance=delta.length
    assert abs(l1-l2)+1e-5<distance<l1+l2-1e-5, ("Unreachable hoof",distance,l1+l2)
    direction=delta/distance
    pole=Vector((0,pole_sign,0))
    pole=(pole-direction*pole.dot(direction)).normalized()
    along=(l1*l1-l2*l2+distance*distance)/(2*distance)
    height=math.sqrt(max(0,l1*l1-along*along))
    return a+direction*along+pole*height


def length(name):
    return (Vector(specs[name]["tail"])-Vector(specs[name]["head"])).length


def foot_target(clip,phase,label):
    """Use constant backward stance velocity and a smooth forward flight arc."""
    p=(phase-clip["offsets"][label])%1
    duty=clip["stance"]
    distance=clip["speed"]*clip["duration"]*duty
    half=distance/2
    lift,pitch=0,0
    if p<duty:
        offset=-half+distance*p/duty
        contact=True
    else:
        s=(p-duty)/(1-duty)
        h00=2*s**3-3*s*s+1
        h10=s**3-2*s*s+s
        h01=-2*s**3+3*s*s
        h11=s**3-s*s
        velocity=clip["speed"]*clip["duration"]*(1-duty)
        offset=h00*half+h10*velocity-h01*half+h11*velocity
        lift=clip["lift"]*math.sin(math.pi*s)**2
        pitch=.28*math.sin(math.pi*s)**2
        contact=False
    x=.29 if label[0]=="L" else -.29
    y=(-.54 if label[1]=="F" else .57)+offset
    return Vector((x,y,.17+lift)),pitch,contact,p


def pose_for(clip,phase):
    """Author world-space skeletal poses from torso motion and planted feet."""
    desired={}
    bob=clip["lowering"]+clip["bob"]*math.cos(2*TAU*phase)
    root_motion=Matrix.Translation((0,0,bob))
    body_pitch=.012*math.sin(TAU*phase)
    body_roll=.009*math.sin(TAU*phase)
    torso=root_motion @ around((0,.02,1.30),
        Matrix.Rotation(body_pitch,4,"X") @ Matrix.Rotation(body_roll,4,"Y"))
    desired["Root"]=root_motion @ rest["Root"]
    for name in ["Hips","Chest","RiderSocket"]:
        desired[name]=torso @ rest[name]
    neck_angle=.022*math.sin(TAU*phase+.5)
    neck=torso @ around(specs["Neck"]["head"],Matrix.Rotation(neck_angle,4,"X"))
    head=neck @ around(specs["Head"]["head"],Matrix.Rotation(-neck_angle*.6,4,"X"))
    desired["Neck"]=neck @ rest["Neck"]
    desired["Head"]=head @ rest["Head"]
    feet={}
    for label in ["LF","RF","LH","RH"]:
        side=label[0]
        target,pitch,contact,foot_phase=foot_target(clip,phase,label)
        prefix="Fore" if label[1]=="F" else "Hind"
        upper=prefix+"Upper."+side
        lower=prefix+"Lower."+side
        hoof=prefix+"Hoof."+side
        hip=torso @ Vector(specs[upper]["head"])
        if prefix=="Fore":
            knee=solve_two_bone(hip,target,length(upper),length(lower),-1)
            desired[upper]=frame(hip,knee)
            desired[lower]=frame(knee,target)
        else:
            cannon="HindCannon."+side
            cannon_delta=Vector(specs[cannon]["head"])-Vector(specs[cannon]["tail"])
            cannon_delta=Matrix.Rotation(pitch*.6,3,"X") @ cannon_delta
            hock=target+cannon_delta
            stifle=solve_two_bone(hip,hock,length(upper),length(lower),-1)
            desired[upper]=frame(hip,stifle)
            desired[lower]=frame(stifle,hock)
            desired[cannon]=frame(hock,target)
        hoof_rotation=Matrix.Rotation(pitch,4,"X") @ rest[hoof].to_3x3().to_4x4()
        hoof_rotation.translation=target
        desired[hoof]=hoof_rotation
        feet[label]={"phase":foot_phase,"contact":contact,
                     "ankle":list(target),"hoof_pitch":pitch}
    tail_transform=torso
    for index,name in enumerate(["TailBase","TailMid","TailTip"]):
        angle=.08*math.sin(TAU*phase-index*.45)
        tail_transform=tail_transform @ around(specs[name]["head"],
            Matrix.Rotation(angle,4,"Z") @ Matrix.Rotation(.025*math.sin(TAU*phase),4,"X"))
        desired[name]=tail_transform @ rest[name]
    return desired,feet


rig.animation_data_create()
clips_report=[]
for clip in CLIPS:
    action=bpy.data.actions.new(clip["name"])
    action.use_fake_user=True
    rig.animation_data.action=action
    previous={}
    contacts=[]
    for sample in range(clip["frames"]+1):
        phase=0 if sample==clip["frames"] else sample/clip["frames"]
        desired,feet=pose_for(clip,phase)
        contacts.append({"frame":sample,"time":sample/FPS,"feet":feet})
        for spec in BONES:
            name=spec["name"]
            pose=rig.pose.bones[name]
            if spec["parent"]:
                parent=spec["parent"]
                rest_local=rest[parent].inverted() @ rest[name]
                pose_local=desired[parent].inverted() @ desired[name]
            else:
                rest_local=rest[name]
                pose_local=desired[name]
            basis=rest_local.inverted() @ pose_local
            location,rotation,scale=basis.decompose()
            rotation.normalize()
            if name in previous and previous[name].dot(rotation)<0:
                rotation.negate()
            previous[name]=rotation.copy()
            pose.rotation_mode="QUATERNION"
            pose.location=location
            pose.rotation_quaternion=rotation
            pose.scale=(1,1,1)
            pose.keyframe_insert("location",frame=sample,group=name)
            pose.keyframe_insert("rotation_quaternion",frame=sample,group=name)
    # Sampled rotations and locations must interpolate linearly, never overshoot.
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation="LINEAR"
    action["loop"]=True
    action["root_motion"]=False
    action["forward_speed"]=clip["speed"]
    clips_report.append({**clip,"samples":clip["frames"]+1,"fps":FPS,
                         "root_motion":False,"stride_length":clip["speed"]*clip["duration"],
                         "contact_samples":contacts})

rig.animation_data.action=bpy.data.actions["Walk_Loop"]
rig.animation_data.action_slot=rig.animation_data.action.slots[0]
scene.frame_start,scene.frame_end=0,36
scene.frame_set(0)
scene["animation_status"]="Original skinned in-place walk and diagonal trot, baked at 30fps."
scene["rider_socket"]="HorseRig / RiderSocket"
scene["static_source_preserved"]=True
bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/"horse-animated.blend"))


def export(name,with_tack):
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for collection in [anatomy]+([tack] if with_tack else []):
        for obj in collection.objects:
            if obj.type=="MESH": obj.select_set(True)
    bpy.context.view_layer.objects.active=rig
    temporary=ROOT/(".building-"+name)
    bpy.ops.export_scene.gltf(filepath=str(temporary),export_format="GLB",use_selection=True,
                             export_apply=False,export_texcoords=True,export_normals=True,
                             export_materials="EXPORT",export_yup=True,export_extras=True,
                             export_animations=True,export_animation_mode="ACTIONS",
                             export_frame_range=False,export_force_sampling=True,
                             export_skins=True,export_all_influences=False,
                             export_rest_position_armature=True)
    temporary.replace(ROOT/name)


export("horse-animated.glb",True)
export("horse-bare-animated.glb",False)
report={"format":1,"source":"Original procedural quadruped animation",
        "static_inputs":INPUT_HASHES,"bones":BONES,"bone_count":len(BONES),
        "forward":{"blender":"-Y","gltf":"+Z"},"root_motion":False,
        "rider_socket":"RiderSocket","max_influences":max(item["max_influences"] for item in weight_report),
        "geometry":geometry_before,"weights":weight_report,"clips":clips_report}
(SOURCE/"animation-report.json").write_text(json.dumps(report,indent=2)+"\n")
for path in STATIC_PATHS:
    assert hashlib.sha256(path.read_bytes()).hexdigest()==INPUT_HASHES[str(path.relative_to(ART))]
print("HORSE ANIMATION",len(BONES),"bones;",[item["name"] for item in CLIPS])
