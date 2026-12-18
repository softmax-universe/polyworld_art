"""The Hexcaster's swept two-tone hair and removable little fox mask."""

import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from gota_common import mesh, part, smooth


class Sculpt:
  """Join closed, tapering sections in one skin-weighted module."""

  def __init__(self):
    self.points, self.faces, self.colors = [], [], []

  def loft(self, rings, color):
    width = len(rings[0])
    first = len(self.points)
    for row, ring in enumerate(rings):
      self.points.extend(ring)
      if row:
        for j in range(width):
          a = first + (row - 1) * width
          b = a + j
          c = a + (j + 1) % width
          self.faces.append((b, c, c + width, b + width))
        self.colors.extend([color] * width)
    self.faces.extend([tuple(reversed(range(first, first + width))),
                       tuple(range(len(self.points) - width, len(self.points)))])
    self.colors.extend([color, color])

  def form(self, ctx, name, colors, angle):
    obj = mesh(ctx, name, self.points, self.faces, colors, bone='Head')
    for polygon, color in zip(obj.data.polygons, self.colors):
      polygon.material_index = color
    return smooth(obj, angle)


def skull(hair):
  """Trace a hairline and fit it to the common head without covering eyebrows."""
  source = bpy.data.objects['Head'].data
  surface = BVHTree.FromPolygons([v.co for v in source.vertices],
                                [p.vertices[:] for p in source.polygons])
  center = Vector((0, .015, 2.50))
  rings = []
  for t, height in [(0, -.025), (0, .028), (.09, .046), (.28, .060),
                    (.50, .068), (.71, .075), (.89, .07), (.98, .065)]:
    ring = []
    for i in range(32):
      a = math.tau * i / 32
      arc = min(i, 32-i)
      latitude = [32, 32, 32, 31, 27, 17, -6, -20, -28, -30, -30, -31,
                  -31, -31, -32, -33, -33][arc]
      h = math.radians(latitude * (1-t) + 90*t)
      direction = Vector((math.sin(a)*math.cos(h), -math.cos(a)*math.cos(h),
                          math.sin(h)))
      contact = surface.ray_cast(center, direction)[0]
      ring.append(contact + direction * height)
    rings.append(ring)
  # Close the lower edge inside the existing skull.
  rings.insert(0, [center + (p-center)*.28 for p in rings[0]])
  hair.loft(rings, 0)


def lock(hair, normal, color, stations, count=8):
  """A tuft's spine, half-width and depth define each elliptical cross-section."""
  normal = Vector(normal).normalized()
  rings = []
  for i, (x, y, z, width, depth) in enumerate(stations):
    start = Vector(stations[max(i-1, 0)][:3])
    end = Vector(stations[min(i+1, len(stations)-1)][:3])
    tangent = (end-start).normalized()
    across = normal.cross(tangent).normalized()
    out = tangent.cross(across).normalized()
    ring = []
    for j in range(count):
      a = math.tau*j/count
      ring.append(Vector((x, y, z)) + across * (math.sin(a)*width)
                  + out * (math.cos(a)*depth))
    rings.append(ring)
  hair.loft(rings, color)


def waves(hair):
  """Silhouette locks, crown crests, ivory streak and nape curls."""
  front = (0, -1, 0)
  for sign in (-1, 1):
    def sweep(rows, color, normal=front):
      # Pull the mask side tighter to keep the edge of the silk fan visible.
      def span(x):
        return x - .38 * max(0, x - .455) if sign > 0 else -x
      lock(hair, normal, color, [(span(x), y, z, w, d) for x,y,z,w,d in rows])

    # The bent point curls up at the end of the broad temple wave.
    sweep([(.04, -.34, 2.93, .09, .11), (.20, -.36, 2.96, .18, .16),
           (.36, -.32, 2.89, .185, .185), (.50, -.24, 2.78, .16, .20),
           (.61, -.15, 2.745, .123, .16), (.70, -.075, 2.78, .09, .105),
           (.744, -.027, 2.85, .052, .049), (.682, .006, 2.917, .004, .004)],
          2 if sign < 0 else 1)
    sweep([(.38, -.19, 2.69, .10, .135), (.47, -.14, 2.60, .145, .185),
           (.57, -.08, 2.53, .125, .17), (.66, -.038, 2.525, .085, .124),
           (.724, -.01, 2.568, .05, .075), (.747, .025, 2.636, .005, .006)],
          1)
    sweep([(.41, -.04, 2.565, .125, .155), (.46, .025, 2.435, .122, .19),
           (.535, .11, 2.392, .10, .159), (.617, .19, 2.44, .006, .006)], 0)
    # Short pointed sideburns leave the widest eye decal visible.
    sweep([(.434, -.186, 2.66, .097, .106), (.488, -.183, 2.55, .091, .118),
           (.493, -.173, 2.46, .076, .102), (.474, -.177, 2.37, .047, .075),
           (.426, -.178, 2.316, .006, .004)], 1)
    # Lower and upper rows swept away from the central part across the back.
    sweep([(.005, .445, 2.73, .125, .086), (.17, .438, 2.70, .18, .128),
           (.348, .371, 2.602, .18, .166), (.51, .235, 2.526, .13, .18),
           (.66, .107, 2.55, .077, .12), (.74, .04, 2.64, .004, .006)], 1)
    sweep([(.015, .468, 2.92, .094, .083), (.156, .372, 2.906, .169, .134),
           (.353, .34, 2.831, .179, .189), (.526, .235, 2.75, .152, .17),
           (.64, .127, 2.767, .111, .155), (.71, .074, 2.826, .066, .103),
           (.68, .035, 2.919, .004, .004)], 2)
    sweep([(.02, .448, 2.516, .132, .122), (.17, .431, 2.424, .13, .147),
           (.324, .418, 2.323, .137, .125), (.433, .313, 2.298, .105, .12),
           (.534, .25, 2.334, .005, .005)], 0)
    sweep([(.28, .168, 2.59, .136, .16), (.385, .24, 2.381, .143, .127),
           (.371, .19, 2.25, .126, .123), (.304, .089, 2.202, .08, .087),
           (.297, -.027, 2.189, .005, .004)], 1, (sign, 0, 0))

  # Offset, interlocking waves flowing across the nape and central part.
  for color, stations in [
    (2, [(-.26,.316,2.98,.076,.044),(-.18,.418,3.01,.105,.078),
         (-.034,.468,2.98,.124,.094),(.109,.487,2.911,.132,.084),
         (.234,.452,2.833,.099,.083),(.327,.456,2.82,.067,.076),
         (.404,.447,2.846,.005,.006)]),
    (1, [(-.329,.32,2.81,.082,.061),(-.212,.45,2.798,.111,.102),
         (-.077,.513,2.797,.113,.100),(.051,.543,2.747,.128,.084),
         (.189,.526,2.651,.119,.088),(.307,.483,2.609,.081,.079),
         (.409,.45,2.637,.005,.006)]),
    (1, [(-.333,.346,2.602,.056,.077),(-.214,.491,2.602,.086,.077),
         (-.068,.552,2.587,.114,.075),(.084,.56,2.527,.115,.066),
         (.205,.534,2.431,.092,.08),(.334,.454,2.404,.067,.075),
         (.453,.373,2.439,.005,.006)])]:
    lock(hair, front, color, stations)

  # Asymmetric crest and central widow's peak.
  lock(hair, front, 2, [(.10, -.071, 2.918, .119, .19),
    (.026, -.10, 3.044, .139, .23), (-.098, -.129, 3.126, .137, .19),
    (-.246, -.122, 3.17, .107, .16), (-.388, -.100, 3.183, .064, .095),
    (-.489, -.095, 3.16, .028, .046), (-.58, -.080, 3.115, .004, .006)])
  lock(hair, front, 1, [(-.06, -.22, 2.889, .102, .163),
    (.034, -.24, 3.015, .125, .148), (.112, -.205, 3.124, .093, .126),
    (.107, -.147, 3.206, .052, .084), (.018, -.09, 3.264, .003, .005)])
  lock(hair, (1, 0, 0), 2, [(.084, -.245, 2.90, .113, .139),
    (.112, -.023, 3.028, .133, .16), (.14, .178, 3.111, .112, .14),
    (.19, .335, 3.113, .068, .094), (.236, .445, 3.056, .004, .006)])
  lock(hair, (1, 0, 0), 1, [(-.18, -.144, 2.92, .138, .147),
    (-.19, .036, 3.074, .121, .21), (-.19, .182, 3.09, .108, .185),
    (-.23, .365, 3.043, .072, .109), (-.32, .453, 2.947, .009, .006)])
  lock(hair, front, 1, [(.234, -.33, 2.909, .086, .105),
    (.113, -.413, 2.899, .12, .101), (-.024, -.456, 2.823, .112, .107),
    (-.08, -.493, 2.711, .078, .091), (-.089, -.528, 2.587, .005, .005)])
  lock(hair, front, 3, [(.085, -.542, 2.84, .005, .007),
    (-.026, -.522, 2.872, .052, .063), (-.146, -.53, 2.854, .085, .099),
    (-.258, -.499, 2.768, .101, .117), (-.357, -.432, 2.648, .094, .112),
    (-.457, -.362, 2.551, .067, .096), (-.564, -.281, 2.501, .041, .061),
    (-.668, -.207, 2.493, .005, .006)], 10)


def fox(mask):
  """Convex ivory face with raised almond eyes, triangular ears and forehead marks."""
  center = Vector((.416, -.477, 2.858))
  normal = Vector((.68, -.737, .012)).normalized()
  right = Vector((-normal.y, normal.x, 0)).normalized()
  up = normal.cross(right)
  def place(u, v, h):
    return center + right*(u*.96 - v*.28) + up*(v*.96 + u*.28) + normal*h

  rings = []
  for height, width, dz in [(-.164, .139, .105), (-.041, .20, .162),
                             (0, .214, .177), (.055, .182, .157),
                             (.086, .133, .115), (.104, .07, .065),
                             (.109, .024, .025)]:
    ring = []
    for j in range(16):
      a = math.tau*j/16
      v = dz*math.sin(a)
      u = width*math.cos(a)*(1 + .17*math.sin(a))
      ring.append(place(u, v, height))
    rings.append(ring)
  mask.loft(rings, 0)

  def feature(contour, color, inset=.008):
    def project(q, level):
      u, v = q
      return place(u, v, level)
    mask.loft([[project(q, level) for q in contour] for level in (-.036, inset)], color)

  surface = BVHTree.FromPolygons(mask.points, mask.faces)
  def inlay(contour, color):
    # Follow the mask in local coordinates to avoid burying the outer corners.
    polygon = []
    for (u,v), (uu,vv) in zip(contour, contour[1:]+contour[:1]):
      for t in (0, .5):
        hit = surface.ray_cast(place(u+(uu-u)*t, v+(vv-v)*t, .3), -normal)[0]
        polygon.append(hit + normal * .006)
    origin = sum(polygon, Vector()) / len(polygon)
    first = len(mask.points)
    for point in polygon:
      mask.points.extend([point - normal*.042, point])
    top = surface.ray_cast(origin + normal*.3, -normal)[0] + normal*.011
    bottom_index = len(mask.points)
    mask.points.extend([top - normal*.044, top])
    for i in range(len(polygon)):
      a = first + i * 2
      b = first + (i+1) % len(polygon) * 2
      mask.faces.extend([(a,b,b+1,a+1), (a,bottom_index,b),
                         (a+1,b+1,bottom_index+1)])
      mask.colors.extend([color]*3)


  for s in (-1, 1):
    feature([(.064*s,.117), (.18*s,.076), (.197*s,.167), (.165*s,.29),
             (.102*s,.194)], 0, .048)
    mask.loft([[place(x*s, z, y) for x,z in [(.095,.146), (.164,.119),
                (.174,.165), (.161,.249)]] for y in (.041,.053)], 1)
    for outline, color in [([(.042,-.043), (.081,-.05), (.132,-.031),
                          (.183,.021), (.122,.025), (.071,.005)], 2),
                         ([(.038,.039),(.079,.09),(.135,.085),(.121,.067),
                           (.069,.059)], 1)]:
      inlay([(s*u,v) for u,v in outline], color)
  inlay([(0,.058),(.028,.119),(0,.166),(-.028,.119)],1)
  feature([(-.029,-.061),(.029,-.061),(.026,-.079),(0,-.091),(-.026,-.079)],1,.116)
  # Spherical gold pin fastening the mask at the temple.
  rings = []
  for i in range(1, 7):
    a = math.pi*i/7
    rings.append([place(-.218+.039*math.cos(j*math.tau/10)*math.sin(a),
                        .051+.039*math.sin(j*math.tau/10)*math.sin(a),
                        -.016+.04*math.cos(a)) for j in range(10)])
  mask.loft(rings, 3)


def head(ctx):
  """Build two independent, rigidly head-bound selections."""
  hair, mask = Sculpt(), Sculpt()
  skull(hair)
  waves(hair)
  fox(mask)
  hairstyle = hair.form(ctx, 'SweptHair', ['#351647','#4d1e63','#692b81','#ffebda'], 65)
  headpiece = mask.form(ctx, 'FoxMask', ['#fff0dd','#bd185a','#351d39','#f2b635'], 58)
  return [part(ctx, 'Hair', 'Hexcaster swept hair', hairstyle),
          part(ctx, 'Headgear', 'Hexcaster fox mask', headpiece)]
