## Exports the exact runtime preset assemblies as standalone review models.
import std/[os, strutils]
import gltf
import polyworld/[chargen, characters]
import games/gods_of_the_arena/assets

let names = ["Iron Guardian","Venom Archer","Stormcaller","Frost Warden","Hexcaster"]
var paths: seq[string]
var emptyHands = false
var single = ""
for arg in commandLineParams():
  if arg == "--empty-hands":
    emptyHands = true
  elif arg.startsWith("--hero="):
    single = arg.split("=",1)[1]
  else: paths.add arg
if paths.len != 2 or (single.len > 0 and single notin names):
  quit("Usage: export_heroes [--empty-hands] [--hero='Name'] <chargen library> <output directory>",1)
let directory=paths[0]
let output=paths[1]
let manifest=readManifest(directory)
createDir(output)
proc removeHidden(node:Node) =
  var kept:seq[Node]
  for child in node.nodes:
    if child.mesh!=nil and not child.visible:continue
    child.removeHidden()
    kept.add child
  node.nodes=kept
for name in names:
  if single.len > 0 and name != single: continue
  var preset = manifest.namedPreset(name)
  if emptyHands:
    for choice in preset.parts.mitems:
      if choice.category in ["Left hand", "Right hand"]:
        choice.item = "None"
  let file=readPresetCharacter(directory,manifest,preset,HeroClips)
  file.root.removeHidden()
  let path=output/(name.toLowerAscii.replace(' ','_') & ".glb")
  writeGLB(file.root,path)
  let restored=loadCharacterModel(readGltfFile(path),HeroTargetHeight)
  for clip in HeroClips:
    doAssert restored.clipDuration(restored.clipIndex(clip))>0
  echo "Exported and reloaded ",path
