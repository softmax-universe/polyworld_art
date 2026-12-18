"""Prepare freshly exported GotA/Chargen review models for standard glTF 2.0 viewers.

The runtime's raw GLBs contain display-referred palette colors and tightly
packed buffers flagged with byteStride 0. The converter changes JSON metadata
and leaves all geometry, skin weights, animation and face data byte-for-byte
intact. Always write to a separate folder to avoid double conversion.
Optional --a-hold prepends a static take for auto-playing viewers.
"""
import argparse
import json
import math
import struct
from pathlib import Path


def linear(c):
    return c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4


def multiply(a, b):
    x, y, z, w = a
    i, j, k, r = b
    q = [w*i + x*r + y*k - z*j, w*j + y*r + z*i - x*k,
         w*k + z*r + x*j - y*i, w*r - x*i - y*j - z*k]
    n = math.sqrt(sum(v*v for v in q))
    return [v/n for v in q]


def a_pose(model):
    """Rotate the initial pose only. All clips key both arms explicitly."""
    nodes = model['nodes']
    parents = {j: i for i, node in enumerate(nodes) for j in node.get('children', [])}
    def rotation(i):
        return nodes[i].get('rotation', [0, 0, 0, 1])
    for side, sign in [('Left', -1), ('Right', 1)]:
        arm, = [i for i, n in enumerate(nodes) if n.get('name') == side + 'Arm']
        assert all(any(c['target'] == {'node': arm, 'path': 'rotation'}
                       for c in animation['channels']) for animation in model['animations'])
        p = arm
        parent = [0, 0, 0, 1]
        while p in parents:
            p = parents[p]
            parent = multiply(rotation(p), parent)
        inverse = [-v for v in parent[:3]] + [parent[3]]
        angle = math.radians(35 * sign) / 2
        turn = [0, 0, math.sin(angle), math.cos(angle)]
        local = multiply(multiply(inverse, turn), parent)
        nodes[arm]['rotation'] = multiply(local, rotation(arm))


def hold_clip(m, chunk):
    """Prepend a still action without changing any existing animation data."""
    payload = bytearray(chunk[8:8 + m['buffers'][0]['byteLength']])
    def append(values, kind):
        payload.extend(b'\x00' * (-len(payload) % 4))
        data = struct.pack('<' + 'f' * len(values), *values)
        view = {'buffer': 0, 'byteOffset': len(payload), 'byteLength': len(data)}
        payload.extend(data)
        m['bufferViews'].append(view)
        a = {'bufferView': len(m['bufferViews']) - 1, 'componentType': 5126,
             'type': kind, 'count': 2}
        if kind == 'SCALAR':
            a.update(min=[0.0], max=[1.0])
        m['accessors'].append(a)
        return len(m['accessors']) - 1
    take = {'name': 'A_Pose', 'channels': [], 'samplers': []}
    times = append([0, 1], 'SCALAR')
    for channel in m['animations'][0]['channels']:
        target = channel['target']
        prop = target['path']
        keyframe = m['nodes'][target['node']][prop]
        out = append(keyframe * 2, 'VEC4' if prop == 'rotation' else 'VEC3')
        take['channels'].append({'target': target, 'sampler': len(take['samplers'])})
        take['samplers'].append({'input': times, 'output': out, 'interpolation': 'LINEAR'})
    m['animations'].insert(0, take)
    m['buffers'][0]['byteLength'] = len(payload)
    return struct.pack('<I4s', len(payload), b'BIN\0') + payload


def convert(src, dst, pose, hold):
    data = src.read_bytes()
    magic, version, size, header_size, kind = struct.unpack_from('<4sIII4s', data)
    assert magic == b'glTF' and version == 2 and size == len(data) and kind == b'JSON'
    first = 20 + header_size
    m = json.loads(data[20:first])
    chunk = memoryview(data)[first:]
    assert bytes(chunk[4:8]) == b'BIN\0'
    binary = chunk[8:]
    assert m['asset'].get('generator') != 'Polyworld Chargen review'
    m['asset']['generator'] = 'Polyworld Chargen review'
    views = m['bufferViews']
    for view in views:
        if view.get('byteStride') == 0:
            del view['byteStride']

    def bounds(index, expected):
        a = m['accessors'][index]
        assert a['componentType'] == 5126 and a['type'] == expected
        dim = {'SCALAR':1, 'VEC3':3}[expected]
        v = views[a['bufferView']]
        p = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = v.get('byteStride', 4 * dim)
        unpack = struct.Struct('<' + 'f' * dim).unpack_from
        points = [unpack(binary, p + stride * i) for i in range(a['count'])]
        a['min'] = [min(row) for row in zip(*points)]
        a['max'] = [max(row) for row in zip(*points)]

    def target(accessor, kind):
        view = views[m['accessors'][accessor]['bufferView']]
        view['target'] = kind

    for mesh in m['meshes']:
        for i, prim in enumerate(mesh['primitives']):
            attrs = prim['attributes']
            bounds(attrs['POSITION'], 'VEC3')
            for a in attrs.values():
                target(a, 34962)
            if 'indices' in prim:
                target(prim['indices'], 34963)
            if 'material' in prim:
                mat = m['materials'][prim['material']]
                if not mat.get('name'):
                    mat['name'] = mesh.get('name', 'Part') + (f' {i+1}' if i else '')
                if 'baseColorTexture' in mat.get('pbrMetallicRoughness', {}):
                    assert 'TEXCOORD_0' in attrs
    for anim in m['animations']:
        for sampler in anim['samplers']:
            bounds(sampler['input'], 'SCALAR')
    # Ink and brow masks already use sRGB PNGs. glTF multiplies those by a
    # linear baseColorFactor, so adjust the factor without touching the mask.
    for mat in m['materials']:
        factor = mat['pbrMetallicRoughness']['baseColorFactor']
        factor[:3] = [linear(c) for c in factor[:3]]

    # glTF ignores the parent transform for skinned nodes. Put each mesh
    # alongside the armature at scene level to preserve its exact joint pose.
    scene, = m['scenes']
    skinned = {i for i, n in enumerate(m['nodes']) if 'mesh' in n and 'skin' in n}
    animated = {ch['target']['node'] for a in m['animations'] for ch in a['channels']}
    assert skinned.isdisjoint(animated)
    for i, node in enumerate(m['nodes']):
        if i in skinned:
            if i not in scene['nodes']:
                scene['nodes'].append(i)
            if node.get('name') == 'Head':
                node['name'] = 'Head_Mesh'
        if 'children' in node:
            node['children'] = [c for c in node['children'] if c not in skinned]
            if not node['children']:
                del node['children']
    if pose or hold:
        a_pose(m)
    if hold:
        chunk = hold_clip(m, chunk)
    payload = json.dumps(m, separators=(',', ':'), allow_nan=False).encode('utf8')
    payload += b' ' * (-len(payload) % 4)
    header = struct.pack('<4sIII4s', b'glTF', 2, 20 + len(payload) + len(chunk), len(payload), b'JSON')
    dst.write_bytes(header + payload + chunk)
    print(dst, len(m['meshes']), 'meshes,', len(m['animations']), 'clips')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--a-pose', action='store_true')
    parser.add_argument('--a-hold', action='store_true')
    args = parser.parse_args()
    assert args.source.resolve() != args.output.resolve()
    args.output.mkdir(exist_ok=True, parents=True)
    files = sorted(args.source.glob('*.glb'))
    assert files
    for file in files:
        convert(file, args.output / file.name, args.a_pose, args.a_hold)


if __name__ == '__main__':
    main()
