"""Fit two existing face cutouts to the smith's unusually wide expression."""
import json
import math
import struct

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import glbs
from verify_gota import values


def expressions(ctx):
    """Keep the original sprites, UVs and weights. Project onto the faceted head."""
    head = bpy.data.objects['Head'].data
    surface = BVHTree.FromPolygons([v.co for v in head.vertices],
                                   [list(f.vertices) for f in head.polygons])
    def project(x, y, z, brow):
        if brow:
            x -= .035 * max(-1, min(1, x / .095))
            x *= 1.31 + .30 * (z - 2.49) / .13
            # Roll the padded ends onto the temples without leaving the face.
            if abs(x) > .433:
                x = math.copysign(.433 + .048 * math.tanh((abs(x) - .433) / .048), x)
            z = (z - 2.555) * 1.33 + 2.443
        else:
            x = x * 1.96
            z = (z - 2.0818) * 1.19 + 2.095 + .050 * (x / .306) ** 2
        hit, normal, _, _ = surface.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))
        assert hit, (x, z)
        return (x, hit.y - (.017 if brow else .011), z), normal

    for slot, path, title in [('Mouth', 'mouths/11_toothy_grin', 'Iron Guardian grin'),
                              ('Brow', 'eyebrows/08_stern', 'Iron Guardian stern')]:
        side = json.loads((ctx.library / (path + '.json')).read_text())
        name = slot + '_IronGuardian'
        folder = path.split('/')[0]
        identity = folder + '/gota_iron_guardian_' + slot.lower()
        source = bpy.data.objects[side['nodes'][0]]
        obj = source.copy()
        obj.data = source.data.copy()
        obj.name = name
        ctx.collection.objects.link(obj)
        for vertex in obj.data.vertices:
            vertex.co = project(*vertex.co, slot == 'Brow')[0]
        obj.data.update()

        doc, original = glbs.read(ctx.library / (path + '.glb'))
        data = bytearray(original)
        mesh = doc['meshes'][0]
        mesh['name'] = name
        next(n for n in doc['nodes'] if 'mesh' in n)['name'] = name
        doc['materials'][0]['name'] = 'Face texture / ' + name
        attrs = mesh['primitives'][0]['attributes']
        points, normals = [], []
        for x, z, inverse_y in values(doc, original, attrs['POSITION']):
            p, n = project(x, -inverse_y, z, slot == 'Brow')
            points.append((p[0], p[2], -p[1]))
            normals.append((n.x, n.z, -n.y))
        for key, rows in [('POSITION', points), ('NORMAL', normals)]:
            accessor = doc['accessors'][attrs[key]]
            view = doc['bufferViews'][accessor['bufferView']]
            assert view.get('byteStride', 12) == 12
            start = view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
            for index, row in enumerate(rows):
                struct.pack_into('<3f', data, start + 12 * index, *row)
            if key == 'POSITION':
                accessor['min'] = list(map(min, zip(*rows)))
                accessor['max'] = list(map(max, zip(*rows)))
        glbs.write(ctx.library / (identity + '.glb'), doc, bytes(data))
        side.update(name=title, id=identity, nodes=[name], files=[identity + '.glb'])
        (ctx.library / (identity + '.json')).write_text(json.dumps(side, indent=2) + '\n')
