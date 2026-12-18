"""Layered, wind-swept winter bob, fitted to the Chargen head in bind space."""

from math import cos, pi, sin

from mathutils import Vector

from clothes import material
from gota_common import mesh, part, smooth


class Locks:
  """Loft broad, rounded wedges along hand-shaped guide sections."""

  def __init__(self):
    self.vertices = []
    self.faces = []
    self.shades = []

  def patch(self, rows, shade):
    start = len(self.vertices)
    width = len(rows[0])
    for row in rows:
      self.vertices.extend(row)
    count = len(rows) - 1
    self.faces.append(tuple(range(start, start + width))[::-1])
    for j in range(count):
      base = start + j * width
      for k in range(width):
        a, b = base + k, base + (k + 1) % width
        self.faces.append((a, b, b + width, a + width))
    end = start + width * count
    self.faces.append(tuple(range(end, end + width)))
    self.shades.extend([shade] * (2 + count * width))

  def radial(self, angle, sections, shade):
    """Locks follow the crown, with a broad face and a narrow turned rim."""
    rows = []
    profile = [(-1, .12), (-.84, .63), (-.46, .92), (.06, 1),
               (.62, .86), (.93, .52), (1, .13), (0, -1.05)]
    for z, radius, spread, bow, shift, rake in sections:
      ring = []
      for across, relief in profile:
        theta = angle + shift + spread * across
        r = radius + relief * bow
        ring.append((r * sin(theta), .017 + r * cos(theta), z + across * rake))
      rows.append(ring)
    self.patch(rows, shade)

  def sweep(self, sections, shade):
    """Orient an asymmetric bevel to the local parting and forehead."""
    rows = []
    for center, width, depth in sections:
      rows.append([Vector(center) + Vector(width) * u + Vector(depth) * v
                   for u, v in [(-1, .04), (-.78, .68), (-.34, .96), (.23, 1),
                                (.76, .78), (1, .24), (.76, -.48), (-.55, -.64)]])
    self.patch(rows, shade)

  def object(self, ctx, name, colors):
    obj = mesh(ctx, name, self.vertices, self.faces, colors, bone='Head')
    for face, shade in zip(obj.data.polygons, self.shades):
      face.material_index = shade
    return smooth(obj, 55)


def build_hair(ctx):
  """Build the snow bob as a separate hair part; keep both eyebrows clear."""
  colors = [material(ctx.prefix + 'Snow' + str(i), color)
            for i, color in enumerate(['#fff8f5', '#f1e8e8', '#e5dcdf', '#dcd2d7'])]
  base = Locks()
  # A fitted inner cap, open at the face. Its lower hem rises to the hairline.
  rows = []
  for i in range(7):
    ring = []
    for j in range(16):
      a = j * pi / 8
      hairline = max(0, min(1, (-cos(a) - .34) / .47))
      z = [2.075 + .785 * hairline, 2.33 + .59 * hairline, 2.56 + .40 * hairline,
           2.80 + .19 * hairline, 2.97 + .05 * hairline, 3.091, 3.117][i]
      # Approximate ellipsoid radii at the root of each fringe.
      profile = [(1.99, .282), (2.16, .454), (2.30, .515), (2.56, .53), (2.80, .49),
                 (2.92, .42), (2.97, .38), (3.091, .23), (3.117, .06)]
      radius = next(r + (z-z0)*(r1-r)/(z1-z0) for (z0,r),(z1,r1) in
                    zip(profile, profile[1:]) if z <= z1)
      ring.append((radius * sin(a), .016 + 1.035 * radius * cos(a), z))
    rows.append(ring)
  base.patch(rows, 2)
  # Bottom layer, from the nape around to the framing locks at the cheeks.
  for a, end, radius, shift in [
    (-2.05, 2.134, .50, -.04), (-1.54, 2.245, .592, .23),
    (-1.05, 2.042, .46, -.07), (-.54, 1.965, .42, -.05),
    (0, 1.975, .392, -.03), (.54, 1.965, .42, -.05),
    (1.06, 2.042, .46, .06), (1.58, 2.21, .572, -.125), (2.04, 2.19, .485, -.008)]:
    turn = 1 if a >= 0 else -1
    flare = abs(a) < 1.4
    base.radial(a, [
      (2.81, .39, .22, .09, .02, 0),
      (2.66, .47, .295, .115, .05, -.015),
      (2.50, .505, .33, .115, .03, -.022),
      (2.426 if not flare else 2.42, .526, .305, .105, 0, -.023),
      (end + .095, radius * .56 + .225, .325 if flare else .255, .091, shift * .64, -.038 * turn),
      (end + .033, radius, .290 if flare else .115, .051, shift, -.02 * turn),
      (end, radius, .080 if flare else .018, .009, shift, -.003 * turn)], 2 if flare else 1)
  bob = Locks()
  # Crown shingles flare away from the cheeks and curve around the back.
  for a, end, radius, bias in [
    (-1.65, 2.675, .682, .12), (-1.02, 2.58, .674, .30),
    (-.35, 2.50, .625, -.09), (.30, 2.496, .620, -.15),
    (.91, 2.63, .706, -.52), (1.63, 2.56, .654, -.49)]:
    bob.radial(a, [
      (3.107, .052, .52, .024, .0, .0),
      (3.082, .205, .425, .051, .02, .0),
      (3.057, .346, .425, .093, .0, .01),
      (2.955, .451, .443, .11, .01, .02),
      (2.797, .505, .416, .115, .025, .021),
      (end + .098, .552, .361, .121, bias * .4, .029),
      (end + .033, radius - .062, .256, .073, bias * .71, .02),
      (end, radius, .022, .008, bias, .002)], 1 if abs(a) > .6 else 0)
  # Outward curling tresses over the longer bob around the nape.
  for side in (-1,1):
    bob.sweep([
      ((side * .49,-.07,2.80),(side * .045,-.10,.02),(side * .052,.015,.015)),
      ((side * .56,.068,2.61),(side * .050,-.14,-.054),(side * .086,.035,.002)),
      ((side * .51,.268,2.455),(side * .040,-.08,-.121),(side * .10,.061,.002)),
      ((side * .404,.468,2.388),(side * .015,-.012,-.108),(side * .09,.062,-.008)),
      ((side * .259,.607,2.432),(side * -.004,.014,-.049),(side * .061,.045,-.002)),
      ((side * .201,.67,2.479),(side * -.002,.003,-.008),(side * .008,.004,-.001)),
    ], 1)
  # Parted layers just behind each front sweep.
  for side in (-1,1):
    bob.sweep([
      ((side * .06,-.10,2.97),(side * .04,.06,.07),(side * .01,-.07,.01)),
      ((side * .19,-.15,3.01),(side * .045,.12,.083),(side * .052,-.11,.04)),
      ((side * .37,-.22,2.928),(side * .084,.085,.108),(side * .068,-.116,.03)),
      ((side * .505,-.229,2.784),(side * .085,.065,.090),(side * .053,-.122,.02)),
      ((side * .610,-.166,2.700),(side * .018,.018,.071),(side * .052,-.081,.003)),
      ((side * .647,-.125,2.697),(side * -.012,.016,.034),(side * .033,-.052,.002)),
      ((side * .661,-.090,2.704),(side * -.005,.003,.003),(side * .003,-.005,.001))
    ], 1)
  # Broad offset fringe, with its left-hand sweep passing above the eyebrow.
  bob.sweep([
    ((.115,-.12,2.98),(-.04,.13,.046),(.040,-.041,.05)),
    ((.069,-.25,2.990),(-.025,.135,.132),(.025,-.108,.06)),
    ((-.059,-.342,2.966),(-.08,.12,.130),(.03,-.124,.05)),
    ((-.201,-.411,2.864),(-.100,.085,.156),(-.022,-.154,.023)),
    ((-.368,-.427,2.728),(-.104,.075,.139),(-.03,-.121,.016)),
    ((-.532,-.383,2.609),(-.052,.052,.113),(-.039,-.114,.006)),
    ((-.653,-.362,2.552),(.010,.035,.054),(-.033,-.060,.006)),
    ((-.715,-.318,2.577),(.005,.004,.008),(-.01,-.011,0))], 0)
  bob.sweep([
    ((.060,-.167,2.967),(.03,.10,.06),(-.03,-.08,.025)),
    ((.168,-.271,2.950),(.07,.106,.123),(-.03,-.118,.065)),
    ((.265,-.364,2.921),(.110,.076,.114),(-.01,-.117,.036)),
    ((.345,-.406,2.822),(.119,.079,.075),(-.017,-.102,.02)),
    ((.391,-.403,2.703),(.095,.078,.026),(-.031,-.084,.012)),
    ((.369,-.384,2.604),(.042,.028,-.008),(-.021,-.045,.006)),
    ((.337,-.365,2.552),(.006,.004,-.008),(-.002,-.007,.002))], 0)
  bob.sweep([
    ((.180,-.100,2.904),(.022,.045,.022),(.03,-.015,.030)),
    ((.113,-.118,3.04),(.021,.128,.04),(.068,-.065,.062)),
    ((.026,-.155,3.136),(.002,.14,.028),(.05,-.048,.08)),
    ((-.103,-.147,3.151),(.00,.155,.015),(-.012,-.035,.060)),
    ((-.245,-.171,3.131),(.00,.079,.011),(-.003,-.024,.035)),
    ((-.33,-.2,3.125),(.00,.008,.001),(-.001,-.001,.007))], 0)
  return part(ctx, 'Hair', 'Frost Warden swept snow bob', [
      base.object(ctx, 'Nape', colors), bob.object(ctx, 'Locks', colors)])
