"""Verify glTF 2.0 runtime compatibility and size budgets for tracked .glb assets."""

import io
import json
import struct
import sys
from pathlib import Path

try:
  from PIL import Image
except ImportError:
  Image = None

Root = Path(__file__).resolve().parents[1]

StaticByteBudget = 350 * 1024
RiggedByteBudget = 1536 * 1024
LvdBuildingTriBudget = 4500
ActiveLvdMaxImageDim = 512

DisallowedExtensions = {
  'KHR_mesh_quantization',
  'EXT_meshopt_compression',
  'KHR_draco_mesh_compression',
}

ActiveLvdEmbeddedTextureAssets = {
  'vehicles/catapult-game.glb',
  'characters/mounts/lizard-rider.glb',
  'characters/mounts/horseman-lancer.glb',
}

# Existing legacy, intermediate, or reference .glb files locked at their current byte sizes
# so they cannot grow while all new and optimized gameplay assets stay within budget.
GrandfatheredByteCeilings = {
  'animations/quaternius/universal_standard/Unreal-Godot/UAL1_Standard.glb': 7618436,
  'animations/quaternius/universal_standard/Unreal-Godot/UAL1_Standard_RM.glb': 7620504,
  'characters/mounts/horse-animated.glb': 2569028,
  'characters/mounts/horse-bare-animated.glb': 2366132,
  'characters/mounts/horse-bare.glb': 2168048,
  'characters/mounts/horse.glb': 2298452,
  'characters/mounts/horseman-animated.glb': 3636040,
  'characters/mounts/lizard-animated.glb': 2275328,
  'characters/mounts/lizard-bare-animated.glb': 2159796,
  'characters/mounts/lizard-bare.glb': 2081628,
  'characters/mounts/lizard-saddle.glb': 1983556,
  'characters/mounts/lizard.glb': 2197156,
  'characters/mounts/source/lizard-rider/rider-parts.glb': 1600472,
  'crewrift/crewRift-map1-textured.glb': 15995484,
  'paintbot/models/round-village.glb': 4692652,
  'terrain/blender_forts/models/dark/barracks.glb': 2563292,
  'terrain/blender_forts/models/dark/pillar.glb': 2556176,
  'terrain/blender_forts/models/dark/tower_level1.glb': 2569180,
  'terrain/blender_forts/models/dark/tower_level2.glb': 2567744,
  'terrain/blender_forts/models/dark/tower_level3.glb': 2570036,
  'terrain/blender_forts/models/dark/tree_1.glb': 2563148,
  'terrain/blender_forts/models/dark/tree_2.glb': 2557996,
  'terrain/blender_forts/models/dark/tree_3.glb': 2561972,
  'terrain/blender_forts/models/dark/tree_4.glb': 2567480,
  'terrain/blender_forts/models/dark/wall.glb': 2554812,
  'terrain/blender_forts/models/light/barracks.glb': 2419112,
  'terrain/blender_forts/models/light/pillar.glb': 2416156,
  'terrain/blender_forts/models/light/tower_level1.glb': 2425336,
  'terrain/blender_forts/models/light/tower_level2.glb': 2425352,
  'terrain/blender_forts/models/light/tower_level3.glb': 2427088,
  'terrain/blender_forts/models/light/tree_1.glb': 1973872,
  'terrain/blender_forts/models/light/tree_2.glb': 1971632,
  'terrain/blender_forts/models/light/tree_3.glb': 1975676,
  'terrain/blender_forts/models/light/tree_4.glb': 1977140,
  'terrain/blender_forts/models/light/wall.glb': 2415288,
  'terrain/blender_village/models/hobbit_barrel_planter.glb': 3493044,
  'terrain/blender_village/models/hobbit_box_planter.glb': 3495544,
  'terrain/blender_village/models/hobbit_chimney.glb': 2242068,
  'terrain/blender_village/models/hobbit_house.glb': 6289372,
  'terrain/blender_village/models/well.glb': 2284808,
  'terrain/heartleaf/models/cottage.glb': 3701448,
  'terrain/heartleaf/models/garden_parts.glb': 3549584,
  'terrain/heartleaf/models/village_details.glb': 4244912,
  'terrain/lvd_buildings/models/construction/walls/stone_circle_walls.glb': 376332,
  'terrain/lvd_buildings/models/stone_circle.glb': 462820,
  'vehicles/catapult.glb': 800576,
}

GrandfatheredLvdTriCeilings = {
  'terrain/lvd_buildings/models/stone_circle.glb': 5324,
}


def parseGlb(path):
  """Parse a glTF 2.0 binary container and return (json_doc, bin_bytes, total_bytes)."""
  data = path.read_bytes()
  if data.startswith(b'version https://git-lfs.github.com/spec/v1'):
    raise ValueError('LFS content missing, run git lfs pull')
  if len(data) < 20:
    raise ValueError('truncated GLB header')
  magic, version, declared_length = struct.unpack_from('<4sII', data, 0)
  if magic != b'glTF' or version != 2:
    raise ValueError(f'expected glTF 2.0 header, got magic={magic!r} version={version}')
  if declared_length != len(data):
    raise ValueError(f'GLB length mismatch: header={declared_length} actual={len(data)}')

  offset = 12
  doc = None
  binary = b''
  while offset + 8 <= len(data):
    chunk_len, chunk_type = struct.unpack_from('<I4s', data, offset)
    chunk = data[offset + 8:offset + 8 + chunk_len]
    if chunk_type == b'JSON':
      doc = json.loads(chunk.decode('utf-8'))
    elif chunk_type == b'BIN\x00':
      binary = chunk
    offset += 8 + chunk_len
  if doc is None:
    raise ValueError('missing JSON chunk')
  return doc, binary, len(data)


def countTriangles(doc):
  """Count total triangles across all mesh primitives."""
  accessors = doc.get('accessors', [])
  triangles = 0
  for mesh in doc.get('meshes', []):
    for prim in mesh.get('primitives', []):
      if 'indices' in prim:
        triangles += accessors[prim['indices']]['count'] // 3
      elif 'POSITION' in prim.get('attributes', {}):
        triangles += accessors[prim['attributes']['POSITION']]['count'] // 3
  return triangles


def checkFile(rel_path):
  """Validate a single .glb file against compatibility and budget rules."""
  failures = []
  path = Root / rel_path
  try:
    doc, binary, size = parseGlb(path)
  except ValueError as err:
    return [f'{rel_path}: {err}']

  required = doc.get('extensionsRequired', [])
  if required:
    failures.append(
      f'{rel_path}: unsupported extensionsRequired={required} '
      f'(Polyworld requires standard uncompressed glTF 2.0)'
    )
  disallowed = sorted(set(doc.get('extensionsUsed', [])) & DisallowedExtensions)
  if disallowed:
    failures.append(
      f'{rel_path}: disallowed mesh compression/quantization extensions {disallowed}'
    )

  rigged = bool(doc.get('skins') or doc.get('animations'))
  default_limit = RiggedByteBudget if rigged else StaticByteBudget
  limit = GrandfatheredByteCeilings.get(rel_path, default_limit)
  if size > limit:
    kind = 'rigged' if rigged else 'static'
    failures.append(
      f'{rel_path}: {size:,} B exceeds {kind} budget of {limit:,} B '
      f'({limit / 1024:.0f} KB); decimate geometry or resize embedded textures before merge'
    )

  if rel_path.startswith('terrain/lvd_buildings/models/'):
    tris = countTriangles(doc)
    tri_limit = GrandfatheredLvdTriCeilings.get(rel_path, LvdBuildingTriBudget)
    if tris > tri_limit:
      failures.append(
        f'{rel_path}: {tris:,} triangles exceeds LvD building budget of {tri_limit:,}'
      )

  if Image is not None and (
    rel_path in ActiveLvdEmbeddedTextureAssets
    or rel_path.startswith('terrain/lvd_buildings/models/')
  ):
    bvs = doc.get('bufferViews', [])
    for idx, image in enumerate(doc.get('images', [])):
      if 'bufferView' not in image:
        continue
      bv = bvs[image['bufferView']]
      raw = binary[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
      with Image.open(io.BytesIO(raw)) as pil:
        w, h = pil.size
      if max(w, h) > ActiveLvdMaxImageDim:
        failures.append(
          f'{rel_path}: embedded image[{idx}] ({image.get("name", "unnamed")}) is {w}x{h}, '
          f'exceeding {ActiveLvdMaxImageDim}px max dimension'
        )

  return failures


def main():
  glb_files = sorted(p.relative_to(Root).as_posix() for p in Root.rglob('*.glb'))
  failures = []
  for rel in glb_files:
    failures.extend(checkFile(rel))

  if failures:
    print(f'GLB budget check failed ({len(failures)} issue(s)):', file=sys.stderr)
    for item in failures:
      print('  -', item, file=sys.stderr)
    sys.exit(1)

  print(f'Verified glTF 2.0 compatibility and size budgets for {len(glb_files)} .glb files.')


if __name__ == '__main__':
  main()
