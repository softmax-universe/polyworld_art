"""Frost Warden's snowdrop coat, Winterwell and interchangeable winter kit.

The approved A-pose is the silhouette guide. All construction takes place in
the shared T bind pose, with X across the shoulders and negative Y forward.
"""

from math import cos, pi, sin, tau

from gota_common import mesh, part, smooth
from gota_frost_warden_boots import build_boots
from gota_frost_warden_hair import build_hair


Snow = '#fcf7f4'
Ivory = '#fff1db'
Mint = '#94dfcf'
Coral = '#ff805d'
Peach = '#ff9669'
Gold = '#ffeac9'
Ice = '#6ddff7'
Blue = '#2759b8'


def fraction(x):
  return min(1., max(0., x))


def blend(a, b, t):
  t = fraction(t)
  if t <= .0001:
    return {a: 1.}
  if t >= .9999:
    return {b: 1.}
  return {a: 1. - t, b: t}


def spine_weights(x, y, z):
  if z <= 1.28:
    return blend('Hips', 'Spine', (z - 1.16) / .12)
  if z <= 1.49:
    return blend('Spine', 'Spine1', (z - 1.28) / .21)
  return blend('Spine1', 'Spine2', (z - 1.49) / .19)


def sleeve_weights(x, y, z):
  side = 'Left' if x > 0 else 'Right'
  d = abs(x)
  if d < .45:
    return blend('Spine2', side + 'Arm', (d - .21) / .24)
  if d < .85:
    return blend(side + 'Arm', side + 'ForeArm', (d - .61) / .17)
  return blend(side + 'ForeArm', side + 'Hand', (d - .9) / .13)


def skirt_weights(x, y, z):
  if z >= 1.20:
    return spine_weights(x, y, z)
  # Only the hem follows a stride. A shared central blend keeps the
  # triangular overlap between the front two leaves from opening too far.
  left = fraction(.5 + x * 2.3)
  amount = .56 * fraction((1.2 - z) / .42)
  return {'Hips': 1. - amount, 'LeftUpLeg': amount * left,
          'RightUpLeg': amount * (1. - left)}


class Surface:
  """Accumulate rings of quads, retaining sharp, separately colored rims."""

  def __init__(self, weights):
    self.points = []
    self.faces = []
    self.colors = []
    self.indices = []
    self.weights = weights

  def vertex(self, p):
    self.points.append(tuple(p))
    return len(self.points) - 1

  def face(self, corners, color):
    if color not in self.colors:
      self.colors.append(color)
    self.faces.append(corners)
    self.indices.append(self.colors.index(color))

  def strip(self, a, b, color, close=True):
    for i in range(len(a) if close else len(a) - 1):
      j = (i + 1) % len(a)
      self.face((a[i], a[j], b[j], b[i]), color)

  def rings(self, rows, color, count, shape, loop=False):
    rings = [[self.vertex(shape(*row, i * tau / count))
              for i in range(count)] for row in rows]
    for a, b in zip(rings, rings[1:]):
      self.strip(a, b, color)
    if loop:
      self.strip(rings[-1], rings[0], color)
    else:
      self.face(tuple(reversed(rings[0])), color)
      self.face(tuple(rings[-1]), color)

  def shell(self, rows, color, width, point, edge_color=None):
    # Back and rim faces make petal linings visible from below.
    for sign in (1, -1):
      layer = [[self.vertex(point(t, i * 2. / width - 1., sign))
                for i in range(width + 1)] for t in rows]
      for i, (a, b) in enumerate(zip(layer, layer[1:])):
        mat = edge_color if edge_color and i >= len(rows) - 2 else color
        self.strip(a, b, mat, False)
      if sign == 1:
        outer = layer
      else:
        for i in range(len(layer) - 1):
          for side in (0, -1):
            self.face((outer[i][side], layer[i][side],
                       layer[i + 1][side], outer[i + 1][side]),
                      (edge_color or color) if i == len(layer) - 2 else color)
        for i in (0, -1):
          self.strip(outer[i], layer[i], (edge_color if i and edge_color else color), False)

  def finish(self, ctx, label, angle=49):
    weights = [self.weights(*p) for p in self.points]
    obj = mesh(ctx, label, self.points, self.faces, self.colors, weights=weights)
    for face, idx in zip(obj.data.polygons, self.indices):
      face.material_index = idx
    return smooth(obj, angle)


def around(z, rx, ry, a):
  return (rx * sin(a), -ry * cos(a), z)


def jacket(ctx):
  # A short flaring tunic is complete with or without the petal overskirt.
  body = Surface(spine_weights)
  body.rings([(1.105,.367,.282), (1.126,.373,.291), (1.22,.35,.28),
              (1.30,.309,.255), (1.435,.273,.225), (1.55,.272,.213),
              (1.66,.302,.234), (1.76,.35,.237), (1.84,.32,.20),
              (1.90,.235,.16), (1.945,.14,.11)], Snow, 20, around)
  arm = Surface(sleeve_weights)
  for sign in [-1, 1]:
    arm.rings([(.185,.09),(.248,.134),(.307,.141),(.387,.126),
               (.48,.108),(.60,.094),(.68,.09),(.73,.085),
               (.83,.081),(.945,.077),(.985,.072)], Ivory, 12,
               lambda x, r, a: (x * sign, .015 - r * cos(a), 1.78 + r * sin(a)))
  collar = Surface(lambda *p: {'Spine2': 1.})
  # The rolled scarf projects under the chin and flattens at the back mount.
  collar.rings([(tau * i/12,) for i in range(12)], Mint, 24,
               lambda t, a: ((.282 + .118*cos(t))*sin(a),
                             -(.327 + .137*cos(t) + .049*cos(a))*cos(a),
                             1.979 + .112 * sin(t) - .011*cos(a)),
               loop=True)
  def mantle_weights(x,y,z):
    side = 'LeftArm' if x > 0 else 'RightArm'
    return blend('Spine2', side, .68*fraction((abs(x)-.3)/.25))
  mantle = Surface(mantle_weights)
  for i in [-3,-2,-1,1,2,3,4]:
    a = {1:.775, 2:pi/2, 3:2.39, 4:pi}[abs(i)] * (1 if i > 0 else -1)
    def shingle(t, q, layer):
      angle = a + .436 * q * (1. - .19*t)
      across = abs(sin(angle))
      # Fan the side petals out over the upper arm. The two front leaves
      # point down on either side of the first fastening.
      u = t * (1. - .33*abs(q) - .22*q*q)
      radius = .208 + (.206 + .150*across**5)*u
      z = 1.970 - (.313 - .242*across**6)*u
      h = .038*(1. - q*q)*sin(t*pi) + .013*layer
      return ((radius+h)*sin(angle), -(.206 + .162*u + h)*cos(angle), z + h)
    mantle.shell([0.,.31,.64,.86,1.], Snow, 6, shingle)
  return [body.finish(ctx,'Tunic'), arm.finish(ctx,'Undersleeves'),
          collar.finish(ctx,'Scarf', 70), mantle.finish(ctx,'Mantle', 42)]


def cuffs(ctx):
  covers = Surface(sleeve_weights)
  def round_arm(x, r, a):
    return (x * sign, .015 - r*cos(a), 1.78 + r*sin(a))
  for sign in (-1, 1):
    covers.rings([(.62,.108),(.641,.113),(.716,.111),(.82,.094),
                   (.941,.087),(.978,.087)],Ivory,14,round_arm)
    for x, r in ((.623,.118),(.961,.099)):
      covers.rings([(x-.021,r-.009),(x-.014,r),(x+.014,r),
                    (x+.021,r-.009)], Coral,14,round_arm)
  return covers.finish(ctx,'Cuffs', 56)


def fastenings(ctx):
  knot = Surface(spine_weights)
  for z, depth in [(1.790,.267),(1.622,.249),(1.462,.265)]:
    for sign in (-1, 1):
      # The toggles consist of two teardrop cord loops drawn in the XZ plane.
      def cord(t, a):
        center = .071 + .048*cos(t)
        r = .017 + .001*cos(t)
        x = sign * (center + r*cos(a)*cos(t))
        y = -depth + r*sin(a) + center*center*.93
        zz = z + (.034 + .008*cos(t) + r*cos(a))*sin(t)
        return x,y,zz
      knot.rings([(i*tau/12.,) for i in range(12)], Coral, 6, cord, loop=True)
    knot.rings([(-.190,.020),(-depth-.007,.020)], Coral, 8,
               lambda d,r,a: (r*sin(a), d, z+r*cos(a)))
    knot.rings([(-.061,.012),(-.049,.025),(.049,.025),(.061,.012)],
               Coral,8,lambda h, r, a: (r*sin(a), -depth - r*cos(a), z+h))
    knot.rings([(-.019,.023),(-.012,.034),(.012,.034),(.019,.023)],
               '#ec6845',8,lambda h,r,a: (r*sin(a), -depth - r*cos(a), z+h))
  return knot.finish(ctx, 'Frogs', 75)


def overskirt(ctx):
  lower = Surface(skirt_weights)
  upper = Surface(skirt_weights)
  # Six ivory flower petals with a mint tip lie over six alternately peach
  # and snow-white panels. Width and depth follow separate elliptical arcs.
  for i in range(6):
    for outer, layer in ((False,lower),(True,upper)):
      a = tau * (i + (.5 if outer else 0.)) / 6.
      def petal(t,q,s):
        span = .514 if outer else .596
        side = outer and i in (1, 4)
        angle = a + span * q * (1. - .23*t*t)
        if side:
          angle = a + q*(.515 + .075*t)
          u = t * (1. - .20*abs(q) - .147*q*q)
        else:
          u = t * (1. - .26*abs(q) - .208*q*q)
        z = (1.47 - .655*u) if outer else (1.345 - .50*u)
        # A shallow ridge gives each panel its own volume in smooth lighting.
        bulge = .027 * (1. - q*q)*sin(t*pi) + s*.010
        amount = sin(1.42*u)
        radius = .285 + (0.369 if outer else .317) * amount + bulge
        depth = .225 + (0.334 if outer else .274) * amount + bulge
        if side:
          radius -= .044 * q*q*t*t
          z += .035*t
        return radius * sin(angle), -depth * cos(angle), z
      if outer:
        upper.shell([0.,.22,.43,.62,.80,1.], Snow, 8, petal, Mint)
      else:
        lower.shell([0.,.33,.66,1.], Ivory if i % 3 == 0 else Peach, 6, petal)
  return [lower.finish(ctx, 'Lining', 53), upper.finish(ctx, 'Snowdrops', 55)]


def leggings(ctx):
  def trouser_fit(x, y, z):
    side = 'Left' if x > 0 else 'Right'
    if z > .87:
      return blend(side+'UpLeg', 'Hips', (z - .87) / .26)
    if z > .31:
      return blend(side+'Leg', side+'UpLeg', (z - .46) / .21)
    return blend(side+'Foot', side+'Leg', (z - .12) / .19)
  trouser = Surface(trouser_fit)
  trouser.rings([(1.011,.303,.18),(1.10,.342,.248),(1.19,.34,.265),
                 (1.272,.33,.243)],Ivory,16,around)
  for sign in (-1,1):
    trouser.rings([(.191,.095),(.26,.1),(.416,.107),(.525,.117),
                    (.592,.12),(.77,.125),(.9,.141),(1.02,.157),
                    (1.085,.148),(1.127,.106)], Ivory, 12,
                  lambda z,r,a: (sign*(.201 - .044*fraction((z-.86)/.2))
                                 + r*sin(a), -r*cos(a), z))
  return trouser.finish(ctx, 'Leggings')


def winterwell(ctx):
  """A porcelain back mount, six cut ice leaves and a domed blue well."""
  z0 = 1.738
  mount = Surface(lambda *p: {'Spine2':1.})
  def disc(y, r, a):
    return r*sin(a), y, z0 + r*cos(a)
  mount.rings([(.178,.128),(.243,.147),(.284,.151),(.300,.18),
               (.365,.198),(.39,.183)], Gold, 24, disc)
  mount.rings([(.383,.155),(.402,.151),(.432,.124),(.455,.080),
               (.464,.042),(.466,.015)], Blue, 20, disc)
  def frost_weights(x,y,z):
    if abs(x) > .119:
      return {'Spine2':1.}
    # Short hinged mounts yield at the nape and the waist during a stride.
    if z > z0:
      return blend('Spine2','Head',.48*fraction((z-z0-.16)/.26))
    return blend('Spine2','Spine',.54*fraction((z0-z-.16)/.29))
  ice = Surface(frost_weights)
  for i in range(6):
    a = i * tau / 6.
    dx, dz = sin(a), cos(a)
    def vertex(r, u, depth):
      # Lift the upper leaves behind the head. Lower leaves reach over
      # the coat instead of piercing its flared lower half.
      rise = r * dz - u * dx
      if i == 0:
        y = .323 + .345 * fraction((rise-.10)/.34)
      elif i == 3:
        y = .317 + .125 * fraction((-rise-.165)/.26)
      else:
        y = .323 + .068 * fraction((r-.11)/.4)
      return (r*dx + u*dz, y+depth, z0+rise)
    # Diamond of four colored planes on each face, with a midpoint ridge.
    tip = ice.vertex(vertex(.538 if i%3 == 0 else .633,0,.0))
    base = ice.vertex(vertex(.122,0,0))
    sides = [ice.vertex(vertex(.351,.117*k,0)) for k in (1,-1)]
    center = [ice.vertex(vertex(.35,0,.073*k)) for k in (1,-1)]
    for j, k in enumerate(center):
      for l,v in enumerate(sides):
        ice.face((v,tip,k),Ice if l != j else '#8fecff')
        ice.face((base,v,k),'#57cbe9' if l != j else '#65d4ef')
    # Each radial clamp emerges over the edge of the central disk.
    mount.rings([(.294,.034),(.391,.037),(.411,.029)], Ivory, 8,
                 lambda dep,r,t: (.19*dx + r*(cos(t)*dz + sin(t)*dx),
                                 dep,z0+.19*dz + r*(-cos(t)*dx+sin(t)*dz)))
  return [mount.finish(ctx,'Well',49),ice.finish(ctx,'Crystals',1)]


def build(ctx):
  parts = [
    build_hair(ctx),
    part(ctx,'Chest','Frost Warden snowdrop tunic',
         jacket(ctx)+[fastenings(ctx)], hides=['GotaSkinUpper']),
    part(ctx,'Leg','Frost Warden wool leggings',[leggings(ctx)]),
    part(ctx,'Belt','Frost Warden petal overskirt',overskirt(ctx)),
    part(ctx,'Hand','Frost Warden coral cuffs',[cuffs(ctx)]),
    part(ctx,'Back','Frost Warden Winterwell',winterwell(ctx)),
    build_boots(ctx)]
  preset = dict(name='Frost Warden', group='Gota Reborn', pose='A_TPose',
                skin=16, hairColor='Silver', pupilColor='Blue', parts=[
                  dict(category='Eyes',item='09 Soft'),
                  dict(category='Mouth',item='01 Relaxed smile'),
                  dict(category='Brow',item='01 Soft arch')])
  return parts,preset
