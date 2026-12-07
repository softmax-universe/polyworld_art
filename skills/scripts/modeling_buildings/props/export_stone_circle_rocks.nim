import
  std/[json, os],
  flatty/binny, gltf, jsony, vmath,
  polyworld/rockgen

proc vector(point: Vec3): JsonNode =
  ## Encodes native Y-up coordinates without changing their handedness.
  %*[point.x, point.y, point.z]

proc vector(point: Vec2): JsonNode =
  ## Encodes native texture coordinates with the image origin at top left.
  %*[point.x, point.y]

proc preserveSampler(path: string, sampler: TextureSampler) =
  ## Keeps RockGen's linear filtering and clamp modes in the portable export.
  let
    data = readFile(path)
    size = data.readUint32(12).int
    document = parseJson(data[20 ..< 20 + size])
  for item in document["samplers"]:
    item["magFilter"] = %sampler.magFilter.int
    item["minFilter"] = %sampler.minFilter.int
    item["wrapS"] = %sampler.wrapS.int
    item["wrapT"] = %sampler.wrapT.int
  var encoded = $document
  while encoded.len mod 4 != 0:
    encoded.add ' '
  var output = data[0 ..< 20] & encoded & data[20 + size .. ^1]
  output.writeUint32(8, output.len.uint32)
  output.writeUint32(12, encoded.len.uint32)
  writeFile(path, output)

proc component(name: string, settings: RockSettings, output: string): JsonNode =
  ## Exports the actual runtime generator mesh and a portable reference GLB.
  let geometry = rockgen.generateGeometry(settings)
  result = %*{
    "name": name,
    "settings": parseJson(settings.toJson()),
    "minimum": vector(geometry.minimum),
    "maximum": vector(geometry.maximum),
    "details": geometry.details,
    "triangles": geometry.mesh.indices.len div 3,
    "vertices": [], "indices": geometry.mesh.indices, "faces": []
  }
  for vertex in geometry.mesh.vertices:
    result["vertices"].add %*{
      "position": vector(vertex.position), "normal": vector(vertex.normal),
      "uv": vector(vertex.uv), "shade": vertex.shade,
      "nativeShade": (vertex.shade * 255).uint8.float32 / 255,
      "region": $vertex.region, "tile": vertex.tile
    }
  for face in geometry.faces:
    var data = %*{
      "points": [], "normal": vector(face.normal),
      "firstIndex": face.firstIndex, "indexCount": face.indexCount,
      "detailTile": face.detailTile, "patch": []
    }
    for point in face.points:
      data["points"].add vector(point)
    for point in face.patch:
      data["patch"].add vector(point)
    result["faces"].add data
  let node = rockgen.generate(settings)
  node.name = "RockGen " & name
  let path = output / (name & "-native.glb")
  node.writeGLB(path)
  preserveSampler(path, node.mesh.primitives[0].material.baseColorSampler)
  writeFile(output / (name & "-recipe.json"), settings.toJson())

proc recipe(index, seed: int, size: Vec3): RockSettings =
  ## Retains native RockGen surface treatment while fitting the monument role.
  result = rockgen.preset(index, seed)
  result.width = size.x
  result.height = size.y
  result.depth = size.z
  result.tint = vec3(0.86, 0.85, 0.86)
  result.trimWidth = 0.12
  result.trimChance = 0.65
  result.detailChance = 0.22
  result.detailSize = 0.72
  result.detailKind = Cracks
  result.shadeVariation = 0.10
  result.mottling = 0.16
  result.fillSubdivisions = 0
  result.removeBottom = false
  result.floorCut = 0

let output =
  if paramCount() > 0: absolutePath(paramStr(1))
  else: absolutePath("../polyworld_art/tmp/stone-circle-rockgen-20261204")
createDir(output)
var
  upright = recipe(0, 13, vec3(0.76, 2.13, 0.76))
  side = recipe(5, 22, vec3(0.67, 1.43, 0.78))
  front = recipe(5, 31, vec3(0.88, 1.25, 0.77))
  lintel = recipe(2, 45, vec3(2.34, 0.52, 0.80))
  paving = recipe(2, 58, vec3(1.0, 0.5, 1.0))
upright.irregularity = 0.27
upright.crownCuts = 3
upright.crown = 1.55
upright.shoulder = 0.78
upright.taper = 0.10
upright.lean = 0.07
upright.chips = 3
upright.chipSize = 0.12
upright.cornerClip = 0.19
side.irregularity = 0.31
side.taper = 0.08
side.shoulder = 0.45
side.crown = 0.9
side.cornerClip = 0.20
side.chips = 4
side.chipSize = 0.15
side.lean = -0.08
front.irregularity = 0.29
front.shoulder = 0.3
front.crown = 1.1
front.taper = 0.09
front.lean = 0.11
front.cornerClip = 0.20
front.chips = 3
front.chipSize = 0.14
lintel.irregularity = 0.17
lintel.taper = -0.05
lintel.lean = 0.04
lintel.cornerClip = 0.13
lintel.shoulder = 0.68
lintel.crown = 1.3
lintel.chips = 3
lintel.chipSize = 0.09
paving.irregularity = 0.24
paving.chips = 2
paving.chipSize = 0.12
paving.cornerClip = 0.20
paving.shoulder = 0.72
paving.crown = 1.4
paving.trimWidth = 0.10
var document = %*{
  "version": 1,
  "generator": "polyworld/rockgen.generateGeometry",
  "coordinates": "Y up, front +Z; Blender mapping (x,-z,y). Native UV top-left; Blender UV (u,1-v).",
  "texture": "terrain/rockgen/rock-trim-atlas.png",
  "nativeShade": "Native RockGen quantizes shade to uint8; use nativeShade for identical vertex-color appearance.",
  "rocks": []
}
for pair in [("upright", upright), ("side", side), ("front", front),
             ("lintel", lintel), ("paving", paving)]:
  let data = component(pair[0], pair[1], output)
  document["rocks"].add data
  echo pair[0], ": ", data["triangles"], " triangles, ",
    data["faces"].len, " planar faces, ", data["details"], " detail patches"
writeFile(output / "rockgen-components.json", document.pretty & "\n")
