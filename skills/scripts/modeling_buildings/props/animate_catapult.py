"""Animate copies of the original LvD catapult with a mechanical skin rig.

Static sources remain unchanged. Move_Loop rolls forward in place. Fire is a
one-shot with tangential projectile release, ballistic flight and ground rest.
"""

import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


ART=Path(__file__).resolve().parents[4]
ROOT=ART/"vehicles"
SOURCE=ROOT/"source/catapult"
FPS=30
TAU=math.tau
WHEEL_RADIUS=.44
MOVE_DURATION=2.0
MOVE_SPEED=TAU*WHEEL_RADIUS/MOVE_DURATION
FIRE_DURATION=2.6
THROW_START=19/30
RELEASE=.8
STOP_TIME=1.6
COCK=math.radians(-20)
RELEASE_ANGLE=math.radians(8)
RELEASE_SPEED=2*(RELEASE_ANGLE-COCK)/(RELEASE-THROW_START)
BRAKE_END=.9
BRAKE_ACCELERATION=-45.0
BRAKE_DURATION=BRAKE_END-RELEASE
BRAKE_ANGLE=RELEASE_ANGLE+RELEASE_SPEED*BRAKE_DURATION+.5*BRAKE_ACCELERATION*BRAKE_DURATION**2
BRAKE_SPEED=RELEASE_SPEED+BRAKE_ACCELERATION*BRAKE_DURATION
STOP_ANGLE=math.radians(136)
GRAVITY=9.81
ARM_PIVOT=Vector((0,0,1.66))
WINCH_PIVOT=Vector((0,.85,1.04))
ROPE_POINTS=[Vector(p) for p in [(.365,.85,1.23),(.22,.73,1.42),
                                 (.10,.63,1.66),(0,.575,1.977)]]
INPUTS=[ROOT/"catapult.glb",SOURCE/"catapult.blend",
        ART/"skills/scripts/modeling_buildings/props/build_catapult.py",
        ART/"terrain/lvd_buildings/textures/buildings-atlas.png"]
INPUT_HASHES={str(path.relative_to(ART)):hashlib.sha256(path.read_bytes()).hexdigest()
              for path in INPUTS}
bpy.ops.wm.open_mainfile(filepath=str(SOURCE/"catapult.blend"))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.fps=FPS
collection=bpy.data.collections["Catapult editable components"]
meshes=[obj for obj in collection.objects if obj.type=="MESH"]
projectile=bpy.data.objects["Removable stone projectile"]
STONE_CENTER=projectile.matrix_world.translation.copy()


def around(point,rotation):
    point=Vector(point)
    return Matrix.Translation(point) @ rotation @ Matrix.Translation(-point)


def bone_frame(head,tail):
    head,tail=Vector(head),Vector(tail)
    y=(tail-head).normalized()
    guide=Vector((1,0,0))
    if abs(y.dot(guide))>.9:
        guide=Vector((0,0,1))
    x=(guide-y*guide.dot(y)).normalized()
    z=x.cross(y).normalized()
    result=Matrix((x,y,z)).transposed().to_4x4()
    result.translation=head
    return result


def arm_angle(time):
    """C1-continuous wind-up, acceleration, release deceleration and settle."""
    if time<.5:
        t=time/.5
        return COCK*(t*t*(3-2*t))
    if time<THROW_START:
        return COCK
    if time<=RELEASE:
        t=(time-THROW_START)/(RELEASE-THROW_START)
        return COCK+(RELEASE_ANGLE-COCK)*t*t
    if time<BRAKE_END:
        t=time-RELEASE
        return RELEASE_ANGLE+RELEASE_SPEED*t+.5*BRAKE_ACCELERATION*t*t
    if time<STOP_TIME:
        duration=STOP_TIME-BRAKE_END
        t=(time-BRAKE_END)/duration
        h00=2*t**3-3*t*t+1
        h10=t**3-2*t*t+t
        h01=-2*t**3+3*t*t
        return h00*BRAKE_ANGLE+h10*BRAKE_SPEED*duration+h01*STOP_ANGLE
    if time<STOP_TIME+.32:
        t=(time-STOP_TIME)/.32
        return STOP_ANGLE-math.radians(1.5)*math.sin(math.pi*t)**2
    return STOP_ANGLE


def arm_transform(angle):
    return around(ARM_PIVOT,Matrix.Rotation(angle,4,"X"))


# Convert evaluated source geometry to rig-space copies, retaining world shape,
# UVs, materials, normals and the exact triangle topology of each component.
depsgraph=bpy.context.evaluated_depsgraph_get()
groups={}
wheel_centers={}
geometry=[]
for obj in meshes:
    if obj.name=="Removable stone projectile":
        group="Projectile"
    elif obj.name=="Winch rope to throwing arm":
        group="Rope"
    elif obj.get("role")=="wheel":
        group="Wheel_"+obj.name.replace(" ","_")
        wheel_centers[group]=obj.parent.matrix_world.translation.copy()
    else:
        parents=[]
        parent=obj.parent
        while parent:
            parents.append(parent.name)
            parent=parent.parent
        group=("Arm" if "Throwing arm pivot" in parents else
               "Winch" if "Winch axle pivot" in parents else "Frame")
    groups[obj.name]=group
    world=obj.matrix_world.copy()
    data=bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph),
                                        preserve_all_data_layers=True,depsgraph=depsgraph)
    data.transform(world)
    data.update()
    data.calc_loop_triangles()
    geometry.append({"name":obj.name,"triangles":len(data.loop_triangles),
                     "vertices":len(data.vertices),"group":group})
    obj.modifiers.clear()
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    obj.data=data
    obj.data.name=obj.name+" - mechanical rig copy"
    obj.vertex_groups.clear()
for obj in list(collection.objects):
    if obj.type=="EMPTY":
        bpy.data.objects.remove(obj,do_unlink=True)

stone_vertices=[vertex.co-STONE_CENTER for vertex in projectile.data.vertices]
RELEASE_TRANSFORM=arm_transform(RELEASE_ANGLE)
RELEASE_POSITION=RELEASE_TRANSFORM @ STONE_CENTER
release_radius=RELEASE_POSITION-ARM_PIVOT
RELEASE_VELOCITY=Vector((0,-RELEASE_SPEED*release_radius.z,RELEASE_SPEED*release_radius.y))


def ballistic(time):
    dt=time-RELEASE
    position=RELEASE_POSITION+RELEASE_VELOCITY*dt+Vector((0,0,-.5*GRAVITY*dt*dt))
    rotation=Matrix.Rotation(RELEASE_ANGLE+RELEASE_SPEED*dt,4,"X")
    return position,rotation


def projectile_ground(time):
    position,rotation=ballistic(time)
    return position.z+min((rotation.to_3x3() @ vertex).z for vertex in stone_vertices)


lo,hi=RELEASE,RELEASE+3
for _ in range(70):
    mid=(lo+hi)/2
    if projectile_ground(mid)>0:
        lo=mid
    else:
        hi=mid
IMPACT=(lo+hi)/2
IMPACT_POSITION,IMPACT_ROTATION=ballistic(IMPACT)

BONES=[]
def add_bone(name,head,tail,parent=None):
    BONES.append({"name":name,"head":list(head),"tail":list(tail),"parent":parent})


add_bone("Root",(0,0,0),(0,0,.2))
add_bone("Frame",(0,0,.6),(0,0,.8),"Root")
add_bone("Arm",ARM_PIVOT,ARM_PIVOT+Vector((.25,0,0)),"Frame")
add_bone("Winch",WINCH_PIVOT,WINCH_PIVOT+Vector((.25,0,0)),"Frame")
for name,center in wheel_centers.items():
    add_bone(name,center,center+Vector((.25,0,0)),"Frame")
add_bone("Projectile",STONE_CENTER,STONE_CENTER+Vector((0,0,.25)),"Root")
for index in range(3):
    add_bone("Rope"+str(index),ROPE_POINTS[index],ROPE_POINTS[index+1],
             "Frame")
armature=bpy.data.armatures.new("Original catapult mechanical skeleton")
rig=bpy.data.objects.new("CatapultRig",armature)
scene.collection.objects.link(rig)
rig.show_in_front=True
rig["forward"]="Blender -Y; glTF +Z"
rig["move_speed"]=MOVE_SPEED
rig["fire_one_shot"]=True
rig["projectile_release_time"]=RELEASE
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for spec in BONES:
    bone=armature.edit_bones.new(spec["name"])
    bone.head=spec["head"]
    bone.tail=spec["tail"]
    bone.matrix=bone_frame(spec["head"],spec["tail"])
    bone.length=(Vector(spec["tail"])-Vector(spec["head"])).length
    if spec["parent"]:
        bone.parent=armature.edit_bones[spec["parent"]]
bpy.ops.object.mode_set(mode="OBJECT")
rest={bone.name:bone.matrix_local.copy() for bone in armature.bones}

for obj in meshes:
    assignment=groups[obj.name]
    if assignment=="Rope":
        vertex_groups=[obj.vertex_groups.new(name="Rope"+str(i)) for i in range(3)]
        for vertex in obj.data.vertices:
            ring=min(range(4),key=lambda i:(vertex.co-ROPE_POINTS[i]).length)
            if ring==0:
                weights=[(0,1)]
            elif ring==3:
                weights=[(2,1)]
            else:
                weights=[(ring-1,.5),(ring,.5)]
            for index,weight in weights:
                vertex_groups[index].add([vertex.index],weight,"REPLACE")
    else:
        group=obj.vertex_groups.new(name=assignment)
        group.add(list(range(len(obj.data.vertices))),1,"REPLACE")
    modifier=obj.modifiers.new("Mechanical skin","ARMATURE")
    modifier.object=rig
    obj.parent=rig
    obj.matrix_parent_inverse=rig.matrix_world.inverted()

rope_rest_length=sum((ROPE_POINTS[i+1]-ROPE_POINTS[i]).length for i in range(3))
rope_direct=ROPE_POINTS[-1]-ROPE_POINTS[0]
rope_parameters=[0]
for i in range(3):
    rope_parameters.append(rope_parameters[-1]+(ROPE_POINTS[i+1]-ROPE_POINTS[i]).length/rope_rest_length)
rope_offsets=[p-(ROPE_POINTS[0]+rope_direct*t) for p,t in zip(ROPE_POINTS,rope_parameters)]


def shaft_distance(points):
    """Measure free-rope centerline clearance from the transverse arm axle."""
    result=100.0
    for first,second in zip(points,points[1:]):
        a=Vector((first.y,first.z-ARM_PIVOT.z))
        b=Vector((second.y,second.z-ARM_PIVOT.z))
        delta=b-a
        t=max(0,min(1,-a.dot(delta)/max(delta.length_squared,1e-12)))
        result=min(result,(a+delta*t).length)
    return result


def upper_tangent(point,radius=.19):
    """Find the upper tangent on a clearance circle around the existing axle."""
    relative=Vector((point.y,point.z-ARM_PIVOT.z))
    distance=relative.length_squared
    base=relative*(radius*radius/distance)
    offset=Vector((-relative.y,relative.x))*radius*math.sqrt(distance-radius*radius)/distance
    options=[base+offset,base-offset]
    chosen=max(options,key=lambda p:p.y)
    return Vector((0,chosen.x,chosen.y+ARM_PIVOT.z))


def rope_pose(transform):
    """Feed a continuous rope off the rotating spool's fixed top departure."""
    start=ROPE_POINTS[0]
    end=transform @ ROPE_POINTS[-1]
    direct=end-start
    rotation=rope_direct.rotation_difference(direct)
    points=[start+direct*t+rotation@offset for t,offset in zip(rope_parameters,rope_offsets)]
    distance=shaft_distance(points)
    if distance<.30:
        rear=upper_tangent(start)
        front=upper_tangent(end)
        rear_distance=(Vector((start.y,start.z))-Vector((rear.y,rear.z))).length
        middle_distance=(front-rear).length
        front_distance=(Vector((end.y,end.z))-Vector((front.y,front.z))).length
        path_distance=rear_distance+middle_distance+front_distance
        rear.x=start.x+(end.x-start.x)*rear_distance/path_distance
        front.x=start.x+(end.x-start.x)*(rear_distance+middle_distance)/path_distance
        guided=[start,rear,front,end]
        factor=max(0,min(1,(.30-distance)/.135))
        factor=factor*factor*(3-2*factor)
        candidate=[p.lerp(q,factor) for p,q in zip(points,guided)]
        while shaft_distance(candidate)<.165 and factor<1:
            factor=min(1,factor+.025)
            candidate=[p.lerp(q,factor) for p,q in zip(points,guided)]
        assert shaft_distance(candidate)>.16
        points=candidate
    total=sum((points[i+1]-points[i]).length for i in range(3))
    return points,total


def pose_for(name,time):
    desired={key:value.copy() for key,value in rest.items()}
    scale={key:Vector((1,1,1)) for key in rest}
    angle=0 if name=="Move_Loop" else arm_angle(time)
    transform=arm_transform(angle)
    desired["Arm"]=transform @ rest["Arm"]
    if name=="Move_Loop":
        wheel_angle=TAU*time/MOVE_DURATION
        for key,center in wheel_centers.items():
            desired[key]=around(center,Matrix.Rotation(wheel_angle,4,"X")) @ rest[key]
    points,rope_length=rope_pose(transform)
    winch_angle=(rope_length-rope_rest_length)/.19
    desired["Winch"]=around(WINCH_PIVOT,Matrix.Rotation(winch_angle,4,"X")) @ rest["Winch"]
    for index in range(3):
        key="Rope"+str(index)
        matrix=bone_frame(points[index],points[index+1])
        factor=(points[index+1]-points[index]).length/(ROPE_POINTS[index+1]-ROPE_POINTS[index]).length
        matrix=matrix @ Matrix.Diagonal((1,factor,1,1))
        desired[key]=matrix
    if name=="Move_Loop" or time<=RELEASE:
        desired["Projectile"]=transform @ rest["Projectile"]
        position=desired["Projectile"].translation.copy()
    else:
        position,rotation=ballistic(min(time,IMPACT))
        matrix=rotation @ rest["Projectile"].to_3x3().to_4x4()
        matrix.translation=position
        desired["Projectile"]=matrix
    return desired,{"arm_angle":angle,"winch_angle":winch_angle,
                    "rope_points":[list(p) for p in points],"rope_length":rope_length,
                    "projectile_center":list(position),
                    "projectile_released":name=="Fire" and time>=RELEASE,
                    "projectile_landed":name=="Fire" and time>=IMPACT}


rig.animation_data_create()
clip_reports=[]
for name,duration,frames,loop in [("Move_Loop",MOVE_DURATION,60,True),("Fire",FIRE_DURATION,78,False)]:
    action=bpy.data.actions.new(name)
    action.use_fake_user=True
    rig.animation_data.action=action
    previous={}
    samples=[]
    for sample in range(frames+1):
        time=sample/FPS
        desired,details=pose_for(name,time)
        samples.append({"frame":sample,"time":time,**details})
        for spec in BONES:
            key=spec["name"]
            parent=spec["parent"]
            if parent:
                rest_local=rest[parent].inverted() @ rest[key]
                pose_local=desired[parent].inverted() @ desired[key]
            else:
                rest_local=rest[key]
                pose_local=desired[key]
            basis=rest_local.inverted() @ pose_local
            location,rotation,scale=basis.decompose()
            rotation.normalize()
            if key in previous and previous[key].dot(rotation)<0:
                rotation.negate()
            previous[key]=rotation.copy()
            pose=rig.pose.bones[key]
            pose.rotation_mode="QUATERNION"
            pose.location=location
            pose.rotation_quaternion=rotation
            pose.scale=scale
            for channel in ["location","rotation_quaternion","scale"]:
                pose.keyframe_insert(channel,frame=sample,group=key)
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation="LINEAR"
    action["loop"]=loop
    action["root_motion"]=False
    action["hold_last_frame"]=not loop
    if loop: action["forward_speed"]=MOVE_SPEED
    clip_reports.append({"name":name,"duration":duration,"fps":FPS,"samples":frames+1,
                         "loop":loop,"hold_last_frame":not loop,"root_motion":False,
                         "frame_samples":samples})

rig.animation_data.action=bpy.data.actions["Move_Loop"]
rig.animation_data.action_slot=rig.animation_data.action.slots[0]
scene.frame_start,scene.frame_end=0,60
scene.frame_set(0)
scene["animation_status"]="Original Move_Loop and one-shot Fire with independent projectile after release."
scene["fire_release_time"]=RELEASE
scene["fire_impact_time"]=IMPACT
bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/"catapult-animated.blend"))
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
for obj in meshes: obj.select_set(True)
temporary=ROOT/".building-catapult-animated.glb"
bpy.ops.export_scene.gltf(filepath=str(temporary),export_format="GLB",use_selection=True,
                         export_apply=False,export_texcoords=True,export_normals=True,
                         export_materials="EXPORT",export_yup=True,export_extras=True,
                         export_animations=True,export_animation_mode="ACTIONS",
                         export_frame_range=False,export_force_sampling=True,
                         export_skins=True,export_all_influences=False,
                         export_rest_position_armature=True)
temporary.replace(ROOT/"catapult-animated.glb")
report={"format":1,"source":"Original mechanical rig and procedural animation",
        "static_inputs":INPUT_HASHES,"bones":BONES,"bone_count":len(BONES),
        "forward":{"blender":"-Y","gltf":"+Z"},"geometry":geometry,"clips":clip_reports,
        "move":{"speed":MOVE_SPEED,"wheel_radius":WHEEL_RADIUS,"duration":MOVE_DURATION,
                "world_rotation_axis":"+X","wheel_angle_per_cycle":TAU,
                "wheel_bones":list(wheel_centers)},
        "fire":{"one_shot":True,"release_time":RELEASE,"release_angle":RELEASE_ANGLE,
                "release_angular_speed":RELEASE_SPEED,"release_position_blender":list(RELEASE_POSITION),
                "release_velocity_blender":list(RELEASE_VELOCITY),"gravity":GRAVITY,
                "impact_time":IMPACT,"impact_position_blender":list(IMPACT_POSITION),
                "arm_stop_time":STOP_TIME,"arm_stop_angle":STOP_ANGLE,
                "release_brake_end":BRAKE_END,"release_brake_acceleration":BRAKE_ACCELERATION,
                "arm_pivot_blender":list(ARM_PIVOT),"projectile_bone":"Projectile",
                "projectile_mesh":"Removable stone projectile","end_state":"Unloaded; projectile resting at impact."},
        "rope":{"bone_names":["Rope0","Rope1","Rope2"],"bind_centers":[list(p) for p in ROPE_POINTS],
                "arm_socket_bind":list(ROPE_POINTS[-1]),"spool_exit_bind":list(ROPE_POINTS[0]),
                "spool_exit_mode":"Fixed tangent departure from rotating wound rope surface",
                "rest_length":rope_rest_length,"payout_radius":.19,
                "shaft_clearance_radius":.19,"shaft_minimum_centerline_clearance":.165,
                "description":"Visible rope pays out as winch turns and passes over the axle via tangent routing; longitudinal bone scale preserves radial gauge."}}
(SOURCE/"animation-report.json").write_text(json.dumps(report,indent=2)+"\n")
for path in INPUTS:
    assert hashlib.sha256(path.read_bytes()).hexdigest()==INPUT_HASHES[str(path.relative_to(ART))]
print("CATAPULT ANIMATION",len(BONES),"bones; impact",IMPACT,"at",list(IMPACT_POSITION))
