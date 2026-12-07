"""Build the compact Stone Circle from real Polyworld RockGen geometry."""

import argparse
import json
import math
import random
import struct
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


ART = Path(__file__).resolve().parents[4]
parser = argparse.ArgumentParser()
parser.add_argument("--work", type=Path, default=ART / "tmp/stone-circle-chipped-paving-20261204")
parser.add_argument("--skip-render", action="store_true")
parser.add_argument("--rock-data", type=Path)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
WORK = args.work.resolve()
ATLAS = ART / "terrain/lvd_buildings/textures/buildings-atlas.png"
SOURCE = ART / "terrain/lvd_buildings/source/stone_circle"
ROCK_ATLAS = ART / "terrain/rockgen/rock-trim-atlas.png"
ROCK_DATA = args.rock_data or SOURCE / "rockgen-components.json"
if not ROCK_DATA.exists():
    ROCK_DATA = WORK / "rockgen-components.json"
ROCKS = {r["name"]: r for r in json.loads(ROCK_DATA.read_text())["rocks"]}
REFERENCE = SOURCE / "concept.png"
SUPPLEMENTAL = SOURCE / "modeling-reference.png"
WORK.mkdir(parents=True, exist_ok=True)
(WORK / "renders").mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
parts = bpy.data.collections.new("Stone Circle - editable components")
scene.collection.children.link(parts)
stage = bpy.data.collections.new("Review stage - not exported")
scene.collection.children.link(stage)
references = bpy.data.collections.new("Approved concept - not exported")
scene.collection.children.link(references)
atlas = bpy.data.images.load(str(ATLAS))
atlas.pack()
rock_atlas = bpy.data.images.load(str(ROCK_ATLAS))
rock_atlas.pack()


def material(name, tint=(1,1,1,1), image=atlas, vertex_colors=False):
    """Use the shared albedo atlas with a neutral white material factor."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (1, 1, 1, 1)
    shader.inputs["Roughness"].default_value = .88
    shader.inputs["Metallic"].default_value = 0
    shader.inputs["Specular IOR Level"].default_value = .12
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    mix=mat.node_tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type="MULTIPLY"
    mix.inputs[0].default_value=1
    mix.inputs[2].default_value=tint
    mat.node_tree.links.new(tex.outputs["Color"], mix.inputs[1])
    if vertex_colors:
        colors=mat.node_tree.nodes.new("ShaderNodeVertexColor")
        colors.layer_name="Color"
        multiply=mat.node_tree.nodes.new("ShaderNodeMixRGB")
        multiply.blend_type="MULTIPLY"
        multiply.inputs[0].default_value=1
        mat.node_tree.links.new(mix.outputs[0],multiply.inputs[1])
        mat.node_tree.links.new(colors.outputs["Color"],multiply.inputs[2])
        mat.node_tree.links.new(multiply.outputs[0],shader.inputs["Base Color"])
    else:
        mat.node_tree.links.new(mix.outputs[0], shader.inputs["Base Color"])
    mat["export_base_color_factor"]=list(tint)
    return mat


stone = material("Stone Circle RockGen gray stone",(.86,.85,.86,1),rock_atlas,True)
cloth = material("Stone Circle cloth - faction")
moss = material("Stone Circle moss - shared atlas",(.72,.73,.61,1))


def uv_patch(kind, u, v):
    """Sample padded tile interiors and exclude brick joints and the banner emblem."""
    if kind == "cloth":
        return ((1 + .04 + .26*u)/4, (1 + .85 + .13*v)/4)
    if kind == "moss":
        return ((2 + .31 + .16*u)/4, (1 + .27 + .15*v)/4)
    # Interior of one large gray stone; no mortar lines on the monoliths.
    return (.125, 1-.375)


def mesh_object(name, vertices, faces, mat=stone, kind="stone", category="stone", recalc_normals=True):
    """Create an outward-facing mesh with finite projected trim coordinates."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    parts.objects.link(obj)
    mesh.materials.append(mat)
    colors=mesh.color_attributes.new(name="Color",type="FLOAT_COLOR",domain="CORNER")
    for c in colors.data:
        c.color=(1,1,1,1)
    obj["stage"] = category
    obj["atlas_region"] = kind
    layer = mesh.uv_layers.new(name="Shared LvD trim UV")
    for poly in mesh.polygons:
        normal_axis = max(range(3), key=lambda i: abs(poly.normal[i]))
        axes = [i for i in range(3) if i != normal_axis]
        points = [mesh.vertices[i].co for i in poly.vertices]
        # World-aligned projection remains continuous across extruded stone rings.
        all_points=[v.co for v in mesh.vertices] if category in ["stone","lintel"] else points
        low = [min(p[a] for p in all_points) for a in axes]
        high = [max(p[a] for p in all_points) for a in axes]
        for loop in poly.loop_indices:
            p = mesh.vertices[mesh.loops[loop].vertex_index].co
            u = (p[axes[0]]-low[0]) / max(high[0]-low[0], 1e-5)
            v = (p[axes[1]]-low[1]) / max(high[1]-low[1], 1e-5)
            layer.data[loop].uv = uv_patch(kind, u, v)
    return obj


def symmetry(obj):
    """Keep a live X mirror so the editable source retains paired geometry."""
    mod = obj.modifiers.new("Live left-right symmetry", "MIRROR")
    mod.use_clip = True
    mod.use_mirror_merge = True
    mod.merge_threshold = .0001
    return obj


def rock(name, center, recipe, mirror=False, lintel=False):
    """Import the exact generated planes, trim UVs and vertex shade from RockGen."""
    data=ROCKS[recipe]
    low,high=data["minimum"],data["maximum"]
    cx,cy,base=center
    vertices=[(v["position"][0]-(low[0]+high[0])/2+cx,
               -v["position"][2]+(low[2]+high[2])/2+cy,
               v["position"][1]-low[1]+base) for v in data["vertices"]]
    ids=data["indices"]
    faces=[tuple(ids[i:i+3]) for i in range(0,len(ids),3)]
    obj=mesh_object(name,vertices,faces,category="lintel" if lintel else "stone",recalc_normals=False)
    uv=obj.data.uv_layers.active.data
    colors=obj.data.color_attributes["Color"].data
    for loop in obj.data.loops:
        v=data["vertices"][loop.vertex_index]
        uv[loop.index].uv=(v["uv"][0],1-v["uv"][1])
        shade=v.get("nativeShade",v["shade"])
        colors[loop.index].color=(shade,shade,shade,1)
    normals=[(v["normal"][0],-v["normal"][2],v["normal"][1]) for v in data["vertices"]]
    obj.data.normals_split_custom_set_from_vertices(normals)
    obj["rockgen_recipe"]=recipe
    obj["rockgen_seed"]=data["settings"]["seed"]
    if mirror:
        symmetry(obj)
    return obj


def slab(name, outline, z, thickness, category="foundation"):
    """Make angular paving with RockGen fill and selective worn-edge UV bands."""
    center=Vector((sum(p[0] for p in outline)/len(outline),sum(p[1] for p in outline)/len(outline)))
    verts=[]
    n=len(outline)
    for level,scale in [(z-thickness,.98),(z-.018,1),(z,.94),(z,.80)]:
        for x,y in outline:
            p=center+(Vector((x,y))-center)*scale
            verts.append((p.x,p.y,level))
    faces=[tuple(range(n-1,-1,-1)),tuple(3*n+i for i in range(n))]
    for r in range(3):
        for j in range(n):
            k=(j+1)%n
            faces.append((r*n+j,r*n+k,(r+1)*n+k,(r+1)*n+j))
    obj=mesh_object(name,verts,faces,category=category)
    rng=random.Random(name)
    uv=obj.data.uv_layers.active.data
    colors=obj.data.color_attributes["Color"].data
    for p in obj.data.polygons:
        shade=.86+rng.random()*.13
        # The final coplanar ring is the same narrow worn lip used by RockGen.
        wear=p.index>=2+2*n and rng.random()<.50
        u0=.02+int(rng.random()*4)*.25
        for j,li in enumerate(p.loop_indices):
            uv[li].uv=(u0+(.08 if j in [1,2] else 0),1-(.020 if j<2 else .008)) if wear else (.125,.625)
            colors[li].color=(shade,shade,shade,1)
    return obj


def clip_paver(polygon, normal, distance):
    """Clip a convex flagstone cell against one neighboring site's bisector."""
    result=[]
    for i,a in enumerate(polygon):
        b=polygon[(i+1)%len(polygon)]
        da=a[0]*normal[0]+a[1]*normal[1]-distance
        db=b[0]*normal[0]+b[1]*normal[1]-distance
        if da<=0:
            result.append(a)
        if (da<0<db) or (db<0<da):
            t=da/(da-db)
            result.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
    return result


def weather_paver(polygon, site, index):
    """Cut uneven corners and occasional notches into independently placed tiles."""
    rng=random.Random(41807+index*113)
    # Independent width/depth, rotation and offset break the fitted-cell pattern.
    width=rng.uniform(.57,.82)
    depth=rng.uniform(.57,.83)
    angle=rng.uniform(-.20,.20)
    offset=(rng.uniform(-.038,.038),rng.uniform(-.038,.038))
    outline=[]
    for p in polygon:
        x=(p[0]-site[0])*width
        y=(p[1]-site[1])*depth
        outline.append((site[0]+offset[0]+x*math.cos(angle)-y*math.sin(angle),
                        site[1]+offset[1]+x*math.sin(angle)+y*math.cos(angle)))
    # Corner chips cut off pieces of stone instead of adding decorative facets.
    cut_indices=set(rng.sample(range(len(outline)),min(2,len(outline)-3)))
    chipped=[]
    for j,p in enumerate(outline):
        if j in cut_indices:
            previous=outline[(j-1)%len(outline)]
            following=outline[(j+1)%len(outline)]
            a=rng.uniform(.12,.33)
            b=rng.uniform(.16,.39)
            chipped.append((p[0]+(previous[0]-p[0])*a,p[1]+(previous[1]-p[1])*a))
            chipped.append((p[0]+(following[0]-p[0])*b,p[1]+(following[1]-p[1])*b))
        else:
            chipped.append(p)
    # A few long edges lose a visibly angular bite, leaving irregular grass gaps.
    if index%3==1:
        j=max(range(len(chipped)),key=lambda k:
            (chipped[(k+1)%len(chipped)][0]-chipped[k][0])**2+
            (chipped[(k+1)%len(chipped)][1]-chipped[k][1])**2)
        a=Vector(chipped[j]);b=Vector(chipped[(j+1)%len(chipped)])
        edge=b-a
        inward=Vector((-edge.y,edge.x)).normalized()
        t=rng.uniform(.35,.62)
        spread=rng.uniform(.10,.16)
        bite=min(rng.uniform(.045,.085),edge.length*.18)
        points=[a+edge*(t-spread),a+edge*t+inward*bite,a+edge*(t+spread)]
        chipped[j+1:j+1]=[tuple(p) for p in points]
    return chipped


# Individual shallow flagstones meet terrain directly, without a disk or curb.
sites=[(-1.42,-.65),(-.72,-1.05),(.02,-1.30),(.70,-1.02),(1.42,-.62),
       (-1.62,.10),(-.88,-.15),(-.25,-.50),(.43,-.43),(1.01,-.05),(1.62,.18),
       (-1.43,.84),(-.87,.55),(-.20,.22),(.47,.34),(1.16,.66),
       (-.95,1.27),(-.25,.93),(.41,1.25),(1.27,1.04),(.02,1.65)]
boundary=[(-1.82,-.95),(-.78,-1.65),(.15,-1.84),(1.20,-1.42),
          (1.87,-.45),(1.82,.73),(.98,1.65),(-.15,1.89),(-1.44,1.38),(-1.90,.28)]
rng=random.Random(20261204)
for i,site in enumerate(sites):
    polygon=boundary[:]
    for j,other in enumerate(sites):
        if i==j:
            continue
        normal=(other[0]-site[0],other[1]-site[1])
        distance=(other[0]**2+other[1]**2-site[0]**2-site[1]**2)/2
        polygon=clip_paver(polygon,normal,distance)
    outline=weather_paver(polygon,site,i)
    height=rng.uniform(.024,.039)
    slab(f"Ground flagstone {i+1:02}",outline,height,height)

# The unchanged stone assembly is lowered onto terrain after removing the plinth.
ASSEMBLY_GROUND_SHIFT=.073
rock("Arch upright pair",(.68,1.23,.074-ASSEMBLY_GROUND_SHIFT),"upright",True)
rock("Side perimeter stone pair",(1.62,.35,0),"side",True)
rock("Front perimeter stone pair",(1.20,-1.32,0),"front",True)
LINTEL_BASE=1.99-ASSEMBLY_GROUND_SHIFT
lintel=rock("Single bridging lintel",(0,1.23,LINTEL_BASE),"lintel",False,True)
bpy.context.view_layer.update()

# Cloth follows sampled convex rock cross-sections over the angular lintel.
# The full-width mesh permits the drape to follow asymmetric generated stone.
from mathutils.bvhtree import BVHTree
lintel.data.calc_loop_triangles()
rock_bvh=BVHTree.FromPolygons([v.co.copy() for v in lintel.data.vertices],
    [tuple(t.vertices) for t in lintel.data.loop_triangles],all_triangles=True)
verts=[]
columns=13
rows=29
for row in range(rows):
    for j in range(columns):
        x=-.345+.69*j/(columns-1)
        theta=math.pi*max(0,min(1,(row-1)/(rows-3)))
        direction=Vector((0,math.cos(theta),math.sin(theta)))
        center=Vector((x,1.23,LINTEL_BASE+.24))
        hit,normal,index,distance=rock_bvh.ray_cast(center+direction*5,-direction,10)
        if hit is None:
            raise RuntimeError("Cannot fit cloth cross-section",row,j)
        fold=.008*(1+math.cos(j/(columns-1)*math.tau*3))
        p=hit+direction*(.026+fold)
        if row==0:
            p.z-=.15
        elif row==rows-1:
            p.z-=.32
        if row>=rows-3:
            p.y=min(p.y,min(v.co.y for v in lintel.data.vertices)-.035-fold)
        if row<=2:
            p.y=max(p.y,max(v.co.y for v in lintel.data.vertices)+.025+fold)
        verts.append(tuple(p))
faces=[]
for i in range(rows-1):
    for j in range(columns-1):
        a=i*columns+j
        faces.append((a,a+1,a+1+columns,a+columns))
banner=mesh_object("Draped faction banner",verts,faces,cloth,"cloth","banner")
solidify=banner.modifiers.new("Cloth edge thickness", "SOLIDIFY")
solidify.thickness=.009
solidify.offset=0
for polygon in banner.data.polygons:
    polygon.use_smooth=True
for polygon in banner.data.polygons:
    for loop in polygon.loop_indices:
        vi=banner.data.loops[loop].vertex_index
        row,j=divmod(vi,columns)
        banner.data.uv_layers.active.data[loop].uv=uv_patch("cloth",j/(columns-1),1-row/(rows-1))

# Sparse broad grass blades anchor the footprint without obscuring the paving.
for j,(x,y) in enumerate([(1.91,.65),(1.54,-1.55),(1.80,-.77),(.93,1.74)]):
    verts=[]
    faces=[]
    for k in range(3):
        a=k*1.9+j*.4
        w=.055
        z=.17+.06*(k%2)
        dx,dy=math.cos(a)*w,math.sin(a)*w
        b=len(verts)
        verts.extend([(x-dx,y-dy,0),(x+dx,y+dy,0),
                      (x+math.cos(a+.9)*.11,y+math.sin(a+.9)*.11,z-.035)])
        faces.append((b,b+1,b+2))
    tuft=mesh_object(f"Sparse grass tuft pair {j+1}",verts,faces,moss,"moss","detail")
    symmetry(tuft)

ref=bpy.data.objects.new("Approved Stone Circle concept v4",None)
references.objects.link(ref)
ref.empty_display_type="IMAGE"
ref.data=bpy.data.images.load(str(REFERENCE))
ref.data.pack()
ref.empty_display_size=4.2
ref.location=(0,3.0,1.35)
ref.rotation_euler=(math.pi/2,0,0)
ref.hide_render=True
if SUPPLEMENTAL.exists():
    supplemental=bpy.data.objects.new("Supplemental multiview - concept v4 remains authoritative",None)
    references.objects.link(supplemental)
    supplemental.empty_display_type="IMAGE"
    supplemental.data=bpy.data.images.load(str(SUPPLEMENTAL))
    supplemental.data.pack()
    supplemental.empty_display_size=4.2
    supplemental.location=(5,3.0,1.35)
    supplemental.rotation_euler=(math.pi/2,0,0)
    supplemental.hide_render=True
references.hide_viewport=True
scene["asset"]="Stone Circle"
scene["forward"]="Blender -Y / glTF +Z"
scene["pivot"]="Ground-level center of the original building footprint"
scene["texture_contract"]="Original RockGen 512x512 atlas with vertex shade; LvD 512x512 plain cloth and vegetation patches"


def export_asset(name, categories):
    """Evaluate source modifiers on copies and export a single ground-centered mesh."""
    depsgraph=bpy.context.evaluated_depsgraph_get()
    copies=[]
    for obj in list(parts.objects):
        if obj.type!="MESH" or obj.get("stage") not in categories:
            continue
        evaluated=obj.evaluated_get(depsgraph)
        mesh=bpy.data.meshes.new_from_object(evaluated,depsgraph=depsgraph)
        copy=bpy.data.objects.new(obj.name+" export",mesh)
        scene.collection.objects.link(copy)
        copy.matrix_world=obj.matrix_world.copy()
        copies.append(copy)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in copies:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=copies[0]
    bpy.ops.object.join()
    merged=bpy.context.object
    merged.name="StoneCircle" if name=="stone-circle" else name
    scene.cursor.location=(0,0,0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    merged.data.calc_loop_triangles()
    positions=[merged.matrix_world@v.co for v in merged.data.vertices]
    gltf_positions=[(p.x,p.z,-p.y) for p in positions]
    low=[min(p[a] for p in gltf_positions) for a in range(3)]
    high=[max(p[a] for p in gltf_positions) for a in range(3)]
    report={"triangles":len(merged.data.loop_triangles),
            "vertices":len(merged.data.vertices),
            "dimensions_blender":list(merged.dimensions),
            "dimensions_gltf":[high[a]-low[a] for a in range(3)],
            "bounds_gltf":{"min":low,"max":high},
            "nodes":1,"meshes":1,
            "source_modifier_count":sum(len(o.modifiers) for o in parts.objects if o.type=="MESH" and o.get("stage") in categories),
            "materials":[m.name for m in merged.data.materials],
            "origin":list(merged.location),
            "texture_images":sorted({str((ROCK_ATLAS if "RockGen" in m.name else ATLAS).relative_to(ART)) for m in merged.data.materials}),
            "rockgen_data":str(ROCK_DATA)}
    bpy.ops.export_scene.gltf(filepath=str(WORK/(name+".glb")),
        export_format="GLB",use_selection=True,export_apply=True,
        export_yup=True,export_materials="EXPORT",export_animations=False,
        export_cameras=False,export_lights=False,export_vertex_color="ACTIVE",export_all_vertex_colors=True)
    # The exporter does not consistently retain a Multiply node's constant tint.
    # Keep the original image and encode the same tint explicitly in glTF PBR.
    path=WORK/(name+".glb")
    raw=path.read_bytes()
    json_size=struct.unpack_from("<I",raw,12)[0]
    document=json.loads(raw[20:20+json_size])
    for sampler in document.get("samplers",[]):
        sampler.update({"minFilter":9729,"magFilter":9729,"wrapS":33071,"wrapT":33071})
    for entry in document.get("materials",[]):
        source=bpy.data.materials.get(entry.get("name",""))
        if source and "export_base_color_factor" in source:
            entry.setdefault("pbrMetallicRoughness",{})["baseColorFactor"]=list(source["export_base_color_factor"])
    data=json.dumps(document,separators=(",",":")).encode()
    data+=b" "*((-len(data))%4)
    rest=raw[20+json_size:]
    path.write_bytes(struct.pack("<4sII",b"glTF",2,20+len(data)+len(rest))+
                     struct.pack("<I4s",len(data),b"JSON")+data+rest)
    bpy.data.objects.remove(merged,do_unlink=True)
    return report


bpy.context.view_layer.update()
reports={}
roundtrip=rock("Upright native roundtrip",(0,0,0),"upright")
roundtrip["stage"]="diagnostic"
bpy.context.view_layer.update()
export_asset("upright-roundtrip",{"diagnostic"})
bpy.data.objects.remove(roundtrip,do_unlink=True)
reports["finished"]=export_asset("stone-circle",{"foundation","stone","lintel","banner","detail"})
reports["foundation"]=export_asset("stone-circle-foundation",{"foundation"})
reports["standing"]=export_asset("stone-circle-standing",{"foundation","stone"})
(WORK/"build-report.json").write_text(json.dumps(reports,indent=2)+"\n")

# Preserve an editable source without preview floor, cameras or lights.
bpy.ops.wm.save_as_mainfile(filepath=str(WORK/"stone-circle.blend"))
if args.skip_render:
    print("STONE_CIRCLE_BUILD_COMPLETE",json.dumps(reports))
    raise SystemExit(0)


def stage_object(obj):
    """Move a newly created review-only object out of the asset collection."""
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    stage.objects.link(obj)
    return obj


def aim(obj,point):
    """Aim the camera or area light toward the useful asset center."""
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()


floor_mat=bpy.data.materials.new("Review warm neutral")
floor_mat.diffuse_color=(.51,.49,.45,1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.012))
floor=stage_object(bpy.context.object)
floor.name="Review floor"
floor.data.materials.append(floor_mat)
for name,loc,energy,size in [("Key",(-3,-4,8),1100,5),("Fill",(5,1,5),600,5)]:
    bpy.ops.object.light_add(type="AREA",location=loc)
    light=stage_object(bpy.context.object)
    light.name=name
    light.data.energy=energy
    light.data.shape="DISK"
    light.data.size=size
    aim(light,(0,0,1))
bpy.ops.object.camera_add(location=(5,-7,5))
camera=stage_object(bpy.context.object)
camera.data.type="ORTHO"
camera.data.ortho_scale=5.4
scene.camera=camera
scene.render.engine="CYCLES"
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=900
scene.render.resolution_y=900
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.world=bpy.data.worlds.new("Review world")
scene.world.color=(.33,.33,.33)
scene.view_settings.view_transform="Standard"
scene.view_settings.look="Medium High Contrast" if "Medium High Contrast" in [i.identifier for i in scene.view_settings.bl_rna.properties["look"].enum_items] else "None"
for name,loc,target in [
    ("hero",(5,-8,6),(0,0,1.02)),
    ("front",(0,-10,1.35),(0,0,1.35)),
    ("right",(10,0,1.35),(0,0,1.35)),
    ("rear",(0,10,1.35),(0,0,1.35)),
    ("top",(0,0,10),(0,0,0)),
    ("rear-three-quarter",(-5,7,5),(0,0,1.02))]:
    camera.location=loc
    aim(camera,target)
    scene.render.filepath=str(WORK/"renders"/(name+".png"))
    bpy.ops.render.render(write_still=True)
print("STONE_CIRCLE_BUILD_COMPLETE",json.dumps(reports))
