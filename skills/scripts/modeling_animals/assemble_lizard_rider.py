"""Assemble an existing modular Polyworld rider on the independent lizard.

Canonical body/equipment are posed, frozen once, and rebound to seated bones.
The original long spear retains its mesh and hand socket. Inputs stay unchanged.
"""
import bpy, json, math, hashlib
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion

ART = Path(__file__).resolve().parents[3]
ROOT = ART / 'characters/mounts'
SOURCE = ROOT / 'source/lizard-rider'
SOURCE.mkdir(parents=True, exist_ok=True)
MOUNT = ROOT / 'source/lizard/lizard-animated.blend'
PARTS = SOURCE / 'rider-parts.glb'
SPEAR_SOURCE = ROOT / 'source/horseman-lancer/horseman-lancer.blend'
SCALE = .62
HIP = Vector((0, .10, 1.60))
FPS = 30
WRIST_GAIT_FOLLOW = .05
SPEAR_GAIT_FOLLOW = .03
INPUTS = [MOUNT, PARTS, SPEAR_SOURCE]
HASHES = {str(p.relative_to(ART)): hashlib.sha256(p.read_bytes()).hexdigest() for p in INPUTS}
metadata = json.loads((SOURCE / 'rider-parts.json').read_text())

bpy.ops.wm.open_mainfile(filepath=str(MOUNT))
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.render.fps = FPS
rig = bpy.data.objects['LizardRig']
rig.data.pose_position = 'REST'
mount_meshes = [o for o in scene.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == rig for m in o.modifiers)]
mount_actions = set(bpy.data.actions)
mount_bones = set(rig.data.bones.keys())
old_objects = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(PARTS))
new_objects = [o for o in bpy.data.objects if o not in old_objects]
rider = next(o for o in new_objects if o.type == 'ARMATURE')
rider_meshes = [o for o in new_objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == rider for m in o.modifiers)]
rest = {b.name: rider.matrix_world @ b.matrix_local for b in rider.data.bones}
lengths = {b.name: b.length for b in rider.data.bones}
parents = {b.name: b.parent.name if b.parent else None for b in rider.data.bones}


def rot_map(a, b):
    return Vector(a).normalized().rotation_difference(Vector(b).normalized()).to_matrix().to_4x4()


def transform_at(head, rotation, old):
    matrix = rotation @ old
    matrix.translation = Vector(head)
    return matrix


base = Matrix.Translation(HIP) @ Matrix.Diagonal((SCALE, SCALE, SCALE, 1)) @ Matrix.Translation(-rest['Hips'].translation)
posed = {name: base @ matrix for name, matrix in rest.items()}
for side, sign in [('Left', 1), ('Right', -1)]:
    hip = posed[side + 'UpLeg'].translation
    direction = Vector((sign * .91, -.15, -.38)).normalized()
    knee = hip + direction * lengths[side + 'UpLeg'] * SCALE
    ankle = knee + Vector((sign * .37, .22, -.90)).normalized() * lengths[side + 'Leg'] * SCALE
    for name, head, tail in [(side + 'UpLeg', hip, knee), (side + 'Leg', knee, ankle)]:
        rotation = rot_map(rest[name].to_3x3().col[1], tail - head)
        posed[name] = transform_at(head, rotation, rest[name]) @ Matrix.Diagonal((SCALE, SCALE, SCALE, 1))
    foot = side + 'Foot'
    posed[foot] = rest[foot].copy()
    posed[foot].translation = ankle
    posed[foot] = posed[foot] @ Matrix.Diagonal((SCALE, SCALE, SCALE, 1))
    toe = side + 'ToeBase'
    offset = (rest[toe].translation - rest[foot].translation) * SCALE
    posed[toe] = rest[toe].copy()
    posed[toe].translation = ankle + offset
    posed[toe] = posed[toe] @ Matrix.Diagonal((SCALE, SCALE, SCALE, 1))
    shoulder = posed[side + 'Arm'].translation
    upper = Vector((sign * .50, -.22, -.84)).normalized() if side == 'Left' else Vector((sign * .75, .02, -.66)).normalized()
    elbow = shoulder + upper * lengths[side + 'Arm'] * SCALE
    lower = Vector((-.38, -.87, -.30)).normalized() if side == 'Left' else Vector((-.58, -.70, .41)).normalized()
    wrist = elbow + lower * lengths[side + 'ForeArm'] * SCALE
    for name, head, tail in [(side + 'Arm', shoulder, elbow), (side + 'ForeArm', elbow, wrist)]:
        rotation = rot_map(rest[name].to_3x3().col[1], tail - head)
        posed[name] = transform_at(head, rotation, rest[name]) @ Matrix.Diagonal((SCALE, SCALE, SCALE, 1))
    hand = side + 'Hand'
    if side == 'Right':
        rotation = Matrix.Rotation(math.radians(-90), 4, 'X')
        posed[hand] = transform_at(wrist, rotation, rest[hand]) @ Matrix.Diagonal((SCALE, SCALE, SCALE, 1))
    else:
        posed[hand] = posed[side + 'ForeArm'] @ rest[side + 'ForeArm'].inverted() @ rest[hand]

for bone in rider.pose.bones:
    name = bone.name
    parent = parents[name]
    local_rest = rest[parent].inverted() @ rest[name] if parent else rest[name]
    local_pose = posed[parent].inverted() @ posed[name] if parent else posed[name]
    bone.matrix_basis = local_rest.inverted() @ local_pose
bpy.context.view_layer.update()
for name, target in posed.items():
    actual = rider.matrix_world @ rider.pose.bones[name].matrix
    assert max(abs(actual[r][c] - target[r][c]) for r in range(4) for c in range(4)) < 2e-5, name

skin_sources = set(metadata['skinNodes'])
unlit_sources = set(metadata['unlitParts'])
# Every material-only change is local to the assembled derivative.
def recolor(obj, color, title):
    for index, mat in enumerate(obj.data.materials):
        if mat is None:
            continue
        copy = mat.copy()
        copy.name = title + ' ' + str(index)
        copy.diffuse_color = (*color, 1)
        if copy.use_nodes:
            shader = next((n for n in copy.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if shader:
                shader.inputs['Base Color'].default_value = (*color, 1)
                shader.inputs['Roughness'].default_value = .84
                shader.inputs['Metallic'].default_value = 0
        obj.data.materials[index] = copy


deps = bpy.context.evaluated_depsgraph_get()
mesh_report = []
skin_nodes = []
unlit_nodes = []
faction_nodes = []
for obj in rider_meshes:
    original = obj.name
    weights = [{obj.vertex_groups[g.group].name: g.weight for g in vertex.groups if g.weight > 1e-8} for vertex in obj.data.vertices]
    data = bpy.data.meshes.new_from_object(obj.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    data.transform(obj.matrix_world)
    obj.modifiers.clear()
    obj.parent = None
    obj.matrix_world = Matrix.Identity(4)
    obj.data = data
    if original in skin_sources:
        obj.name = 'Rider Skin ' + original
        skin_nodes.append(obj.name)
    elif original.endswith('RedTabard'):
        obj.name = 'Rider Faction ' + original
        recolor(obj, (.20, .49, .78), 'Rider faction waistcloth')
        faction_nodes.append(obj.name)
    else:
        obj.name = 'Rider ' + original
    if original in unlit_sources:
        unlit_nodes.append(obj.name)
    if 'druid_warden_mantle' in original:
        # Keep the existing modeled plate silhouette, with an asymmetric finish.
        recolor(obj, (.25, .22, .20) if '_1_' in original else (.31, .27, .21), 'Rider weathered overlapping plates')
    elif 'bark_center' in original:
        recolor(obj, (.24, .13, .075), 'Rider fitted leather cuirass')
    elif 'bark_cross' in original:
        recolor(obj, (.42, .24, .12), 'Rider crossed leather strap')
    elif original == 'Gota_arcanist_circlet':
        recolor(obj, (.39, .29, .14), 'Rider old bronze brow band')
    elif 'demon_hunter' in original and not original.endswith('RedTabard'):
        if 'Hip' in original:
            recolor(obj, (.29, .23, .18), 'Rider layered leather thigh plates')
        elif 'Boot' in original:
            recolor(obj, (.25, .13, .075), 'Rider riding boots')
    obj.vertex_groups.clear()
    for name in rest:
        obj.vertex_groups.new(name='Rider_' + name)
    for index, influences in enumerate(weights):
        total = sum(influences.values())
        assert total > 0, (original, index)
        for name, weight in influences.items():
            obj.vertex_groups['Rider_' + name].add([index], weight / total, 'REPLACE')
    mesh_report.append({'name': obj.name, 'source_node': original, 'vertices': len(data.vertices), 'triangles': sum(len(p.vertices) - 2 for p in data.polygons)})

bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for name, matrix in posed.items():
    bone = rig.data.edit_bones.new('Rider_' + name)
    loc, rot, _ = matrix.decompose()
    bone.matrix = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    bone.length = lengths[name] * SCALE
for name, parent in parents.items():
    rig.data.edit_bones['Rider_' + name].parent = rig.data.edit_bones['Rider_' + parent] if parent else rig.data.edit_bones['RiderSocket']
bpy.ops.object.mode_set(mode='OBJECT')
for obj in rider_meshes:
    modifier = obj.modifiers.new('Canonical rider seated skin', 'ARMATURE')
    modifier.object = rig
    obj.parent = rig
    obj.matrix_parent_inverse = rig.matrix_world.inverted()
for obj in new_objects:
    if obj not in rider_meshes and obj.name in bpy.data.objects:
        bpy.data.objects.remove(obj, do_unlink=True)

# Reuse the already approved spear, transformed through its actual hand socket.
with bpy.data.libraries.load(str(SPEAR_SOURCE), link=False) as (source, target):
    target.objects = ['HorsemanRig', 'Lancer Spear']
loaded = [obj for obj in target.objects if obj is not None]
old_rig = next(obj for obj in loaded if obj.type == 'ARMATURE')
spear = next(obj for obj in loaded if obj.type == 'MESH')
old_hand = old_rig.data.bones['Rider_RightHand'].matrix_local.copy()
new_hand = rig.data.bones['Rider_RightHand'].matrix_local.copy()
change = new_hand @ old_hand.inverted()
spear.data = spear.data.copy()
spear.data.transform(change)
spear.modifiers.clear()
spear.parent = None
spear.matrix_world = Matrix.Identity(4)
scene.collection.objects.link(spear)
spear.name = 'Lancer Spear'
spear.vertex_groups.clear()
spear.vertex_groups.new(name='Rider_RightHand').add(list(range(len(spear.data.vertices))), 1, 'REPLACE')
spear.modifiers.new('Reused rigid spear hand socket', 'ARMATURE').object = rig
spear.parent = rig
old_tip = old_rig.data.bones['SpearTip'].head_local
spear_tip = change @ old_tip
old_axis = Vector((.16, -.84, .52)).normalized()
spear_axis = (change.to_3x3() @ old_axis).normalized()
bpy.data.objects.remove(old_rig, do_unlink=True)
for action in list(bpy.data.actions):
    if action not in mount_actions:
        bpy.data.actions.remove(action)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
bone = rig.data.edit_bones.new('SpearTip')
bone.head = spear_tip
bone.tail = spear_tip + spear_axis * .1
bone.parent = rig.data.edit_bones['Rider_RightHand']
bpy.ops.object.mode_set(mode='OBJECT')
rig.name = 'LizardRiderRig'

# Hand-fitted reins use ring weights from Head to the rider's left hand.
rest_all = {b.name: b.matrix_local.copy() for b in rig.data.bones}
parents_all = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
left_grip = posed['LeftHand'] @ Vector((0, .065, 0))
leather = bpy.data.materials.new('Lizard rider gathered reins leather')
leather.diffuse_color = (.20, .10, .045, 1)
leather.use_nodes = True
leather.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = leather.diffuse_color
leather.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = 1


def ribbon(name, points, width, material, bindings):
    vertices, faces, weights = [], [], []
    for index, point in enumerate(points):
        point = Vector(point)
        tangent = Vector(points[min(index + 1, len(points)-1)]) - Vector(points[max(0, index-1)])
        tangent.normalize()
        across = tangent.cross(Vector((1, 0, 0))).normalized()
        deep = tangent.cross(across).normalized()
        for a, b in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            vertices.append(point + across * width * a / 2 + deep * .009 * b / 2)
            weights.append(bindings[index])
    for index in range(len(points)-1):
        for corner in range(4):
            a=index*4+corner; b=index*4+(corner+1)%4
            faces.append((a,b,b+4,a+4))
    faces += [(3,2,1,0), tuple(range(len(vertices)-4,len(vertices)))]
    data=bpy.data.meshes.new(name);data.from_pydata(vertices,[],faces);data.materials.append(material)
    obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj)
    uv=data.uv_layers.new(name='UVMap')
    for loop in uv.data:loop.uv=(.5,.5)
    for index,influences in enumerate(weights):
        for bone,weight in influences.items():
            if weight>0:
                group=obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
                group.add([index],weight,'REPLACE')
    obj.modifiers.new('Gathered reins skin','ARMATURE').object=rig
    obj.parent=rig
    return obj


reins=[]
for sign in [-1,1]:
    points=[(sign*.5369,-1.623,1.371),(sign*.60,-1.42,1.20),(sign*.56,-1.10,1.23),(sign*.40,-.70,1.40),tuple(left_grip+Vector((sign*.009,0,0)))]
    weights=[{'Head':1},{'Head':.85,'Rider_LeftHand':.15},{'Head':.65,'Rider_LeftHand':.35},{'Head':.25,'Rider_LeftHand':.75},{'Rider_LeftHand':1}]
    reins.append(ribbon('Rider gathered rein '+str(sign),points,.035,leather,weights))

# Fit the stirrup treads to the unchanged seated boots, preserving strap tops.
stirrup_adjustments=[]
for obj in mount_meshes:
    if 'stirrup' not in obj.name.lower():
        continue
    side='Left' if sum(v.co.x for v in obj.data.vertices)>0 else 'Right'
    target=posed[side+'Foot'].translation
    low=min(v.co.z for v in obj.data.vertices)
    high=max(v.co.z for v in obj.data.vertices)
    center_x=sum(v.co.x for v in obj.data.vertices)/len(obj.data.vertices)
    # The old mount's tread is moved beneath the canonical boot sole.
    goal_z=target.z-.08
    for vertex in obj.data.vertices:
        t=(0 if high-low<1e-6 else (high-vertex.co.z)/(high-low)) if 'leather' in obj.name.lower() else 1
        vertex.co.z += (goal_z-low)*t
        vertex.co.x += (target.x-center_x)*t
    stirrup_adjustments.append({'node':obj.name,'ankle':list(target),'tread_z':goal_z})

rig.data.pose_position='POSE'
all_meshes=mount_meshes+rider_meshes+[spear]+reins
rider_bones=['Rider_'+name for name in rest]
# Existing mount gait channels remain unchanged; rider compensation is added.
for name,frames in [('Idle_Loop',60),('Walk_Loop',36),('Trot_Loop',24)]:
    action=bpy.data.actions[name]
    rig.animation_data.action=action
    if action.slots:rig.animation_data.action_slot=action.slots[0]
    for frame in range(frames+1):
        scene.frame_set(frame)
        phase=0 if frame==frames else frame/frames
        for n in rider_bones+['SpearTip']:
            pb=rig.pose.bones[n];pb.rotation_mode='QUATERNION';pb.location=(0,0,0);pb.rotation_quaternion=(1,0,0,0);pb.scale=(1,1,1)
            if n in ['Rider_Spine','Rider_Spine1','Rider_Spine2']:
                amp=.005 if name=='Idle_Loop' else .010 if name=='Walk_Loop' else .018
                pb.rotation_quaternion=Quaternion((1,0,0),amp*math.sin(math.tau*2*phase))
            if n=='Rider_Head':pb.rotation_quaternion=Quaternion((1,0,0),-.009*math.sin(math.tau*2*phase))
            pb.keyframe_insert('location',frame=frame,group=n)
            pb.keyframe_insert('rotation_quaternion',frame=frame,group=n)
            pb.keyframe_insert('scale',frame=frame,group=n)
    action['loop']=True

rest_all={b.name:b.matrix_local.copy() for b in rig.data.bones}
parents_all={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
bones=list(rest_all)


def around(p,rotation):
    return Matrix.Translation(p) @ rotation @ Matrix.Translation(-p)


def descendant(name,ancestor):
    while name:
        if name==ancestor:return True
        name=parents_all[name]
    return False


def key_pose(frame,desired):
    for name in bones:
        parent=parents_all[name]
        local_rest=rest_all[parent].inverted() @ rest_all[name] if parent else rest_all[name]
        local_pose=desired[parent].inverted() @ desired[name] if parent else desired[name]
        pb=rig.pose.bones[name]
        loc,rot,scale=(local_rest.inverted() @ local_pose).decompose()
        pb.rotation_mode='QUATERNION';pb.location=loc;pb.rotation_quaternion=rot;pb.scale=scale
        pb.keyframe_insert('location',frame=frame,group=name)
        pb.keyframe_insert('rotation_quaternion',frame=frame,group=name)
        pb.keyframe_insert('scale',frame=frame,group=name)
    bpy.context.view_layer.update()


def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)


def motion(t):
    if t<.10:return -.12*smooth(t/.10)
    if t<8/30:return -.12+1.12*smooth((t-.10)/(8/30-.10))
    if t<.34:return 1
    return 1-smooth((t-.34)/(22/30-.34))


def two_bone(a,c,l1,l2,pole):
    delta=c-a;distance=delta.length
    assert distance<l1+l2-.00001,(distance,l1+l2)
    direction=delta/distance;side=pole-direction*pole.dot(direction);side.normalize()
    length=(l1*l1-l2*l2+distance*distance)/(2*distance)
    return a+direction*length+side*math.sqrt(max(0,l1*l1-length*length))


def aim_bone(name,head,old_vector,new_vector):
    matrix=rot_map(old_vector,new_vector) @ rest_all[name]
    matrix.translation=head
    return matrix


def brace_riding_spear():
    # Let the elbow absorb the gait. Keep a little natural carry in the wrist
    # and aim the shaft in mount space so turning still turns the whole lance.
    upper, forearm, hand = [rig.pose.bones['Rider_Right' + part]
                            for part in ('Arm', 'ForeArm', 'Hand')]
    rest_hand = rest_all[hand.name]
    rest_wrist = rest_hand.translation
    upper_length = (rest_all[forearm.name].translation - rest_all[upper.name].translation).length
    forearm_length = (rest_wrist - rest_all[forearm.name].translation).length
    for clip in ('Idle_Loop', 'Walk_Loop', 'Trot_Loop'):
        action = bpy.data.actions[clip]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        for frame in range(int(action.frame_range.y) + 1):
            scene.frame_set(frame)
            shoulder, elbow, wrist = (bone.matrix.translation for bone in (upper, forearm, hand))
            target = rest_wrist.lerp(wrist, WRIST_GAIT_FOLLOW)
            joint = two_bone(shoulder, target, upper_length, forearm_length, elbow - shoulder)
            upper_pose = rot_map(elbow - shoulder, joint - shoulder) @ upper.matrix
            upper_pose.translation = shoulder
            fore_pose = rot_map(wrist - elbow, target - joint) @ forearm.matrix
            fore_pose.translation = joint
            grip = rest_hand.to_quaternion().slerp(hand.matrix.to_quaternion(), SPEAR_GAIT_FOLLOW)
            hand_pose = grip.to_matrix().to_4x4()
            hand_pose.translation = target
            parent_pose = upper.parent.matrix.copy()
            for bone, pose in ((upper, upper_pose), (forearm, fore_pose), (hand, hand_pose)):
                local_rest = rest_all[bone.parent.name].inverted() @ rest_all[bone.name]
                local_pose = parent_pose.inverted() @ pose
                bone.rotation_quaternion = (local_rest.inverted() @ local_pose).to_quaternion()
                bone.keyframe_insert('rotation_quaternion', frame=frame, group=bone.name)
                parent_pose = pose


brace_riding_spear()
action=bpy.data.actions.new('Thrust')
rig.animation_data.action=action
hand='Rider_RightHand'
shoulder=rest_all['Rider_RightArm'].translation;elbow=rest_all['Rider_RightForeArm'].translation;wrist=rest_all[hand].translation
l1=(elbow-shoulder).length;l2=(wrist-elbow).length
tip_samples=[]
for frame in range(23):
    t=frame/FPS;q=motion(t);desired={n:m.copy() for n,m in rest_all.items()}
    lean=around(rest_all['Rider_Hips'].translation,Matrix.Rotation(.10*q,4,'X'))
    for n in bones:
        if descendant(n,'Rider_Spine'):desired[n]=lean @ desired[n]
    start=desired['Rider_RightArm'].translation
    target=lean @ (wrist+Vector((.11*q,-.205*q,-.015*q)))
    joint=two_bone(start,target,l1,l2,Vector((-1,.4,-.2)))
    desired['Rider_RightArm']=aim_bone('Rider_RightArm',start,elbow-shoulder,joint-start)
    desired['Rider_RightForeArm']=aim_bone('Rider_RightForeArm',joint,wrist-elbow,target-joint)
    aiming=smooth(t/.10) if t<.10 else 1 if t<.34 else 1-smooth((t-.34)/(22/30-.34))
    rotation=Quaternion().slerp(spear_axis.rotation_difference(Vector((-.12,-1,-.03)).normalized()),aiming).to_matrix().to_4x4()
    desired[hand]=rotation @ rest_all[hand];desired[hand].translation=target
    desired['SpearTip']=desired[hand] @ rest_all[hand].inverted() @ rest_all['SpearTip']
    key_pose(frame,desired)
    point=desired[hand] @ rest_all[hand].inverted() @ spear_tip
    tip_samples.append({'frame':frame,'time':t,'tip_blender':list(point),'tip_gltf':[point.x,point.z,-point.y]})
action['loop']=False;action['strike_time']=8/30

# The forelegs give first. The rider slips off the spear side as the belly
# meets the ground, with the tail and weapon settling after the initial impact.
old = bpy.data.actions.get('Death')
if old:
    bpy.data.actions.remove(old)
action = bpy.data.actions.new('Death')
rig.animation_data.action = action


def fold_mount_leg(pose, prefix, side, sign, amount):
    upper, lower, foot = [prefix + joint + '.' + side for joint in ('Upper', 'Lower', 'Foot')]
    a, b, c = [rest_all[n].translation for n in (upper, lower, foot)]
    hip = pose[upper].translation
    front = prefix == 'Fore'
    ankle = c + Vector((sign * (.22 if front else .15), -.13 if front else .22, -.017)) * amount
    pole = (b - a).lerp(Vector((sign * .68, .8, -.26)), amount)
    knee = two_bone(hip, ankle, (b - a).length, (c - b).length, pole)
    pose[upper] = aim_bone(upper, hip, b - a, knee - hip)
    pose[lower] = aim_bone(lower, knee, c - b, ankle - knee)
    pose[foot] = Matrix.Rotation(sign * .18 * amount, 4, 'Z') @ rest_all[foot]
    pose[foot].translation = ankle


def reach_low(start, old_direction, heading, height, amount):
    # Set the endpoint near the floor without stretching or shortening a limb.
    length = old_direction.length
    drop = max(-.85 * length, min(.5 * length, height - start.z))
    forward = Vector((*heading, 0)).normalized() * math.sqrt(length * length - drop * drop)
    forward.z = drop
    turn = old_direction.rotation_difference(forward)
    return start + Quaternion().slerp(turn, amount) @ old_direction


def settle_rider_limb(pose, side, names, headings, heights, amount):
    upper, lower, end = ['Rider_' + side + name for name in names]
    start, joint, tip = [pose[n].translation for n in (upper, lower, end)]
    first = reach_low(start, joint - start, headings[0], heights[0], amount)
    last = reach_low(first, tip - joint, headings[1], heights[1], amount)
    first_turn = rot_map(joint - start, first - start)
    last_turn = rot_map(tip - joint, last - first)
    pose[upper] = transform_at(start, first_turn, pose[upper])
    pose[lower] = transform_at(first, last_turn, pose[lower])
    follow = Matrix.Translation(last) @ last_turn @ Matrix.Translation(-tip)
    for n in bones:
        if descendant(n, end):
            pose[n] = follow @ pose[n]


# Keep the blade in one plane as it falls, independent of the elbow bend.
carried_grip = rest_all[hand].to_quaternion()
ground_grip = spear_axis.rotation_difference(Vector((-.12, -1, -.012)).normalized()) @ carried_grip
for frame in range(49):
    knees = smooth(frame / 17)
    hips = smooth((frame - 5) / 20)
    slip = smooth((frame - 6) / 24)
    settle = smooth((frame - 16) / 24)
    chest_drop = .17 * knees
    pelvis = Matrix.Translation((-.10 * hips, -.07 * hips, -.31 * hips)) @ around(
        rest_all['Hips'].translation, Matrix.Rotation(-.20 * hips, 4, 'Y'))
    chest = pelvis @ around(rest_all['Hips'].translation, Matrix.Rotation(chest_drop, 4, 'X'))
    pose = {n: (chest if descendant(n, 'Chest') else pelvis) @ m for n, m in rest_all.items()}
    neck = chest @ around(rest_all['Neck'].translation, Matrix.Rotation(.32 * knees + .064 * settle, 4, 'X'))
    pose['Neck'] = neck @ rest_all['Neck']
    pose['Head'] = neck @ around(rest_all['Head'].translation,
        Matrix.Rotation(-.16 * knees - .045 * settle, 4, 'X') @ Matrix.Rotation(-.16 * settle, 4, 'Z')) @ rest_all['Head']
    for side, sign in [('L', 1), ('R', -1)]:
        fold_mount_leg(pose, 'Fore', side, sign, knees)
        fold_mount_leg(pose, 'Hind', side, sign, hips)

    # Curl the tail to the far side, letting each segment land in sequence.
    tail = pelvis
    for i, n in enumerate(('TailBase', 'TailMid', 'TailTip', 'TailEnd')):
        curl = smooth((frame - 9 - i * 3) / 18)
        pitch = (.02, .14, .10, .06)[i]
        tail = tail @ around(rest_all[n].translation,
            Matrix.Rotation(-.17 * curl, 4, 'Z') @ Matrix.Rotation(pitch * curl, 4, 'X'))
        pose[n] = tail @ rest_all[n]

    seat = rest_all['Rider_Hips'].translation
    seat_position = (chest @ seat).lerp(Vector((-1.40, .22, .518)), slip)
    tumble = Matrix.Rotation(-1.28 * slip, 4, 'Y') @ Matrix.Rotation(.42 * slip, 4, 'X')
    rider = Matrix.Translation(seat_position) @ tumble @ chest.to_quaternion().to_matrix().to_4x4() @ Matrix.Translation(-seat)
    for n in bones:
        if descendant(n, 'Rider_Hips'):
            pose[n] = rider @ rest_all[n]
    for side, sign in [('Left', 1), ('Right', -1)]:
        elbow_wrist_height = (.16, .08) if side == 'Right' else (.23, .21)
        settle_rider_limb(pose, side, ('Arm', 'ForeArm', 'Hand'),
            ((sign * .60, .65), (-.28, -.90)), elbow_wrist_height, slip)
        settle_rider_limb(pose, side, ('UpLeg', 'Leg', 'Foot'),
            ((sign * .55, .80), (.30, .95)), (.22, .15), slip)
    # As the reins slide out, turn the rein hand back toward the bridle.
    # This also keeps the slack leather draped above the ground.
    rein_hand = 'Rider_LeftHand'
    open_palm = Matrix.Rotation(-.60, 4, 'X') @ rest_all[rein_hand]
    palm = pose[rein_hand].to_quaternion().slerp(open_palm.to_quaternion(), slip)
    pose[rein_hand] = Matrix.Translation(pose[rein_hand].translation) @ palm.to_matrix().to_4x4()
    grip = carried_grip.slerp(ground_grip, slip).to_matrix().to_4x4()
    grip.translation = pose[hand].translation
    pose[hand] = grip
    pose['SpearTip'] = grip @ rest_all[hand].inverted() @ rest_all['SpearTip']
    key_pose(frame, pose)

action['loop'] = False
action['hold_last_frame'] = True

for action in bpy.data.actions:
    action.use_fake_user=True
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
rig.animation_data.action=bpy.data.actions['Idle_Loop']
rig.animation_data.action_slot=rig.animation_data.action.slots[0]
scene.frame_start=0;scene.frame_end=60;scene.frame_set(0)
scene['runtime_uniform_scale']=.7
scene['source']='Existing canonical Polyworld parts on an original separate lizard mount'
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/'lizard-rider.blend'))
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
for obj in all_meshes:obj.select_set(True)
bpy.context.view_layer.objects.active=rig
out=ROOT/'.building-lizard-rider.glb'
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_apply=False,export_materials='EXPORT',export_normals=True,export_texcoords=True,export_yup=True,export_extras=True,export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,export_force_sampling=True,export_skins=True,export_all_influences=False,export_rest_position_armature=True)
out.replace(ROOT/'lizard-rider.glb')
report={'format':1,'input_hashes':HASHES,'rider_scale':SCALE,'rider_hip':list(HIP),'runtime_scale':.7,'bones':len(bones),'triangles':sum(sum(len(p.vertices)-2 for p in obj.data.polygons) for obj in all_meshes),'skin_nodes':skin_nodes,'faction_nodes':faction_nodes,'unlit_nodes':unlit_nodes,'rider_meshes':mesh_report,'stirrup_fit':stirrup_adjustments,'left_grip':list(left_grip),'spear':{'node':'Lancer Spear','hand_bone':hand,'tip_bone':'SpearTip','source':'characters/mounts/source/horseman-lancer/horseman-lancer.blend','tip_samples':tip_samples},'clips':[{'name':'Idle_Loop','duration':2,'loop':True},{'name':'Walk_Loop','duration':1.2,'speed':.65,'loop':True},{'name':'Trot_Loop','duration':.8,'speed':1.25,'loop':True},{'name':'Thrust','duration':22/30,'strike_time':8/30,'loop':False},{'name':'Death','duration':1.6,'loop':False}],'changes':'Seated existing modular parts; local armor recolor; original spear mesh socket transform; rider compensation, fitted reins/stirrups and adapted thrust.'}
report['spear']['riding_carry'] = {
    'wrist_translation_follow': WRIST_GAIT_FOLLOW,
    'grip_rotation_follow': SPEAR_GAIT_FOLLOW,
    'method': 'Solve the right elbow against the braced wrist during idle, walk and trot.'
}
report['death'] = {
    'grounded_hold_frame': 40,
    'motion': 'Front knees buckle, hips drop, rider slips onto the spear side, tail and spear settle.'
}
(SOURCE/'animation-report.json').write_text(json.dumps(report,indent=2)+'\n')
for path in INPUTS:assert hashlib.sha256(path.read_bytes()).hexdigest()==HASHES[str(path.relative_to(ART))]
print('LIZARD RIDER READY',len(bones),'bones',report['triangles'],'triangles')
