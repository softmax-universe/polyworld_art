"""Build the original mirrored LvD horse and removable riding tack.

Run with Blender --background --python-exit-code 1 --python this_file.py.
Geometry is authored from the approved generated horseman concept, not from
third-party meshes. X is lateral, -Y is forward, and Z is up.
"""

import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


ART = Path(__file__).resolve().parents[3]
ROOT = ART / "characters/mounts"
SOURCE = ROOT / "source/horse"
ATLAS = ROOT / "textures/horse-atlas.png"
TAU = math.tau
PALETTE = {
    "coat": (0, 0), "lightcoat": (0, 1), "darkcoat": (0, 2),
    "muzzle": (0, 3), "mane": (1, 0), "hoof": (1, 1),
    "blaze": (1, 2), "leather": (1, 3), "cloth": (2, 0),
    "clothdark": (2, 1), "gold": (2, 2), "iron": (2, 3),
    "black": (3, 2), "ivory": (3, 3),
}
SMOOTH_ANATOMY = {
    "Horse continuous body, neck and legs", "Horse long face and cheek",
    "Horse muzzle", "Forehead ivory blaze", "Pointed ears",
    "Recessed ear interiors", "Eye socket", "Eye whites", "Dark brown eyes",
    "Eye pupils", "Eye glints", "Nostrils", "Mouth crease",
}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
SOURCE.mkdir(parents=True, exist_ok=True)
body_collection = bpy.data.collections.new("Horse anatomy")
tack_collection = bpy.data.collections.new("Removable riding tack")
reference_collection = bpy.data.collections.new("Modeling references - not exported")
for collection in (body_collection, tack_collection, reference_collection):
    bpy.context.scene.collection.children.link(collection)

atlas = bpy.data.images.load(str(ATLAS))
atlas.pack()
material = bpy.data.materials.new("Horse - shared painted color atlas")
material.use_nodes = True
bsdf = material.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Roughness"].default_value = 0.85
bsdf.inputs["Metallic"].default_value = 0.0
image_node = material.node_tree.nodes.new("ShaderNodeTexImage")
image_node.image = atlas
image_node.interpolation = "Linear"
material.node_tree.links.new(image_node.outputs["Color"], bsdf.inputs["Base Color"])
material.diffuse_color = (0.45, 0.18, 0.07, 1)


def make_mesh(name, vertices, faces, cell="coat", collection=body_collection,
              mirror=False, cells=None):
    """Create a mesh with atlas UVs, correct outward normals, and optional symmetry."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    folded = []
    for face in bm.faces:
        if len(face.verts) != 4:
            continue
        a, b, c, d = [vertex.co for vertex in face.verts]
        first = (b-a).cross(c-a)
        second = (c-a).cross(d-a)
        if first.length and second.length and first.normalized().dot(second.normalized()) < .2:
            folded.append(face)
    if folded:
        bmesh.ops.triangulate(bm, faces=folded, quad_method="BEAUTY")
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    mesh.materials.append(material)
    uv = mesh.uv_layers.new(name="Painted atlas")
    for face in mesh.polygons:
        face.use_smooth = name in SMOOTH_ANATOMY
        row, col = PALETTE[cells[face.index] if cells else cell]
        coords = [mesh.vertices[index].co for index in face.vertices]
        normal = face.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        axes = [i for i in range(3) if i != axis]
        lo = [min(co[a] for co in coords) for a in axes]
        hi = [max(co[a] for co in coords) for a in axes]
        for loop_index, co in zip(face.loop_indices, coords):
            u = (co[axes[0]] - lo[0]) / max(hi[0] - lo[0], 1e-6)
            v = (co[axes[1]] - lo[1]) / max(hi[1] - lo[1], 1e-6)
            uv.data[loop_index].uv = (
                (col + 0.10 + u * 0.80) / 4,
                1 - (row + 0.90 - v * 0.80) / 4,
            )
    if mirror:
        modifier = obj.modifiers.new("Live left-right symmetry", "MIRROR")
        modifier.use_axis[0] = True
        modifier.use_clip = True
        modifier.use_mirror_merge = True
        modifier.merge_threshold = 0.0001
    return obj


def loft(name, rings, cell="coat", sides=10, collection=body_collection,
         mirror=False, half=False):
    """Loft rings whose entries are center, lateral radius and radial vector."""
    vertices, faces = [], []
    count = sides + 1 if half else sides
    for center, rx, radial in rings:
        center, radial = Vector(center), Vector(radial)
        for j in range(count):
            angle = math.pi * j / sides if half else TAU * j / sides
            co = center + Vector((rx * math.sin(angle), 0, 0))
            co += radial * math.cos(angle)
            vertices.append(tuple(co))
    for i in range(len(rings) - 1):
        for j in range(count - 1 if half else count):
            k = j + 1 if half else (j + 1) % count
            faces.append((i * count + j, i * count + k,
                          (i + 1) * count + k, (i + 1) * count + j))
    for i in (0, len(rings) - 1):
        center_index = len(vertices)
        vertices.append(tuple(rings[i][0]))
        for j in range(count - 1 if half else count):
            k = j + 1 if half else (j + 1) % count
            faces.append((center_index, i * count + j, i * count + k))
    return make_mesh(name, vertices, faces, cell, collection, mirror)


def tube(name, points, radius, cell, collection=body_collection, sides=8,
         mirror=False):
    """Sweep a deliberate polygon tube along a path."""
    points = [Vector(p) for p in points]
    vertices, faces = [], []
    previous_u = None
    for i, point in enumerate(points):
        tangent = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        tangent.normalize()
        if previous_u is not None:
            u = previous_u - tangent * previous_u.dot(tangent)
        else:
            guide = Vector((1, 0, 0))
            if abs(tangent.dot(guide)) > .9:
                guide = Vector((0, 0, 1))
            u = tangent.cross(guide)
        u.normalize()
        previous_u = u
        v = tangent.cross(u).normalized()
        r = radius[i] if isinstance(radius, list) else radius
        for j in range(sides):
            angle = TAU * j / sides
            vertices.append(tuple(point + r * (math.cos(angle) * u + math.sin(angle) * v)))
    for i in range(len(points) - 1):
        for j in range(sides):
            k = (j + 1) % sides
            faces.append((i*sides+j, i*sides+k, (i+1)*sides+k, (i+1)*sides+j))
    faces.extend([tuple(range(sides-1, -1, -1)),
                  tuple((len(points)-1)*sides+j for j in range(sides))])
    return make_mesh(name, vertices, faces, cell, collection, mirror)


def ellipsoid(name, center, scale, cell, segments=12, rings=6, mirror=False,
              collection=body_collection):
    """Create small organic details with controlled low-poly curvature."""
    vertices, faces = [], []
    for j in range(rings + 1):
        phi = math.pi * (j + 0.04) / (rings + 0.08)
        for i in range(segments):
            theta = TAU * i / segments
            vertices.append((center[0] + scale[0] * math.sin(phi) * math.cos(theta),
                             center[1] + scale[1] * math.sin(phi) * math.sin(theta),
                             center[2] + scale[2] * math.cos(phi)))
    for j in range(rings):
        for i in range(segments):
            k = (i + 1) % segments
            faces.append((j*segments+i, j*segments+k,
                          (j+1)*segments+k, (j+1)*segments+i))
    faces.extend([tuple(range(segments-1, -1, -1)),
                  tuple(rings*segments+i for i in range(segments))])
    return make_mesh(name, vertices, faces, cell, collection, mirror)


def ribbon(name, path, width, cell, collection=tack_collection, mirror=False):
    """Make a leather ribbon with actual side-wall thickness."""
    vertices, faces = [], []
    path = [Vector(p) for p in path]
    for i, point in enumerate(path):
        tangent = path[min(i+1, len(path)-1)] - path[max(i-1, 0)]
        tangent.normalize()
        side = tangent.cross(Vector((1, 0, 0))).normalized() * width / 2
        if side.length < 0.001:
            side = Vector((0, 0, width/2))
        vertices.extend([tuple(point-side), tuple(point+side)])
    for i in range(len(path)-1):
        faces.append((i*2, i*2+1, i*2+3, i*2+2))
    obj = make_mesh(name, vertices, faces, cell, collection, mirror)
    modifier = obj.modifiers.new("Leather thickness", "SOLIDIFY")
    modifier.thickness = 0.008
    modifier.offset = 0
    return obj


# The torso, rising neck, and both positive-X legs are one connected extrusion.
# Mirror preserves a clean editable center seam instead of duplicated geometry.
body_rings = [
    (.93, 1.33, .12, .19, 0, 1),
    (.75, 1.31, .31, .36, 0, 1),
    (.52, 1.29, .37, .43, 0, 1),
    (.27, 1.27, .39, .43, 0, 1),
    (-.02, 1.27, .40, .43, 0, 1),
    (-.30, 1.28, .39, .43, 0, 1),
    (-.53, 1.31, .34, .43, 0, 1),
    (-.63, 1.47, .29, .35, .35, .937),
    (-.72, 1.69, .24, .32, .75, .6614),
    (-.84, 1.90, .18, .23, .90, .4359),
    (-.93, 2.00, .13, .17, .90, .4359),
]
vertices, faces = [], []
count = 9
for y, z, rx, radius, dy, dz in body_rings:
    for j in range(count):
        angle = math.pi * j / 8
        vertices.append((rx * math.sin(angle), y + radius*dy*math.cos(angle),
                         z + radius*dz*math.cos(angle)))
for i in range(len(body_rings)-1):
    for j in range(8):
        if i in (1, 5) and j in (4, 5, 6):
            continue
        faces.append((i*count+j, i*count+j+1, (i+1)*count+j+1, (i+1)*count+j))
for index in (0, len(body_rings)-1):
    center = len(vertices)
    vertices.append((0, body_rings[index][0], body_rings[index][1]))
    for j in range(8):
        faces.append((center, index*count+j, index*count+j+1))


def grow_leg(ring_index, centers):
    """Extrude a torso patch into an eight-sided jointed leg."""
    previous = [ring_index*count+j for j in range(4, 8)]
    previous += [(ring_index+1)*count+j for j in range(7, 3, -1)]
    for x, y, z, rx, ry in centers:
        current = []
        for j in range(8):
            angle = math.radians(22.5 + j*45)
            current.append(len(vertices))
            vertices.append((x+rx*math.cos(angle), y+ry*math.sin(angle), z))
        for j in range(8):
            k = (j+1) % 8
            faces.append((previous[j], previous[k], current[k], current[j]))
        previous = current
    faces.append(tuple(previous))


grow_leg(5, [(.28,-.44,1.04,.14,.15), (.29,-.44,.86,.115,.115),
             (.29,-.48,.64,.095,.105), (.29,-.48,.43,.073,.08),
             (.29,-.50,.27,.092,.095), (.29,-.54,.13,.085,.10)])
grow_leg(1, [(.28,.60,1.07,.18,.18), (.29,.53,.88,.15,.16),
             (.29,.59,.73,.13,.13), (.29,.66,.58,.10,.105),
             (.29,.63,.41,.085,.09), (.29,.61,.26,.083,.09),
             (.29,.57,.13,.085,.10)])
body = make_mesh("Horse continuous body, neck and legs", vertices, faces, mirror=True)

for label, y in (("Fore", -.56), ("Hind", .55)):
    hoof = loft(label + " hoof", [((.29,y,0), .116, (0,.145,0)),
                                  ((.29,y-.01,.09), .122, (0,.151,0)),
                                  ((.29,y+.025,.20), .087, (0,.106,0))],
                "hoof", sides=8, mirror=True)

# The head uses a long tapered equine profile with a defined jaw and soft muzzle.
head = loft("Horse long face and cheek", [
    ((0,-.88,2.065),.115,(0,-.080,.105)),
    ((0,-1.00,1.98),.185,(0,-.115,.155)),
    ((0,-1.14,1.83),.145,(0,-.102,.136)),
    ((0,-1.32,1.70),.147,(0,-.086,.114)),
    ((0,-1.43,1.66),.128,(0,-.066,.088)),
], sides=8, half=True, mirror=True)
muzzle = loft("Horse muzzle", [
    ((0,-1.34,1.685),.152,(0,-.089,.118)),
    ((0,-1.45,1.655),.141,(0,-.073,.098)),
    ((0,-1.50,1.64),.110,(0,-.053,.073)),
], "muzzle", sides=8, half=True, mirror=True)

# A narrow irregular blaze follows the forehead and bridge, without floating.
blaze_rows = [(-.88,2.065,.115,.080,.105,.040),
              (-1.00,1.98,.185,.115,.155,.056),
              (-1.14,1.83,.145,.102,.136,.033),
              (-1.26,1.743,.146,.0913,.1213,.025),
              (-1.32,1.70,.147,.086,.114,.033)]
blaze_vertices, blaze_faces = [], []
for y,z,rx,ry,rz,w in blaze_rows:
    cosine=math.sqrt(1-(w/rx)**2)
    blaze_vertices.extend([(0,y-ry-.004,z+rz+.004),
                           (w,y-ry*cosine-.004,z+rz*cosine+.004)])
for i in range(len(blaze_rows)-1):
    blaze_faces.append((i*2,i*2+1,i*2+3,i*2+2))
make_mesh("Forehead ivory blaze", blaze_vertices, blaze_faces, "blaze", mirror=True)

# Ears have a shallow recessed inner face, and retain pointed silhouettes.
ear_front = [(.066,-.936,2.105),(.153,-.922,2.105),
             (.180,-.940,2.305),(.133,-.966,2.245)]
ear_vertices = ear_front + [(x,y+.047,z-.008) for x,y,z in ear_front]
ear_faces = [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
make_mesh("Pointed ears", ear_vertices, ear_faces, "coat", mirror=True)
make_mesh("Recessed ear interiors", [(.086,-.943,2.126),(.134,-.937,2.126),
                                     (.165,-.949,2.275),(.130,-.965,2.229)],
          [(0,1,2,3)], "muzzle", mirror=True)

ellipsoid("Eye socket", (.176,-1.028,2.003),(.012,.065,.045),"darkcoat",mirror=True)
ellipsoid("Eye whites", (.182,-1.039,2.006),(.006,.048,.029),"ivory",mirror=True)
ellipsoid("Dark brown eyes", (.187,-1.047,2.007),(.0055,.044,.033),"mane",mirror=True)
ellipsoid("Eye pupils", (.191,-1.053,2.008),(.003,.029,.027),"black",mirror=True)
ellipsoid("Eye glints", (.195,-1.063,2.022),(.0015,.006,.006),"ivory",segments=8,rings=4,mirror=True)
ellipsoid("Nostrils", (.135,-1.447,1.697),(.010,.037,.023),"black",mirror=True)
tube("Mouth crease", [(.111,-1.491,1.609),(.123,-1.447,1.597),(.123,-1.405,1.602)],
     .0045,"darkcoat",sides=5,mirror=True)

# The mane follows the actual neck crest; discrete broad locks catch the light.
loft("Mane crest", [((0,-.83,2.075),.075,(0,-.02,.08)),
                    ((0,-.71,2.025),.083,(0,.04,.07)),
                    ((0,-.60,1.965),.09,(0,.055,.07)),
                    ((0,-.50,1.875),.095,(0,.055,.055)),
                    ((0,-.48,1.76),.09,(0,.055,.055)),
                    ((0,-.38,1.70),.025,(0,.035,.04))],
     "mane",sides=8,half=True,mirror=True)
for index,(y,z,drop) in enumerate([(-.83,2.10,.14),(-.70,2.035,.17),
                                  (-.58,1.96,.19),(-.49,1.84,.18)]):
    verts=[(.03,y-.07,z+.02),(.095,y-.05,z-.01),(.15,y+.055,z-drop),
           (.075,y+.14,z-drop*.65),(.025,y+.09,z+.005),(.095,y+.045,z-.07)]
    make_mesh("Mane lock %02d"%index,verts,[(0,1,5),(1,2,5),(2,3,5),
              (3,4,5),(4,0,5),(0,4,3,2,1)],"mane",mirror=True)
make_mesh("Forelock",[(0,-.92,2.18),(.105,-.96,2.13),(.09,-1.08,2.045),
                        (0,-1.055,2.065),(0,-.975,2.20)],
          [(0,1,2,3),(0,4,1),(4,3,2,1),(0,3,4)],"mane",mirror=True)
loft("Swept faceted tail", [((0,.88,1.46),.09,(0,.04,.08)),
                           ((0,1.03,1.37),.15,(0,.09,.11)),
                           ((0,1.12,1.18),.16,(0,.12,.09)),
                           ((0,1.15,.96),.14,(0,.11,.08)),
                           ((0,1.24,.73),.11,(0,.075,.07)),
                           ((0,1.30,.56),.025,(0,.035,.025))],
     "mane",sides=8,half=True,mirror=True)

# Saddlecloth fits over the actual barrel and has real gold edging.
cloth_profile=[(0,1.735),(.15,1.705),(.28,1.603),(.382,1.455),(.420,1.30),(.415,1.15)]
def cloth_surface(name, ys, profile, cell):
    verts=[(x,y,z) for y in ys for x,z in profile]
    faces=[]
    for i in range(len(ys)-1):
        for j in range(len(profile)-1):
            a=i*len(profile)+j
            faces.append((a,a+1,a+len(profile)+1,a+len(profile)))
    obj=make_mesh(name,verts,faces,cell,tack_collection,mirror=True)
    mod=obj.modifiers.new("Cloth edge thickness","SOLIDIFY")
    mod.thickness=.012
    return obj
cloth_surface("Blue saddlecloth",[-.30,-.02,.27,.48],cloth_profile,"cloth")
cloth_surface("Front gold saddlecloth border",[-.302,-.277],
              [(x,z+.009) for x,z in cloth_profile],"gold")
cloth_surface("Rear gold saddlecloth border",[.455,.481],
              [(x,z+.009) for x,z in cloth_profile],"gold")
cloth_surface("Lower gold saddlecloth border",[-.30,.48],[(.424,1.177),(.422,1.147)],"gold")

# The seat is a shaped shell with a raised pommel and cantle, not a box.
saddle_vertices=[]
ys=[-.26,-.17,.08,.29,.39]
for y in ys:
    edge=abs(y-.06)/.33
    for x in [0,.12,.23]:
        z=1.775+.068*edge**2-.11*(x/.23)**2
        saddle_vertices.append((x,y,z))
saddle_faces=[]
for i in range(4):
    for j in range(2):
        a=i*3+j
        saddle_faces.append((a,a+1,a+4,a+3))
saddle=make_mesh("Shaped leather saddle seat",saddle_vertices,saddle_faces,"leather",tack_collection,mirror=True)
saddle.modifiers.new("Saddle leather thickness","SOLIDIFY").thickness=.045
tube("Raised saddle pommel",[(-.23,-.25,1.73),(-.13,-.28,1.84),(0,-.28,1.865),
                             (.13,-.28,1.84),(.23,-.25,1.73)],.025,"leather",tack_collection)
tube("Raised saddle cantle",[(-.23,.36,1.73),(-.13,.40,1.84),(0,.40,1.87),
                            (.13,.40,1.84),(.23,.36,1.73)],.03,"leather",tack_collection)
ribbon("Stirrup leathers",[(.26,-.12,1.72),(.42,-.12,1.45),(.466,-.12,1.16),(.475,-.12,.99)],
       .045,"leather",mirror=True)
tube("Gold stirrup loops",[(.48,-.12,1.02),(.49,-.20,.96),(.49,-.21,.82),
                           (.49,-.03,.82),(.49,-.04,.96),(.48,-.12,1.02)],
     .018,"gold",tack_collection,sides=6,mirror=True)
tube("Stirrup treads",[(.49,-.215,.825),(.49,-.025,.825)],.022,"iron",tack_collection,sides=6,mirror=True)

# Bridle straps follow the head surface; the bit and reins remain independent.
headband=[]
for j in range(17):
    angle=TAU*j/16
    headband.append((.157*math.sin(angle),-1.365-.086*math.cos(angle),1.704+.115*math.cos(angle)))
tube("Leather noseband",headband,.017,"leather",tack_collection,sides=6)
ribbon("Bridle cheek straps",[(.12,-.87,2.13),(.194,-.97,2.055),(.20,-1.11,1.88),(.17,-1.38,1.70)],
       .032,"leather",mirror=True)
ribbon("Bridle throat straps",[(.12,-.86,2.14),(.18,-.81,2.00),(.195,-.93,1.84),(.12,-1.12,1.76)],
       .026,"leather",mirror=True)
tube("Browband",[(-.15,-1.04,2.095),(-.085,-1.075,2.10),(0,-1.085,2.105),
                  (.085,-1.075,2.10),(.15,-1.04,2.095)],.014,"leather",tack_collection,sides=6)
bit=[]
for j in range(13):
    angle=TAU*j/12
    bit.append((.18,-1.397+.035*math.cos(angle),1.699+.035*math.sin(angle)))
tube("Bit rings",bit,.008,"gold",tack_collection,sides=5,mirror=True)
ribbon("Relaxed reins",[(.19,-1.40,1.705),(.245,-1.11,1.56),(.27,-.78,1.52),
                         (.265,-.48,1.62),(.19,-.25,1.81)],
       .023,"leather",mirror=True)
for y,z in [(-1.07,1.95),(-1.37,1.72)]:
    buckle=[(.211,y-.026,z-.024),(.211,y+.026,z-.024),
            (.211,y+.026,z+.024),(.211,y-.026,z+.024),(.211,y-.026,z-.024)]
    tube("Square bridle buckle",buckle,.006,"gold",tack_collection,sides=4,mirror=True)

mount=bpy.data.objects.new("Mount seat socket",None)
body_collection.objects.link(mount)
mount.location=(0,.06,1.81)
mount.empty_display_type="ARROWS"
mount.empty_display_size=.12
mount["purpose"]="Future rider attachment; static model is not rigged."

# Retain the approved concept in authoring without exporting reference planes.
if (SOURCE/"concept.png").exists():
    ref_image=bpy.data.images.load(str(SOURCE/"concept.png"))
    ref_image.pack()
    for name,location,rotation in [
        ("Approved turnaround - front",(0,2.0,1.4),(math.pi/2,0,0)),
        ("Approved turnaround - side",(-2,0,1.4),(math.pi/2,0,math.pi/2)),
    ]:
        empty=bpy.data.objects.new(name,None)
        reference_collection.objects.link(empty)
        empty.empty_display_type="IMAGE"
        empty.data=ref_image
        empty.empty_display_size=3.0
        empty.location=location
        empty.rotation_euler=rotation
        empty.color[3]=.3
        empty.hide_render=True
        empty.hide_viewport=True

scene=bpy.context.scene
scene.unit_settings.system="METRIC"
scene["asset"]="Original LvD horse, modeled from approved mounted-knight concept"
scene["axis_convention"]="Blender +Z up, -Y forward; exported glTF +Y up."
scene["workflow"]="Connected mirrored torso and limbs, smooth-shaded anatomy, shared painted atlas, removable tack."
scene["shading"]="Smooth body and organic face surfaces, with defined hooves, mane, tail and tack edges."
scene["animation_status"]="Static modeling study. No rig or animation."
bpy.ops.object.select_all(action="DESELECT")
for obj in body_collection.objects:
    if obj.type=="MESH": obj.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/"horse.blend"))


def export(name,with_tack):
    """Export a self-contained GLB with only anatomy and requested equipment."""
    bpy.ops.object.select_all(action="DESELECT")
    for collection in [body_collection]+([tack_collection] if with_tack else []):
        for obj in collection.objects:
            obj.select_set(True)
    temporary=ROOT/(".building-"+name)
    bpy.ops.export_scene.gltf(filepath=str(temporary),export_format="GLB",use_selection=True,
                              export_apply=True,export_texcoords=True,export_normals=True,
                              export_materials="EXPORT",export_animations=False,
                              export_yup=True,export_extras=True)
    temporary.replace(ROOT/name)


export("horse.glb",True)
export("horse-bare.glb",False)
depsgraph=bpy.context.evaluated_depsgraph_get()
objects=[]
for collection in (body_collection,tack_collection):
    for obj in collection.objects:
        if obj.type!="MESH": continue
        mesh=obj.evaluated_get(depsgraph).to_mesh()
        mesh.calc_loop_triangles()
        objects.append({"name":obj.name,"collection":collection.name,
                        "vertices":len(mesh.vertices),"triangles":len(mesh.loop_triangles),
                        "smooth_polygons":sum(p.use_smooth for p in mesh.polygons),
                        "live_mirror":any(m.type=="MIRROR" for m in obj.modifiers)})
        obj.evaluated_get(depsgraph).to_mesh_clear()
report={"format":1,"units":"meters","blender_forward":"-Y","static":True,
        "shading":"Smooth anatomy; defined hooves, mane, tail and tack edges.",
        "atlas":"../../textures/horse-atlas.png","objects":objects,
        "triangles":sum(o["triangles"] for o in objects),
        "bare_triangles":sum(o["triangles"] for o in objects if o["collection"]==body_collection.name)}
(SOURCE/"build-report.json").write_text(json.dumps(report,indent=2)+"\n")
print("HORSE BUILD",report["triangles"],"triangles; bare",report["bare_triangles"])
