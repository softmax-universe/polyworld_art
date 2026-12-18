"""Stormcaller's removable three-drum copper back frame, in bind space."""

from math import cos, sin, tau
from mathutils import Vector

from clothes import material
from gota_common import mesh, part, smooth


def tube(rows, caps=True):
  """Stitch closed cross sections, retaining the end rings for flat caps."""
  count = len(rows[0])
  points = [p for row in rows for p in row]
  faces = []
  for start in range(0, len(points) - count, count):
    for i in range(count):
      a, b = start + i, start + (i + 1) % count
      faces.append((a, b, b + count, a + count))
  if caps:
    faces.extend([tuple(reversed(range(count))),
                  tuple(range(len(points) - count, len(points)))])
  return points, faces


def rectangle(a, b, bevel):
  """Eight-point cross section with a clipped corner on each side."""
  return [(a - bevel, b), (a, b - bevel), (a, -b + bevel), (a - bevel, -b),
          (-a + bevel, -b), (-a, -b + bevel), (-a, b - bevel), (-a + bevel, b)]


def copper_arm():
  """Sweep a rounded rectangular copper spring out from one shoulder."""
  # (x, depth, height) travels behind the right shoulder and up around
  # the swept hair. The mounting point sits under the horizontal crosspiece.
  centerline = [
    (-.08, .332, 1.843), (-.195, .338, 1.850), (-.325, .405, 1.907),
    (-.461, .505, 1.984), (-.581, .556, 2.080), (-.675, .550, 2.215),
    (-.755, .565, 2.349), (-.810, .567, 2.500), (-.832, .568, 2.665),
    (-.826, .567, 2.828), (-.802, .554, 2.948), (-.756, .49, 3.060),
    (-.685, .447, 3.163), (-.591, .424, 3.256), (-.486, .418, 3.335),
    (-.365, .398, 3.392), (-.235, .395, 3.431), (-.097, .409, 3.451),
    (.043, .435, 3.455), (.186, .466, 3.442), (.333, .496, 3.404),
    (.478, .529, 3.340), (.605, .547, 3.260)]
  rows = []
  for i, center in enumerate(centerline):
    before = Vector(centerline[max(0, i - 1)])
    after = Vector(centerline[min(len(centerline) - 1, i + 1)])
    tangent = (after - before).normalized()
    radial = Vector((0, 1, 0)).cross(tangent).normalized()
    depth = tangent.cross(radial)
    rows.append([Vector(center) + radial * r + depth * d
                 for r, d in rectangle(.075, .053, .012)])
  return tube(rows)


def spiral(center, radius, side):
  """Wind a tapering ivory strip onto the drumhead. The tip ends in a point."""
  # The radius of curvature is smaller than the curl's width at its root,
  # so sweep the actual outline rather than pinching a strip into itself.
  outline = [
    (.067, .080), (0, .099), (-.040, .080), (-.08, .040), (-.08, -.027),
    (-.060, -.100),
    (-.027, -.160), (.051, -.199), (.133, -.213), (.253, -.213), (.387, -.133),
    (.480, -.013), (.507, .107), (.493, .240), (.413, .387),
    (.267, .48), (.107, .507), (-.080, .493), (-.174, .463), (-.253, .413),
    (-.387, .280), (-.435, .19), (-.467, .107), (-.473, -.005),
    (-.453, -.120), (-.421, -.208), (-.373, -.280), (-.30, -.349),
    (-.213, -.400), (-.040, -.467), (.048, -.48), (.133, -.480), (-.053, -.400),
    (-.187, -.293), (-.267, -.160), (-.280, 0), (-.240, .173),
    (-.147, .267), (-.027, .320), (.120, .307), (.2, .240),
    (.240, .147), (.227, .067), (.173, 0), (.107, 0), (.080, .040)]
  return tube([[center + Vector((-side * x * radius, side * h, z * radius))
                for x, z in outline] for h in (-.002, .005)])


def drum(center, radius, segments):
  """Turn a blue barrel and teal tension hoops in one connected closed shell."""
  rows = []
  rings = [(-.48, .836), (-.48, .960), (-.433, 1.0), (-.185, 1.0),
           (-.185, .905), (.433, .905),
           (.48, .960), (.48, .836)]
  for depth, width in rings:
    rows.append([center + Vector((width * cos(tau * i / segments), depth,
                                 width * sin(tau * i / segments))) * radius
                 for i in range(segments)])
  return tube(rows)


def clip(center, radius, angle):
  """A solid, broad clamp gripping both hoops across the shell."""
  radial = Vector((cos(angle), 0, sin(angle)))
  tangent = Vector((-sin(angle), 0, cos(angle)))
  rows = []
  for y, inset in [(-.525, .025), (-.487, 0), (.487, 0), (.525, .025)]:
    rows.append([center + radius * (radial * (.99 + r) + tangent * t
                 + Vector((0, y, 0)))
                 for r, t in rectangle(.118 - inset, .193 - inset, .032)])
  return tube(rows)


def build(ctx):
  """Return just the wearable back module. No hand socket is occupied."""
  copper = material(ctx.prefix + 'CopperRail', '#ce733b')
  dark = material(ctx.prefix + 'Mount', '#a34e26')
  bright = material(ctx.prefix + 'CopperRivets', '#ed9150')
  brass = material(ctx.prefix + 'DrumClips', '#eaa642')
  blue = material(ctx.prefix + 'DrumSkin', '#3f5283')
  teal = material(ctx.prefix + 'DrumHoops', '#58beb3')
  ivory = material(ctx.prefix + 'DrumInlay', '#fff3e8')
  items = []

  def add(name, geometry, materials, angle=50):
    vertices, faces = geometry
    # The rail rises from the back and follows the head above the collar.
    # Blend complete sections together to preserve their rectangular profile.
    if name == 'Arc':
      weights = []
      for i in range(len(vertices)):
        t = min(1., (i//8)/5.)
        follow = t*t*(3-2*t)
        weights.append({'Head':follow, 'Spine2':1-follow})
      bone = None
    else:
      weights = None
      bone = 'Spine2' if name in ('Bracket','Plate','Rivets') else 'Head'
    obj = mesh(ctx, 'Drums_' + name, vertices, faces, materials,
               bone=bone, weights=weights)
    if angle:
      smooth(obj, angle)
    items.append(obj)
    return obj

  def combined(parts):
    vertices, faces = [], []
    for points, polygons in parts:
      start = len(vertices)
      vertices += points
      faces.extend(tuple(start + n for n in face) for face in polygons)
    return vertices, faces

  for name, y, z, width, height, color in [
    ('Bracket', .314, 1.850, .214, .073, dark),
    ('Plate', .351, 1.782, .099, .169, copper)]:
    rows = [[(x, y + d, z + h) for x, h in
             rectangle(width - edge, height - edge, .010)]
            for d, edge in [(-.045, 0), (.037, 0), (.049, .012)]]
    add(name, tube(rows), [color], angle=35)

  bolts = []
  for x, y, z, scale in [(-.147, .360, 1.85, .038), (.147, .391, 1.85, .038),
                         (0, .400, 1.686, .051), (0, .400, 1.885, .051)]:
    rows = [[(x + scale * r * cos(tau * i / 8), y + depth * scale,
              z + scale * r * sin(tau * i / 8)) for i in range(8)]
            for depth, r in [(-.12, 1), (.48, .94), (.84, .61)]]
    bolts.append(tube(rows))
  add('Rivets', combined(bolts), [bright], 65)
  add('Arc', copper_arm(), [copper], 60)

  for i, (x, y, z, radius, sides) in enumerate([
    (-.543, .424, 3.314, .187, 16), (-.046, .433, 3.496, .235, 20),
    (.673, .60, 3.303, .348, 24)]):
    center = Vector((x, y, z))
    body = add('Barrel' + str(i), drum(center, radius, sides), [blue, teal], 49)
    for face in body.data.polygons:
      band = face.index // sides
      face.material_index = 1 if band in (0, 1, 2, 3, 5, 6) else 0
    add('Clamps' + str(i), combined(
      clip(center, radius, tau * (j + 1.5) / 6 + .068)
      for j in range(6)), [brass], 58)
    add('Scroll' + str(i), combined(
      spiral(center + Vector((0, side * radius * .48, 0)), radius, side)
      for side in (-1, 1)), [ivory], 56)
  return part(ctx, 'Back', 'Stormcaller thunder drums', items)
