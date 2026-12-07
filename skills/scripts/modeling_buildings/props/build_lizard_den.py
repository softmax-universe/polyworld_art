"""Build the approved round LvD Lizard Den with a separate creature space."""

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
parser.add_argument('--work', type=Path, default=ART / 'tmp/lizard-den-roof-20261204')
parser.add_argument('--skip-render', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
WORK = args.work.resolve()
WORK.mkdir(parents=True, exist_ok=True)
(WORK / 'renders').mkdir(exist_ok=True)
ATLAS = ART / 'terrain/lvd_buildings/textures/buildings-atlas.png'
SOIL = ART / 'terrain/tiles/dirt-road-1.rgb.png'
SOURCE = ART / 'terrain/lvd_buildings/source/lizard_den'
CONCEPT = SOURCE / 'concept.png'
if not CONCEPT.exists():
    CONCEPT = ART.parent / 'polyworld/output/lvd-lizard-den-concept-20261204/lizard-den-concept-v2.png'
SUPPLEMENTAL = SOURCE / 'modeling-reference.png'
if not SUPPLEMENTAL.exists():
    SUPPLEMENTAL = WORK / 'modeling-reference.png'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
parts = bpy.data.collections.new('Lizard Den - editable structure, no creature')
references = bpy.data.collections.new('Approved references - not exported')
scene.collection.children.link(parts)
scene.collection.children.link(references)
atlas = bpy.data.images.load(str(ATLAS))
atlas.pack()
soil_image = bpy.data.images.load(str(SOIL))
soil_image.pack()


def material(name, tint=(1, 1, 1, 1), image=atlas):
    """Use the original albedo trim, vertex shade and a recorded export tint."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .90
    shader.inputs['Metallic'].default_value = 0
    shader.inputs['Specular IOR Level'].default_value = .10
    tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image = image
    color = mat.node_tree.nodes.new('ShaderNodeVertexColor')
    color.layer_name = 'Color'
    mul = mat.node_tree.nodes.new('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1
    mat.node_tree.links.new(tex.outputs['Color'], mul.inputs[1])
    mat.node_tree.links.new(color.outputs['Color'], mul.inputs[2])
    tint_node = mat.node_tree.nodes.new('ShaderNodeMixRGB')
    tint_node.blend_type = 'MULTIPLY'
    tint_node.inputs[0].default_value = 1
    tint_node.inputs[2].default_value = tint
    mat.node_tree.links.new(mul.outputs[0], tint_node.inputs[1])
    mat.node_tree.links.new(tint_node.outputs[0], shader.inputs['Base Color'])
    mat['export_base_color_factor'] = list(tint)
    return mat


wood = material('Lizard Den shared painted timber', (1, .96, .88, 1))
roof = material('Lizard Den team roof shingles')
cloth = material('Lizard Den plain faction cloth')
mud = material('Lizard Den trampled mud', (.75, .68, .58, 1), soil_image)
grass = material('Lizard Den sparse vegetation', (.78, .82, .58, 1))
rope = material('Lizard Den hemp rope', (.61, .44, .23, 1))
iron = material('Lizard Den dull iron', (.37, .35, .32, 1))
feed = material('Lizard Den feed kernels', (.50, .31, .10, 1))
water = material('Lizard Den muddy puddle', (.24, .27, .25, 1))


def patch(kind, u, v):
    """Keep each UV safely inside its shared atlas strip."""
    if kind == 'wood':
        return ((1 + .41 + .11 * u) / 4, (2 + .035 + .93 * v) / 4)
    if kind == 'roof':
        return ((.008 + .984 * u) / 4, (2 + .008 + .984 * v) / 4)
    if kind == 'cloth':
        return ((1 + .04 + .26 * u) / 4, (1 + .85 + .13 * v) / 4)
    if kind == 'mud':
        return ((1 + .035 + .93 * u) / 4, (.035 + .93 * v) / 4)
    if kind == 'grass':
        return ((2 + .31 + .16 * u) / 4, (1 + .27 + .15 * v) / 4)
    return (.420, .925)


def mesh_object(name, vertices, faces, mat=wood, kind='wood', category='structure', grain=(0, 0, 1), shade=1):
    """Build a named outward-facing surface with trim UVs and corner colors."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    parts.objects.link(obj)
    mesh.materials.append(mat)
    uv = mesh.uv_layers.new(name='Shared LvD trim UV')
    color = mesh.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='CORNER')
    along = Vector(grain).normalized()
    for poly in mesh.polygons:
        pts = [mesh.vertices[i].co for i in poly.vertices]
        axis = along
        values = [p.dot(axis) for p in pts]
        side = poly.normal.cross(axis)
        if side.length < .001 or max(values) - min(values) < .00001:
            normal_axis = max(range(3), key=lambda i: abs(poly.normal[i]))
            axes = [i for i in range(3) if i != normal_axis]
            side = Vector(tuple(1 if i == axes[0] else 0 for i in range(3)))
            axis = Vector(tuple(1 if i == axes[1] else 0 for i in range(3)))
            values = [p.dot(axis) for p in pts]
        else:
            side.normalize()
        cross = [p.dot(side) for p in pts]
        lo, hi, left, right = min(values), max(values), min(cross), max(cross)
        for li, value, across in zip(poly.loop_indices, values, cross):
            u = (across - left) / max(right - left, 1e-6)
            v = (value - lo) / max(hi - lo, 1e-6)
            if kind == 'wood' and abs(poly.normal.dot(along)) > .95:
                uv.data[li].uv = ((1 + .43 + .06 * u) / 4, (2 + .51 + .07 * v) / 4)
            else:
                uv.data[li].uv = patch(kind, u, v)
            color.data[li].color = (shade, shade, shade, 1)
    obj['stage'] = category
    obj['atlas_region'] = kind
    return obj


def mirror(obj, axis=0):
    """Retain a real half mesh with a live reflection modifier in the source."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    normal = [0, 0, 0]
    normal[axis] = 1
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                          dist=.00001, plane_co=(0, 0, 0), plane_no=normal,
                          clear_inner=True, clear_outer=False)
    for face in list(bm.faces):
        if all(abs(v.co[axis]) < .00002 for v in face.verts):
            bm.faces.remove(face)
    bm.to_mesh(obj.data)
    bm.free()
    mod = obj.modifiers.new('Live paired construction', 'MIRROR')
    mod.use_axis = tuple(i == axis for i in range(3))
    mod.use_clip = True
    mod.use_mirror_merge = True
    mod.merge_threshold = .0001
    return obj


def beam(name, start, end, width, depth=None, category='structure', mat=wood, kind='wood', bevel=.025, cap_taper=1, lean=(0, 0), shade=1):
    """Extrude a chamfered timber section with a shaped, slanted top."""
    a, b = Vector(start), Vector(end)
    axis = (b - a).normalized()
    guide = Vector((1, 0, 0)) if abs(axis.x) < .95 else Vector((0, 1, 0))
    u = (guide - axis * guide.dot(axis)).normalized()
    v = axis.cross(u).normalized()
    depth = depth or width
    wx, wy = width / 2, depth / 2
    bevel = min(bevel, wx * .30, wy * .30)
    ring = [(-wx + bevel, -wy), (wx - bevel, -wy), (wx, -wy + bevel), (wx, wy - bevel),
            (wx - bevel, wy), (-wx + bevel, wy), (-wx, wy - bevel), (-wx, -wy + bevel)]
    vertices = []
    for i, p in enumerate([a, b]):
        taper = 1 if i == 0 else cap_taper
        for x, y in ring:
            q = p + u * x * taper + v * y * taper
            if i:
                q += axis * (x * lean[0] + y * lean[1])
            vertices.append(tuple(q))
    faces = [tuple(range(7, -1, -1)), tuple(range(8, 16))]
    for j in range(8):
        k = (j + 1) % 8
        faces.append((j, k, k + 8, j + 8))
    return mesh_object(name, vertices, faces, mat, kind, category, axis, shade)


def tube(name, points, radius=.025, sides=5):
    """Sweep a short faceted hemp cord with explicit end caps."""
    pts = [Vector(p) for p in points]
    vertices, faces = [], []
    previous = None
    for i, p in enumerate(pts):
        axis = (pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]).normalized()
        guide = Vector((0, 0, 1)) if abs(axis.z) < .95 else Vector((1, 0, 0))
        u = (guide - axis * guide.dot(axis)).normalized() if previous is None else (previous - axis * previous.dot(axis)).normalized()
        v = axis.cross(u).normalized()
        previous = u
        for j in range(sides):
            angle = math.tau * j / sides
            vertices.append(tuple(p + radius * (math.cos(angle) * u + math.sin(angle) * v)))
    for i in range(len(pts) - 1):
        for j in range(sides):
            k = (j + 1) % sides
            faces.append((i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j))
    faces += [tuple(range(sides - 1, -1, -1)), tuple((len(pts) - 1) * sides + j for j in range(sides))]
    return mesh_object(name, vertices, faces, rope, 'flat', 'detail')


def bolt(name, center, axis='Y', radius=.04):
    """Make a short hexagonal forged bolt with a capped face."""
    c = Vector(center)
    a = Vector((0, 1, 0)) if axis == 'Y' else Vector((0, 0, 1))
    u = Vector((1, 0, 0))
    v = a.cross(u)
    verts = [tuple(c + a * t + radius * (math.cos(j * math.tau / 6) * u + math.sin(j * math.tau / 6) * v)) for t in [-.012, .012] for j in range(6)]
    faces = [tuple(range(5, -1, -1)), tuple(range(6, 12))]
    faces += [(j, (j + 1) % 6, (j + 1) % 6 + 6, j + 6) for j in range(6)]
    return mesh_object(name, verts, faces, iron, 'flat', 'detail')


# The ground cover is a shallow irregular surface, not a raised plinth.
rng = random.Random(20261204)
count = 40
boundary = []
for i in range(count):
    angle = math.tau * i / count
    factor = rng.uniform(.985, 1.015)
    boundary.append((2.73 * math.cos(angle) * factor, 1.85 * math.sin(angle) * factor))
vertices = [(0, 0, .025)]
for ring in [.34, .68, 1]:
    for x, y in boundary:
        z = 0 if ring == 1 else rng.uniform(.014, .025)
        vertices.append((x * ring, y * ring, z))
faces = []
for i in range(count):
    j = (i + 1) % count
    faces.append((0, i + 1, j + 1))
for r in range(2):
    for i in range(count):
        j = (i + 1) % count
        faces.append((1 + r * count + i, 1 + (r + 1) * count + i, 1 + (r + 1) * count + j, 1 + r * count + j))
ground = mesh_object('Ground-flush irregular mud', vertices, faces, mud, 'mud', 'ground', (0, 1, 0))
for poly in ground.data.polygons:
    poly.use_smooth = True
    for li in poly.loop_indices:
        p = ground.data.vertices[ground.data.loops[li].vertex_index].co
        # The existing broad terrain tile reads as trampled earth without furrows.
        ground.data.uv_layers.active.data[li].uv = (.5 + p.x / 5.6, .5 + p.y / 3.8)
        shade = .86 + .055 * math.sin(p.x * 1.4) + .045 * math.cos(p.y * 1.8) + .035 * math.sin((p.x + p.y) * 2.3)
        ground.data.color_attributes['Color'].data[li].color = (shade, shade, shade, 1)
ground.data.normals_split_custom_set_from_vertices([(0, 0, 1)] * len(ground.data.vertices))

# Low, slightly irregular fence facets wrap around an open central walking area.
points = [(-.73, -1.61), (.73, -1.61), (1.67, -1.26), (2.30, -.64), (2.47, .10),
          (2.10, .96), (1.23, 1.45), (.04, 1.64), (-1.18, 1.45), (-2.10, .94),
          (-2.47, .08), (-2.10, -.88), (-1.60, -1.29)]
post_objects = []
for i, (x, y) in enumerate(points):
    if i == 8:
        continue
    tall = i in [0, 1]
    height = 1.62 if tall else .92 + rng.uniform(-.035, .05)
    width = .25 if tall else .21 + rng.uniform(-.015, .02)
    p = beam(f'Fence post {i + 1:02}', (x, y, 0), (x + rng.uniform(-.015, .015), y, height),
             width, category='structure', cap_taper=.94, lean=(.05, -.04), shade=rng.uniform(.92, 1))
    post_objects.append(p)
    beam(f'Construction post footing {i + 1:02}', (x, y, 0), (x, y, .12), width * 1.04, category='footing')
for i, a in enumerate(points):
    j = (i + 1) % len(points)
    if i in [0, 7, 8]:
        continue
    b = points[j]
    for row, z in enumerate([.32, .73]):
        beam(f'Fence facet {i + 1:02} rail {row + 1}', (*a, z), (*b, z + rng.uniform(-.018, .018)), .145, .12, shade=rng.uniform(.92, 1))
for label, a, b in [('rear hut join', points[7], (-.44, 1.48)), ('left hut join', (-1.70, 1.48), points[9])]:
    for row, z in enumerate([.32, .73]):
        beam(f'{label} rail {row + 1}', (*a, z), (*b, z), .145, .12)

# A real framed gate has open air above its leaf and below its overhead lintel.
beam('Gate overhead lintel', (-.88, -1.61, 1.57), (.88, -1.61, 1.57), .19, .18)
for i, x in enumerate([-.52, -.26, 0, .26, .52]):
    beam(f'Gate leaf plank {i + 1}', (x, -1.615, .11), (x, -1.615, .82), .235, .075,
         category='fittings', bevel=.012, lean=(.04, 0), shade=.95 + .01 * (i % 3))
for row, z in enumerate([.20, .75]):
    beam(f'Gate horizontal brace {row + 1}', (-.63, -1.682, z), (.63, -1.682, z), .13, .08, category='fittings', bevel=.014)
beam('Gate diagonal brace', (-.59, -1.735, .24), (.59, -1.735, .72), .12, .055, category='fittings', bevel=.014)
for z in [.23, .70]:
    hinge = beam(f'Gate hinge {z}', (-.78, -1.725, z), (-.56, -1.725, z), .055, .04,
                 category='fittings', mat=iron, kind='flat', bevel=.005)
for x in [-.57, .57]:
    for z in [.20, .75]:
        bolt(f'Gate bolt {x} {z}', (x, -1.79, z))
# Mirror the structurally paired short feet for editable gate symmetry.
feet = beam('Gate paired bottom protectors', (-.65, -1.63, .07), (.65, -1.63, .07), .12, .13, category='fittings', bevel=.012)
mirror(feet)

# The hut uses connected three-sided wall shells with an entirely open front.
HX0, HX1, HY0, HY1 = -1.72, -.42, .26, 1.47
HFRONT, HBACK = 1.10, 1.42

def wall_panel(name, outer, inner, category='hut'):
    """Connect the outside and inside faces with proper edge returns."""
    verts = outer + inner
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return mesh_object(name, verts, faces, category=category)

wall_panel('Hut left wall shell', [(HX0, HY0, .02), (HX0, HY1, .02), (HX0, HY1, HBACK), (HX0, HY0, HFRONT)],
           [(HX0 + .085, HY0, .02), (HX0 + .085, HY1, .02), (HX0 + .085, HY1, HBACK), (HX0 + .085, HY0, HFRONT)])
wall_panel('Hut right wall shell', [(HX1, HY1, .02), (HX1, HY0, .02), (HX1, HY0, HFRONT), (HX1, HY1, HBACK)],
           [(HX1 - .085, HY1, .02), (HX1 - .085, HY0, .02), (HX1 - .085, HY0, HFRONT), (HX1 - .085, HY1, HBACK)])
wall_panel('Hut rear wall shell', [(HX0, HY1, .02), (HX1, HY1, .02), (HX1, HY1, HBACK), (HX0, HY1, HBACK)],
           [(HX0, HY1 - .085, .02), (HX1, HY1 - .085, .02), (HX1, HY1 - .085, HBACK), (HX0, HY1 - .085, HBACK)])
for i, x in enumerate([HX0 + .035, HX1 - .035]):
    beam(f'Hut entrance upright {i + 1}', (x, HY0, 0), (x, HY0, HFRONT + .05), .15, category='hut')
    beam(f'Hut angled doorway bracket {i + 1}', (x, HY0 - .06, HFRONT - .30), (x + (.23 if i == 0 else -.23), HY0 - .06, HFRONT - .035), .09, .075, category='roof', bevel=.012)
beam('Hut entrance header', (HX0 - .06, HY0, HFRONT + .015), (HX1 + .06, HY0, HFRONT + .015), .15, .14, category='roof')
beam('Hut roof rear support', (HX0 - .06, HY1, HBACK + .015), (HX1 + .06, HY1, HBACK + .015), .15, .14, category='roof')
roof_count = 7
left, right = HX0 - .13, HX1 + .13
for i in range(roof_count):
    x = left + (right - left) * (i + .5) / roof_count
    front_y, rear_y = HY0 - .16 + rng.uniform(-.025, .025), HY1 + .13 + rng.uniform(-.02, .02)
    slope = (HBACK - HFRONT) / (HY1 - HY0)
    front_z = HFRONT + .10 + (front_y - HY0) * slope
    rear_z = HFRONT + .10 + (rear_y - HY0) * slope
    board = beam(f'Hut hand-cut roof board {i + 1}', (x, front_y, front_z), (x, rear_y, rear_z),
         (right - left) / roof_count - .008, .085, category='roof', bevel=.015,
         shade=.92 + .02 * (i % 4))
    board.data.materials.append(roof)
    board['atlas_region'] = 'Timber undersides and edges; team roof upper surface'
    for polygon in board.data.polygons:
        if polygon.normal.z <= .5:
            continue
        polygon.material_index = 1
        for loop_index in polygon.loop_indices:
            point = board.data.vertices[board.data.loops[loop_index].vertex_index].co
            u = (point.x - left) / (right - left)
            v = (point.y - (HY0 - .20)) / (HY1 + .17 - (HY0 - .20))
            board.data.uv_layers.active.data[loop_index].uv = patch('roof', u, v)
for x in [HX0 + .16, HX1 - .16]:
    for y in [HY0 + .14, HY1 - .06]:
        z = HFRONT + .10 + (y - HY0) * (HBACK - HFRONT) / (HY1 - HY0) + .055
        bolt(f'Roof fastener {x} {y}', (x, y, z), 'Z', .033)

# A shallow, genuinely hollow feed trough has an open rim, floor and four feet.
tcx, tcy, tangle = 1.83, .38, -.26

def trough_point(x, y, z):
    """Rotate trough-local coordinates to lie along the right fence."""
    return (tcx + math.cos(tangle) * x - math.sin(tangle) * y,
            tcy + math.sin(tangle) * x + math.cos(tangle) * y, z)

rings = [(.22, .64, .17), (.28, .69, .46), (.215, .625, .46), (.16, .57, .235)]
vertices = []
for w, d, z in rings:
    for x, y in [(-w, -d), (w, -d), (w, d), (-w, d)]:
        vertices.append(trough_point(x, y, z))
faces = [(3, 2, 1, 0), (12, 13, 14, 15)]
for r in range(3):
    for j in range(4):
        k = (j + 1) % 4
        faces.append((r * 4 + j, r * 4 + k, (r + 1) * 4 + k, (r + 1) * 4 + j))
mesh_object('Open feed trough shell', vertices, faces, category='fittings', grain=(math.sin(tangle), math.cos(tangle), 0))
for x in [-.15, .15]:
    for y in [-.48, .48]:
        beam(f'Trough foot {x} {y}', trough_point(x, y, .02), trough_point(x, y, .20), .095, category='fittings', bevel=.01)
for y in [-.66, .66]:
    for x in [-.20, .20]:
        bolt(f'Trough rim fastener {x} {y}', trough_point(x, y, .44), 'Z', .027)
# A low connected feed bed fills only the bottom, leaving the hollow rim clear.
mesh_object('Feed bed', [trough_point(x, y, z) for x, y, z in [(-.16, -.56, .255), (.16, -.56, .255), (.16, .56, .255), (-.16, .56, .255), (0, 0, .31)]],
            [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], feed, 'flat', 'detail', shade=.68)
for i in range(22):
    x, y = rng.uniform(-.13, .13), rng.uniform(-.53, .53)
    z = .29 + rng.uniform(-.012, .035)
    radius = rng.uniform(.038, .058)
    verts = [trough_point(x + radius * math.cos(j * math.tau / 5), y + radius * math.sin(j * math.tau / 5), z) for j in range(5)]
    verts += [trough_point(x, y, z + radius * .75), trough_point(x, y, z - radius * .60)]
    faces = [(j, (j + 1) % 5, 5) for j in range(5)] + [((j + 1) % 5, j, 6) for j in range(5)]
    mesh_object(f'Feed kernel {i + 1}', verts, faces, feed, 'flat', 'detail', shade=rng.uniform(.82, 1))

# The plain cloth folds over a rear rail, staying separate for team coloring.
a, b = Vector((*points[6], .73)), Vector((*points[7], .73))
axis = (b - a).normalized()
center = a.lerp(b, .47)
normal = Vector((-axis.y, axis.x, 0))
if normal.y > 0:
    normal = -normal
verts = []
rows, cols = 9, 9
drape = [(.105, -.21), (.105, -.06), (.105, .07), (.075, .105),
         (0, .11), (-.075, .105), (-.105, .07), (-.105, -.15), (-.105, -.47)]
for r, (across, height) in enumerate(drape):
    for j in range(cols):
        u = j / (cols - 1)
        p = center + axis * ((u - .5) * .72)
        p += normal * (across + .009 * math.sin(u * math.tau * 3))
        p.z += height
        verts.append(tuple(p))

faces = []
for r in range(rows - 1):
    for j in range(cols - 1):
        k = r * cols + j
        faces.append((k, k + 1, k + 1 + cols, k + cols))
banner = mesh_object('Draped plain team cloth', verts, faces, cloth, 'cloth', 'cloth')
for li, loop in enumerate(banner.data.loops):
    r, j = divmod(loop.vertex_index, cols)
    banner.data.uv_layers.active.data[li].uv = patch('cloth', j / (cols - 1), 1 - r / (rows - 1))
for poly in banner.data.polygons:
    poly.use_smooth = True
solidify = banner.modifiers.new('Thin double-sided cloth', 'SOLIDIFY')
solidify.thickness = .008
solidify.offset = 0

# Sparse cords and grass tie components to the muddy, ground-level footprint.
for index in [2, 5, 7, 10, 12]:
    x, y = points[index]
    angle = math.atan2(y / 1.64, x / 2.47)
    tangent = Vector((-math.sin(angle), math.cos(angle), 0))
    radial = Vector((math.cos(angle), math.sin(angle), 0))
    cord = []
    for turn in range(2):
        for j in range(9):
            t = math.tau * j / 8
            p = Vector((x, y, .72)) + tangent * (.07 * turn - .035) + radial * (math.cos(t) * .135) + Vector((0, 0, math.sin(t) * .13))
            cord.append(tuple(p))
    tube(f'Hemp rail binding {index}', cord, .019)

puddle_center = (.80, .21)
verts = [(puddle_center[0], puddle_center[1], .030)]
for i in range(15):
    a = math.tau * i / 15
    r = 1 + .12 * math.sin(a * 3) + .10 * math.cos(a * 5)
    verts.append((puddle_center[0] + .43 * math.cos(a) * r, puddle_center[1] + .23 * math.sin(a) * r, .029))
mesh_object('Shallow muddy puddle', verts, [(0, i + 1, (i + 1) % 15 + 1) for i in range(15)], water, 'flat', 'detail', shade=.76)
# Two restrained angular reflections help the flat puddle read as water.
for i, outline in enumerate([[(.61, .20), (.73, .22), (.88, .20), (.70, .18)],
                             [(.88, .30), (.97, .315), (1.05, .29), (.95, .295)]]):
    mesh_object(f'Muddy water reflection {i + 1}', [(x, y, .0315) for x, y in outline],
                [(0, 1, 2, 3)], water, 'flat', 'detail', shade=1)
for i, (x, y) in enumerate([(.18, -.63), (.34, -.43), (.47, -.21)]):
    for toe in range(3):
        angle = .4 + toe * .75
        direction = Vector((math.cos(angle), math.sin(angle)))
        cross = Vector((-direction.y, direction.x))
        p = Vector((x, y)) + cross * (toe - 1) * .035
        pts = [tuple(p - cross * .018), tuple(p + cross * .018), tuple(p + direction * .115)]
        mesh_object(f'Three-toed mud track {i + 1} toe {toe + 1}', [(a, b, .029) for a, b in pts], [(0, 1, 2)], mud, 'mud', 'detail', shade=.62)
for i in range(26):
    angle = i * math.tau / 26 + rng.uniform(-.05, .05)
    x, y = 2.68 * math.cos(angle), 1.83 * math.sin(angle)
    verts, faces = [], []
    for blade in range(3):
        a = angle + blade * 1.7
        w = rng.uniform(.025, .043)
        dx, dy = math.cos(a) * w, math.sin(a) * w
        k = len(verts)
        verts += [(x - dx, y - dy, 0), (x + dx, y + dy, 0),
                  (x + math.cos(a + .7) * .08, y + math.sin(a + .7) * .08, rng.uniform(.10, .18))]
        faces.append((k, k + 1, k + 2))
    mesh_object(f'Sparse ground grass {i + 1:02}', verts, faces, grass, 'grass', 'detail')

for name, path, location in [('Approved Lizard Den concept v2', CONCEPT, (0, 3.6, 1.4)),
                              ('Supplemental modeling sheet', SUPPLEMENTAL, (6.2, 3.6, 1.4))]:
    if path.exists():
        ref = bpy.data.objects.new(name, None)
        references.objects.link(ref)
        ref.empty_display_type = 'IMAGE'
        ref.data = bpy.data.images.load(str(path))
        ref.data.pack()
        ref.empty_display_size = 5.5
        ref.location = location
        ref.rotation_euler = (math.pi / 2, 0, 0)
        ref.hide_render = True
references.hide_viewport = True
scene['asset'] = 'Lizard Den'
scene['front'] = 'Blender -Y / glTF +Z'
scene['creature'] = 'Existing lizard stays separate; no creature mesh is exported.'
scene['footprint'] = '3x2 game tiles at BuildingScale 0.5'
scene['ground'] = 'Shallow cover0..0.025; no raised platform'


def export_asset(name, categories):
    """Evaluate editable modifiers on copies into one ground-centered mesh."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    copies = []
    for obj in list(parts.objects):
        if obj.type != 'MESH' or obj.get('stage') not in categories:
            continue
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), depsgraph=depsgraph)
        copy = bpy.data.objects.new(obj.name + ' export', mesh)
        scene.collection.objects.link(copy)
        copy.matrix_world = obj.matrix_world.copy()
        copies.append(copy)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in copies:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    merged = bpy.context.object
    merged.name = name
    scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    merged.data.calc_loop_triangles()
    pts = [merged.matrix_world @ v.co for v in merged.data.vertices]
    coords = [(p.x, p.z, -p.y) for p in pts]
    low = [min(p[i] for p in coords) for i in range(3)]
    high = [max(p[i] for p in coords) for i in range(3)]
    report = {'triangles': len(merged.data.loop_triangles), 'vertices': len(merged.data.vertices),
              'dimensions_blender': list(merged.dimensions), 'dimensions_gltf': [high[i] - low[i] for i in range(3)],
              'bounds_gltf': {'min': low, 'max': high}, 'nodes': 1, 'meshes': 1, 'origin': list(merged.location),
              'materials': [m.name for m in merged.data.materials], 'texture_images': [str(ATLAS.relative_to(ART)), str(SOIL.relative_to(ART))],
              'source_modifier_count': sum(len(o.modifiers) for o in parts.objects if o.type == 'MESH' and o.get('stage') in categories)}
    path = WORK / (name + '.glb')
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True,
        export_apply=True, export_yup=True, export_materials='EXPORT', export_animations=False,
        export_cameras=False, export_lights=False, export_vertex_color='ACTIVE', export_all_vertex_colors=True)
    raw = path.read_bytes()
    n = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20 + n])
    for sampler in doc.get('samplers', []):
        sampler.update({'minFilter': 9729, 'magFilter': 9729, 'wrapS': 33071, 'wrapT': 33071})
    for entry in doc.get('materials', []):
        source = bpy.data.materials.get(entry.get('name', ''))
        if source and 'export_base_color_factor' in source:
            entry.setdefault('pbrMetallicRoughness', {})['baseColorFactor'] = list(source['export_base_color_factor'])
    data = json.dumps(doc, separators=(',', ':')).encode()
    data += b' ' * (-len(data) % 4)
    rest = raw[20 + n:]
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, 20 + len(data) + len(rest)) + struct.pack('<I4s', len(data), b'JSON') + data + rest)
    bpy.data.objects.remove(merged, do_unlink=True)
    return report


bpy.context.view_layer.update()
reports = {
    'finished': export_asset('lizard-den', {'ground', 'structure', 'hut', 'roof', 'fittings', 'cloth', 'detail'}),
    'foundation': export_asset('lizard-den-foundation', {'ground', 'footing'}),
    'standing': export_asset('lizard-den-standing', {'ground', 'structure', 'hut'})
}
reports['layout'] = {'front': 'Blender -Y / glTF +Z', 'intended_footprint_tiles': [3, 2], 'recommended_game_scale': .5,
    'baby_lizard_scale': .25, 'baby_lizard_animated_bounds_blender': [.57, 1.33, .46],
    'gate_clear_width': 1.20, 'gate_header_bottom': 1.475, 'hut_interior_blender': {'min': [-1.635, .26, .025], 'max': [-.505, 1.385, 1.05]},
    'roaming_ellipse_blender': {'center': [0, -.12], 'radii': [1.65, 1.00]},
    'static_obstacles_blender': [{'name': 'Hut', 'min': [HX0, HY0], 'max': [HX1, HY1]}, {'name': 'Trough', 'center': [tcx, tcy], 'half_extents': [.30, .72], 'rotation': tangle}],
    'ground_height': [0, .025], 'lizard_included': False}
(WORK / 'build-report.json').write_text(json.dumps(reports, indent=2) + '\n')
# Footing meshes belong only to the foundation stage, not the finished source view.
for obj in parts.objects:
    if obj.get('stage') == 'footing':
        obj.hide_render = True
        obj.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(WORK / 'lizard-den.blend'))
print('LIZARD_DEN_EXPORTS_READY', json.dumps(reports))
if args.skip_render:
    raise SystemExit(0)


def aim(obj, target):
    """Point the orthographic camera toward a chosen asset center."""
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


stage = bpy.data.collections.new('Review stage - not exported')
scene.collection.children.link(stage)

def stage_object(obj):
    """Keep camera, light and neutral floor out of authored asset collections."""
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    stage.objects.link(obj)
    return obj

floor_mat = bpy.data.materials.new('Review neutral floor')
floor_mat.diffuse_color = (.54, .52, .48, 1)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.01))
floor = stage_object(bpy.context.object)
floor.data.materials.append(floor_mat)
for name, location, energy, size in [('Key', (-4, -6, 8), 1000, 5), ('Fill', (4, 2, 6), 600, 5)]:
    bpy.ops.object.light_add(type='AREA', location=location)
    light = stage_object(bpy.context.object)
    light.name = name
    light.data.energy = energy
    light.data.shape = 'DISK'
    light.data.size = size
    aim(light, (0, 0, .5))
bpy.ops.object.camera_add(location=(6, -8, 6))
camera = stage_object(bpy.context.object)
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 6.3
scene.camera = camera
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x = 1000
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world = bpy.data.worlds.new('Review daylight')
scene.world.color = (.34, .34, .34)
scene.view_settings.view_transform = 'Standard'
for name, loc, target in [('hero', (6, -8, 6.6), (0, 0, .55)), ('front', (0, -10, .9), (0, 0, .9)),
                         ('right', (10, 0, .9), (0, 0, .9)), ('rear', (0, 10, .9), (0, 0, .9)),
                         ('top', (0, 0, 10), (0, 0, 0)), ('rear-three-quarter', (-6, 8, 6), (0, 0, .55))]:
    camera.location = loc
    aim(camera, target)
    scene.render.filepath = str(WORK / 'renders' / (name + '.png'))
    bpy.ops.render.render(write_still=True)
print('LIZARD_DEN_BUILD_COMPLETE')
