"""Build an original LvD catapult from the approved four-view concept.

Run through Blender in background mode. Editable X mirrors, linked wheels,
open scoop geometry and named animation pivots are retained in the source.
"""

import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector


ART = Path(__file__).resolve().parents[4]
ROOT = ART / "vehicles"
SOURCE = ROOT / "source/catapult"
ATLAS = ART / "terrain/lvd_buildings/textures/buildings-atlas.png"
TAU = math.tau
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
SOURCE.mkdir(parents=True, exist_ok=True)

models = bpy.data.collections.new("Catapult editable components")
references = bpy.data.collections.new("Approved reference - not exported")
bpy.context.scene.collection.children.link(models)
bpy.context.scene.collection.children.link(references)


def solid(name, color):
    """Make a simple matte diffuse material with no extra image dependencies."""
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = 0
    shader.inputs["Roughness"].default_value = .86
    return material


wood = solid("Shared LvD painted trim", (.48,.25,.09))
image = bpy.data.images.load(str(ATLAS))
image.pack()
node = wood.node_tree.nodes.new("ShaderNodeTexImage")
node.image = image
wood.node_tree.links.new(node.outputs["Color"],
                        wood.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
iron = solid("Matte forged iron", (.235,.22,.215))
iron_light = solid("Iron bevel and rivets", (.36,.33,.31))
rope = solid("Natural hemp rope", (.63,.43,.23))
gold = solid("Muted gold faction detail", (.74,.48,.12))
stone = solid("Gray projectile stone", (.34,.35,.37))


def parent_at(name, point=(0,0,0), role=None, parent=None):
    """Create a meaningful animation pivot without authoring any animation."""
    obj = bpy.data.objects.new(name, None)
    models.objects.link(obj)
    obj.location = point
    obj.empty_display_type = "ARROWS"
    obj.empty_display_size = .15
    if role:
        obj["role"] = role
    if parent:
        obj.parent = parent
    bpy.context.view_layer.update()
    return obj


root = parent_at("Catapult", role="vehicle_root")
root["forward"] = "Blender -Y; glTF +Z"
root["status"] = "Static model with editable mechanism pivots; no animation."
frame = parent_at("Frame", role="stationary_chassis", parent=root)
arm_pivot = parent_at("Throwing arm pivot", (0,0,1.66), "throwing_arm_pivot", root)
arm_pivot["rotation_axis"] = "local X"
winch_pivot = parent_at("Winch axle pivot", (0,.85,1.04), "winch_pivot", root)
winch_pivot["rotation_axis"] = "local X"


def attach(obj, parent):
    """Keep world-authored mesh coordinates while parenting to a useful pivot."""
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()


def tile_uv(kind, u, v):
    """Sample safe atlas regions, avoiding trim borders and the cloth emblem."""
    if kind == "cloth":
        return ((1+.04+.26*u)/4, 1-(2+.02+.13*(1-v))/4)
    return ((1+.29+.33*u)/4, 1-(1+.035+.93*(1-v))/4)


def make_mesh(name, verts, faces, material=wood, parent=frame, kind="wood",
              grain=(0,0,1), mirror=False, materials=None, mat_indices=None):
    """Create correct outward normals and explicitly aligned trim coordinates."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    models.objects.link(obj)
    for material in materials or [material]:
        mesh.materials.append(material)
    if mat_indices:
        for polygon,index in zip(mesh.polygons,mat_indices):
            polygon.material_index=index
    uv = mesh.uv_layers.new(name="Trim UVs")
    grain = Vector(grain).normalized()
    for polygon in mesh.polygons:
        points = [mesh.vertices[index].co for index in polygon.vertices]
        length = [point.dot(grain) for point in points]
        low, high = min(length), max(length)
        side = polygon.normal.cross(grain)
        if side.length < .001 or high-low < .0001:
            axis = max(range(3),key=lambda i:abs(polygon.normal[i]))
            axes = [i for i in range(3) if i!=axis]
            side = Vector(tuple(1 if i==axes[0] else 0 for i in range(3)))
            face_grain = Vector(tuple(1 if i==axes[1] else 0 for i in range(3)))
            length = [point.dot(face_grain) for point in points]
            low,high=min(length),max(length)
        else:
            side.normalize()
        across = [point.dot(side) for point in points]
        left,right=min(across),max(across)
        for loop_index,point,along,cross in zip(polygon.loop_indices,points,length,across):
            u=(cross-left)/max(right-left,1e-6)
            v=(along-low)/max(high-low,1e-6)
            uv.data[loop_index].uv=tile_uv(kind,u,v)
    if mirror:
        mod=obj.modifiers.new("Live left-right symmetry","MIRROR")
        mod.use_clip=True
        mod.use_mirror_merge=True
        mod.merge_threshold=.0001
    if parent:
        attach(obj,parent)
    return obj


def beam(name, start, end, width, depth=None, material=wood, parent=frame,
         mirror=False, bevel=.018, kind="wood"):
    """Extrude an eight-sided chamfered timber section with longitudinal grain."""
    a,b=Vector(start),Vector(end)
    axis=(b-a).normalized()
    guide=Vector((1,0,0))
    if abs(axis.dot(guide))>.95:
        guide=Vector((0,1,0))
    u=guide-axis*axis.dot(guide)
    u.normalize()
    v=axis.cross(u).normalized()
    depth=depth or width
    wx,wy=width/2,depth/2
    bevel=min(bevel,wx*.35,wy*.35)
    ring=[(-wx+bevel,-wy),(wx-bevel,-wy),(wx,-wy+bevel),(wx,wy-bevel),
          (wx-bevel,wy),(-wx+bevel,wy),(-wx,wy-bevel),(-wx,-wy+bevel)]
    verts=[tuple(point+u*x+v*y) for point in [a,b] for x,y in ring]
    faces=[tuple(range(7,-1,-1)),tuple(range(8,16))]
    for j in range(8):
        k=(j+1)%8
        faces.append((j,k,8+k,8+j))
    return make_mesh(name,verts,faces,material,parent,kind,axis,mirror)


def cylinder(name, center, radius, depth, material=iron, axis="X", segments=12,
             parent=frame, kind="wood", mirror=False):
    """Make a closed low-poly cylinder with an explicit axle axis."""
    center=Vector(center)
    direction={"X":Vector((1,0,0)),"Y":Vector((0,1,0)),"Z":Vector((0,0,1))}[axis]
    u=Vector((0,1,0)) if axis=="X" else Vector((1,0,0))
    v=direction.cross(u)
    verts=[]
    for t in [-depth/2,depth/2]:
        for j in range(segments):
            angle=TAU*j/segments
            verts.append(tuple(center+direction*t+radius*(u*math.sin(angle)+v*math.cos(angle))))
    faces=[tuple(range(segments-1,-1,-1)),tuple(range(segments,2*segments))]
    for j in range(segments):
        k=(j+1)%segments
        faces.append((j,k,segments+k,segments+j))
    return make_mesh(name,verts,faces,material,parent,kind,direction,mirror)


def annulus(name, outer, inner, depth, material, segments=16):
    """Build an open wheel ring around local X rather than a solid disk."""
    verts=[]
    for x,r in [(-depth/2,outer),(depth/2,outer),(-depth/2,inner),(depth/2,inner)]:
        for j in range(segments):
            angle=TAU*j/segments
            verts.append((x,r*math.sin(angle),r*math.cos(angle)))
    faces=[]
    for j in range(segments):
        k=(j+1)%segments
        faces.extend([(j,k,segments+k,segments+j),
                      (2*segments+k,2*segments+j,3*segments+j,3*segments+k),
                      (segments+j,segments+k,3*segments+k,3*segments+j),
                      (k,j,2*segments+j,2*segments+k)])
    return make_mesh(name,verts,faces,material,None)


def tube(name, points, radius, material=rope, sides=6, parent=frame):
    """Sweep a stable polygonal rope without frame flips."""
    points=[Vector(p) for p in points]
    verts,faces=[],[]
    previous=None
    for i,p in enumerate(points):
        tangent=points[min(i+1,len(points)-1)]-points[max(i-1,0)]
        tangent.normalize()
        if previous is None:
            guide=Vector((1,0,0))
            if abs(tangent.dot(guide))>.95:
                guide=Vector((0,1,0))
            u=tangent.cross(guide)
        else:
            u=previous-tangent*previous.dot(tangent)
        u.normalize()
        previous=u
        v=tangent.cross(u)
        for j in range(sides):
            angle=TAU*j/sides
            verts.append(tuple(p+radius*(u*math.cos(angle)+v*math.sin(angle))))
    for i in range(len(points)-1):
        for j in range(sides):
            k=(j+1)%sides
            faces.append((i*sides+j,i*sides+k,(i+1)*sides+k,(i+1)*sides+j))
    faces.extend([tuple(range(sides-1,-1,-1)),
                  tuple((len(points)-1)*sides+j for j in range(sides))])
    return make_mesh(name,verts,faces,material,parent)


# The chassis is an open perimeter frame, supported by two independent axles.
beam("Mirrored longitudinal chassis rails",(.61,-1.17,.62),(.61,1.17,.62),
     .23,.25,mirror=True)
for name,y in [("Front",-1.15),("Rear",1.15),("Central",0)]:
    beam(name+" chassis crossmember",(-.72,y,.62),(.72,y,.62),.23,.25)
for label,y in [("Front",-.82),("Rear",.82)]:
    pivot=parent_at(label+" chassis axle",(0,y,.44),"chassis_axle",root)
    cylinder(label+" axle shaft",(0,y,.44),.075,1.92,iron,parent=pivot)
    for x in [-.61,.61]:
        beam(label+" axle bearing",(x,y,.41),(x,y,.62),.17,.16,iron,parent=frame)

# One wheel is authored, then all four wheels share its evaluated mesh data.
wheel_parts=[]
wheel_parts.append(annulus("Wheel iron tire",.44,.377,.205,iron,16))
wheel_parts.append(annulus("Wheel wooden rim",.385,.31,.17,wood,16))
for j in range(6):
    angle=TAU*j/6
    p1=(0,.075*math.sin(angle),.075*math.cos(angle))
    p2=(0,.33*math.sin(angle),.33*math.cos(angle))
    wheel_parts.append(beam("Open wheel spoke",p1,p2,.105,.135,parent=None,bevel=.012))
wheel_parts.append(cylinder("Wheel wooden hub",(0,0,0),.135,.24,wood,parent=None))
wheel_parts.append(cylinder("Wheel iron hub cap",(.145,0,0),.102,.065,iron_light,parent=None,segments=8))
for j in range(6):
    angle=TAU*j/6
    wheel_parts.append(cylinder("Wheel tire rivet",(.112,.408*math.sin(angle),.408*math.cos(angle)),
                                .017,.018,iron_light,parent=None,segments=6))
bpy.ops.object.select_all(action="DESELECT")
for obj in wheel_parts: obj.select_set(True)
bpy.context.view_layer.objects.active=wheel_parts[0]
bpy.ops.object.join()
wheel_template=bpy.context.object
wheel_data=wheel_template.data
wheel_data.name="Shared four-wheel open-spoked mesh"
bpy.data.objects.remove(wheel_template,do_unlink=True)
for side,x in [("Left",-.92),("Right",.92)]:
    for end,y in [("front",-.82),("rear",.82)]:
        pivot=parent_at(side+" "+end+" wheel pivot",(x,y,.44),"wheel_pivot",root)
        pivot["rotation_axis"]="local X"
        if x<0: pivot.rotation_euler.z=math.pi
        obj=bpy.data.objects.new(side+" "+end+" wheel",wheel_data)
        models.objects.link(obj)
        obj.parent=pivot
        obj["role"]="wheel"

# Broad side frames leave open triangular spaces and cradle a transverse shaft.
beam("Mirrored front A-frame brace",(.49,-.91,.73),(.49,0,1.72),.24,.25,mirror=True)
beam("Mirrored rear A-frame brace",(.49,.91,.73),(.49,0,1.72),.24,.25,mirror=True)
beam("Mirrored central A-frame upright",(.49,0,.73),(.49,0,1.88),.23,.25,mirror=True)
cylinder("Main throwing arm axle",(0,0,1.66),.105,1.37,iron,parent=arm_pivot)
cylinder("Mirrored axle bearing plate",(.645,0,1.66),.165,.055,iron,segments=8,mirror=True)
cylinder("Mirrored axle pin head",(.687,0,1.66),.090,.045,iron_light,segments=8,mirror=True)
for y in [-1.274,1.274]:
    beam("Mirrored chassis end strap",(.49,y,.46),(.49,y,.80),.115,.035,
         iron,mirror=True,bevel=.006)
    for z in [.52,.72]:
        cylinder("Mirrored frame rivet",(.49,y,z),.035,.025,iron_light,axis="Y",segments=8,mirror=True)
beam("Mirrored outer frame iron strap",(.739,-.14,.62),(.739,.14,.62),.028,.22,
     iron,mirror=True,bevel=.004)
cylinder("Mirrored outer frame bolt",(.758,0,.62),.041,.027,iron_light,segments=8,mirror=True)

# One connected throwing-arm assembly pivots at the main axle.
arm=beam("Single raised throwing arm",(0,-.18,1.50),(0,1.04,2.60),.29,.25,
         parent=arm_pivot,bevel=.025)
arm["role"]="throwing_arm"
axis=(Vector((0,1.04,2.60))-Vector((0,-.18,1.50))).normalized()
beam("Arm spoon-neck iron collar",(0,.87,2.447),(0,1.01,2.573),.333,.29,
     iron,parent=arm_pivot,bevel=.015)
for offset in [.905,.975]:
    z=2.447+(offset-.87)*.9
    cylinder("Arm collar rivet",(.18,offset,z),.031,.024,iron_light,parent=arm_pivot,segments=8)

# A continuous double-wall bowl has a real open mouth beneath its removable rock.
bowl_axis=Vector((0,-.48,.8773)).normalized()
bowl_u=Vector((1,0,0))
bowl_v=bowl_axis.cross(bowl_u).normalized()
bowl_origin=Vector((0,1.055,2.595))
profile=[(0,.12),(.045,.25),(.15,.395),(.32,.47),
         (.355,.465),(.355,.405),(.29,.405),(.15,.335),(.08,.19)]
segments=12
verts=[]
for height,radius in profile:
    for j in range(segments):
        angle=TAU*j/segments
        p=bowl_origin+bowl_axis*height+radius*(bowl_u*math.cos(angle)+bowl_v*math.sin(angle))
        verts.append(tuple(p))
faces=[]
for i in range(len(profile)-1):
    for j in range(segments):
        k=(j+1)%segments
        faces.append((i*segments+j,i*segments+k,(i+1)*segments+k,(i+1)*segments+j))
# The bottom exterior is capped and the inside ends at one real center vertex.
faces.append(tuple(range(segments-1,-1,-1)))
center_index=len(verts)
verts.append(tuple(bowl_origin+bowl_axis*.075))
last=(len(profile)-1)*segments
for j in range(segments):
    faces.append((last+j,last+(j+1)%segments,center_index))
bowl=make_mesh("Open wooden throwing spoon",verts,faces,parent=arm_pivot)
bowl["role"]="open_throwing_bowl"
bowl["opening_radius"]=.405

# Broad low-frequency stone facets preserve the silhouette without masonry seams.
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.342,
                                    location=bowl_origin+bowl_axis*.36)
rock=bpy.context.object
rock.name="Removable stone projectile"
for collection in list(rock.users_collection): collection.objects.unlink(rock)
models.objects.link(rock)
rock.scale=(1.04,.93,1.02)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
rock.data.materials.append(stone)
rock["role"]="projectile"
world=rock.matrix_world.copy()
rock.parent=arm_pivot
rock.matrix_world=world

# Front padded stop beam visibly identifies the firing direction.
beam("Front wooden stop beam",(-.73,-1.04,.98),(.73,-1.04,.98),.22,.23)
cylinder("Blue padded arm stop",(0,-1.04,.98),.18,.93,wood,segments=12,kind="cloth")
for x in [-.43,.43]:
    pts=[(x,-1.04+.192*math.sin(TAU*j/12),.98+.192*math.cos(TAU*j/12)) for j in range(13)]
    tube("Stop padding rope binding",pts,.023,rope,sides=5)
for x in [-.62,.62]:
    beam("Front stop vertical support",(x,-1.04,.70),(x,-1.04,1.02),.17,.17)

banner_outline=[(-.215,-1.19,.90),(.215,-1.19,.90),
                (-.215,-1.30,.76),(.215,-1.30,.76),
                (-.215,-1.30,.275),(0,-1.312,.385),(.215,-1.30,.275)]
banner_faces=[(0,1,3,2),(2,3,6,5,4)]
banner=make_mesh("Gold-edged faction banner",banner_outline,banner_faces,gold)
banner.modifiers.new("Banner backing thickness","SOLIDIFY").thickness=.012
blue_verts=[(-.190,-1.201,.90),(.190,-1.201,.90),
            (-.190,-1.312,.76),(.190,-1.312,.76),
            (-.190,-1.312,.315),(0,-1.324,.410),(.190,-1.312,.315)]
make_mesh("Blue banner cloth",blue_verts,banner_faces,wood,kind="cloth")
diamond=[(0,-1.329,.712),(.079,-1.329,.630),(0,-1.329,.548),(-.079,-1.329,.630),
         (0,-1.349,.630)]
make_mesh("Gold banner diamond",diamond,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],gold)

# Rear winch is a coherent spool, ratchet and crank with one arm connection.
for x in [-.49,.49]:
    beam("Rear winch bearing post",(x,.85,.73),(x,.85,1.22),.17,.17)
cylinder("Winch cross shaft",(0,.85,1.04),.060,1.43,iron,parent=winch_pivot)
cylinder("Wooden winch drum",(0,.85,1.04),.148,.82,wood,parent=winch_pivot)
for x in [-.43,.43]:
    cylinder("Winch drum flange",(x,.85,1.04),.225,.045,wood,parent=winch_pivot)
coil=[]
for j in range(85):
    t=j/84
    angle=TAU*7*t
    coil.append((-.365+.73*t,.85+.19*math.sin(angle),1.04+.19*math.cos(angle)))
tube("Continuous rope wrapped on drum",coil,.047,rope,sides=5,parent=winch_pivot)
tube("Winch rope to throwing arm",[coil[-1],(.22,.73,1.42),
                                  (.10,.63,1.66),(0,.575,1.977)],.045,rope,sides=6)
beam("Arm rope anchor collar",(0,.43,2.048),(0,.50,2.111),.318,.28,
     iron,parent=arm_pivot,bevel=.008)
teeth=14
verts=[]
for x in [.57,.62]:
    for j in range(teeth*4):
        radius=.225 if j%4 in [0,1] else .188
        angle=TAU*j/(teeth*4)
        verts.append((x,.85+radius*math.sin(angle),1.04+radius*math.cos(angle)))
n=teeth*4
faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
for j in range(n):
    k=(j+1)%n
    faces.append((j,k,n+k,n+j))
make_mesh("Rear toothed winch ratchet",verts,faces,iron,parent=winch_pivot)
cylinder("Ratchet bolt",(.646,.85,1.04),.058,.048,iron_light,parent=winch_pivot,segments=8)
beam("Ratchet pawl",(.66,.91,.77),(.66,.98,.92),.045,.055,iron,bevel=.005)
beam("Winch crank offset",(.735,.85,1.04),(.735,1.02,1.24),.055,.055,
     iron,parent=winch_pivot,bevel=.006)
cylinder("Crank handgrip spindle",(.82,1.02,1.24),.025,.22,iron,parent=winch_pivot)
cylinder("Wooden crank handgrip",(.91,1.02,1.24),.051,.22,wood,parent=winch_pivot,segments=8)

# Preserve references in the source while excluding them from the runtime model.
if (SOURCE/"concept.png").exists():
    ref_image=bpy.data.images.load(str(SOURCE/"concept.png"))
    ref_image.pack()
    for name,loc,rot in [("Front reference",(0,2,1.5),(math.pi/2,0,0)),
                         ("Side reference",(-2,0,1.5),(math.pi/2,0,math.pi/2))]:
        obj=bpy.data.objects.new(name,None)
        references.objects.link(obj)
        obj.empty_display_type="IMAGE"
        obj.data=ref_image
        obj.empty_display_size=3
        obj.location=loc
        obj.rotation_euler=rot
        obj.hide_render=True
        obj.hide_viewport=True

scene=bpy.context.scene
scene.unit_settings.system="METRIC"
scene["asset"]="Original LvD wooden catapult"
scene["workflow"]="Live X-mirrored frame, linked open-spoked wheels, shared building trim, articulated authoring groups."
scene["license"]="CC0-1.0 original asset; build code MIT."
bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT")
for obj in models.objects: obj.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/"catapult.blend"))
temporary=ROOT/".building-catapult.glb"
bpy.ops.export_scene.gltf(filepath=str(temporary),export_format="GLB",use_selection=True,
                         export_apply=True,export_texcoords=True,export_normals=True,
                         export_materials="EXPORT",export_animations=False,
                         export_yup=True,export_extras=True)
temporary.replace(ROOT/"catapult.glb")
depsgraph=bpy.context.evaluated_depsgraph_get()
records=[]
for obj in models.objects:
    if obj.type!="MESH": continue
    evaluated=obj.evaluated_get(depsgraph)
    mesh=evaluated.to_mesh()
    mesh.calc_loop_triangles()
    records.append({"name":obj.name,"triangles":len(mesh.loop_triangles),
                    "vertices":len(mesh.vertices),"role":obj.get("role"),
                    "mirror":any(m.type=="MIRROR" for m in obj.modifiers),
                    "mesh_data":obj.data.name})
    evaluated.to_mesh_clear()
report={"format":1,"static":True,"blender_forward":"-Y","ground":0,
        "shared_atlas":"terrain/lvd_buildings/textures/buildings-atlas.png",
        "triangles":sum(item["triangles"] for item in records),"objects":records,
        "mechanism_pivots":[obj.name for obj in models.objects if obj.type=="EMPTY"],
        "wheel_count":4,"chassis_axles":2}
(SOURCE/"build-report.json").write_text(json.dumps(report,indent=2)+"\n")
print("CATAPULT BUILD",report["triangles"],"triangles")
