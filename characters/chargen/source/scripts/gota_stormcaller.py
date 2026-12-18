"""Stormcaller modules on the untouched GotA humanoid bind rig.

The three-view A-pose drawing is traced in rig units (216 px per unit).
The character's left is positive X. The face points toward -Y.
"""
from math import cos, sin, pi, tau
from mathutils import Vector
from gota_common import mesh, part, smooth


Sun = '#ffbc21'
SunEdge = '#ffd35a'
Indigo = '#514180'
Cord = '#fff1df'
CordShadow = '#f3deca'
Copper = '#d6732a'
CopperLight = '#f69848'
Sole = '#f7ac18'


class Strip:
  """Connect ring sections while preserving per-vertex joint influences."""
  def __init__(self):
    self.points, self.groups, self.faces, self.shades = [], [], [], []

  def add(self, point, weights):
    self.points.append(point)
    self.groups.append({weights: 1} if isinstance(weights, str) else weights)
    return len(self.points) - 1

  def face(self, corners, shade=0):
    self.faces.append(tuple(corners))
    self.shades.append(shade)

  def connect(self, lower, upper, shade=0, closed=True):
    n = len(lower)
    for i in range(n if closed else n-1):
      j = (i+1) % n
      self.face([lower[i], lower[j], upper[j], upper[i]],
                shade(i) if callable(shade) else shade)

  def finish(self, ctx, name, colors, angle=52):
    obj = mesh(ctx, name, self.points, self.faces, colors, weights=self.groups)
    for face, shade in zip(obj.data.polygons, self.shades):
      face.material_index = shade
    return smooth(obj, angle)


def jacket(ctx):
  """A standing collar and sculpted lapels continuous with the chevron hem."""
  cloth = Strip()
  # Extra columns on the facing seam keep its width stable around the hems.
  angles = [.115, .324, .602, .86, 1.18, 1.57, 1.96, 2.32, 2.62, 2.88, pi]
  angles = angles + [tau-a for a in reversed(angles[:-1])]
  previous = None
  # z, half-width, half-depth, depth of chevrons, collar V, material below
  rows = [
    (1.415, .370, .288, 0, 0, 0),
    (1.415, .422, .336, 0, 0, 1),
    (1.435, .426, .337, 0, 0, 0),
    (1.471, .416, .329, .091, 0, 0),
    (1.572, .405, .316, .091, 0, 2),
    (1.704, .386, .300, 0, 0, 0),
    (1.825, .377, .285, 0, 0, 0),
    (1.889, .340, .274, 0, -.038, 0),
    (1.929, .393, .326, 0, -.059, 0),
    (2.036, .517, .435, 0, -.172, 0),
    (2.061, .530, .442, 0, -.189, 0),
    (2.064, .493, .418, 0, -.186, 1),
    (1.962, .347, .291, 0, -.092, 3),
    (1.900, .169, .147, 0, -.032, 3),
    # Lining returns underneath the collar, ending at the inner hem.
    (1.803, .309, .245, 0, 0, 3),
    (1.580, .352, .269, 0, 0, 3)]
  for z, rx, ry, wave, notch, color in rows:
    ring = []
    for i,a in enumerate(angles):
      # Lower the front lapel beneath the beard as the neck turns to cast.
      seam = max(0., cos(a))**1.6
      taper = max(0., (ry-.292)) * (.78 if cos(a)>0 and notch else 0.)
      depth = ry - taper
      h = z + wave * (i % 2) + notch * seam
      spine = min(1, max(0, (h-1.34)/.26))
      top = min(1, max(0, (h-1.55)/.19))
      follow = min(.80, abs(notch)*4.3) * min(1.,max(0.,cos(a)*1.3))
      weights = {'Spine':1-spine, 'Spine1':spine*(1-top),
                 'Spine2':spine*top-follow, 'Head':follow}
      ring.append(cloth.add((rx*sin(a), -depth*cos(a), h), weights))
    if previous:
      cloth.connect(previous, ring, lambda k: 2 if k == len(angles)-1 else color)
    else:
      hem = ring
    previous = ring
  cloth.connect(previous, hem, 3)
  return part(ctx, 'Chest', 'Stormcaller storm jacket',
              cloth.finish(ctx, 'StormJacket', [Sun, SunEdge, Indigo, '#d9921e']))


def bracelets(ctx):
  """Round the exposed edges of two thick copper coils around each wrist."""
  bands = Strip()
  for xsign,side in [(-1,'Right'),(1,'Left')]:
    for center in [.765, .913]:
      rings = []
      for dx, radius, shade in [
          (-.046,.064,0), (-.046,.112,0), (-.036,.135,1),
          (-.020,.141,1), (.025,.141,0), (.041,.131,0),
          (.046,.112,0), (.046,.064,0)]:
        radius *= 1.04
        ring = [bands.add((xsign*(center+1.30*dx), .015-radius*cos(a*tau/12),
                           1.78+radius*sin(a*tau/12)), side+'ForeArm')
                for a in range(12)]
        if rings:
          bands.connect(rings[-1], ring, shade)
        rings.append(ring)
      bands.connect(rings[-1], rings[0])
  return part(ctx, 'Hand', 'Stormcaller conductor cuffs',
              bands.finish(ctx, 'ConductorCuffs', [Copper, CopperLight], 47))


def trousers(ctx):
  """One continuous pair of billowing pant legs meeting along a welded saddle."""
  pants = Strip()
  saddle = {}
  topRings = []
  for sign,side in [(1,'Left'),(-1,'Right')]:
    previous = None
    # The lower bulges sit slightly outward and taper inward again at the hip.
    # z, center width, x radius, depth, calf influence, hip influence.
    # Continue inside the shoe. The lower skin is hidden when these trousers
    # are worn, even if a player pairs them with low-cut slippers.
    for z,c,rx,ry,calf,hip in [
        (.105,.205,.057,.060,1,0), (.188,.210,.066,.068,1,0),
        (.279,.222,.082,.084,1,0), (.365,.234,.102,.107,1,0),
        (.424,.239,.107,.115,.96,0),
        (.477,.250,.154,.157,.83,0), (.521,.263,.217,.233,.67,0),
        (.581,.269,.252,.287,.46,0)]:
      ring = []
      for i in range(-8,8):
        angle = i*tau/16
        p = (sign*(c+rx*cos(angle)), ry*sin(angle), z)
        ring.append(pants.add(p, {side+'Leg':calf, side+'UpLeg':1-hip-calf, 'Hips':hip}))
      if previous:
        pants.connect(previous,ring)
      else:
        pants.face(list(reversed(ring)))
      previous = ring
    # Widen the shared saddle toward the waist by one panel each side per
    # section. This keeps the big folds full and round through the crotch.
    previous += [previous[0]]
    for limit,z,width,depth,hip in [
        (8,.638,.551,.318,.12), (7,.692,.568,.346,.19),
        (6,.777,.580,.373,.28), (5,.889,.560,.371,.35),
        (4,1.012,.500,.352,.46), (4,1.091,.457,.335,.58)]:
      ring = []
      for i in range(-limit, limit+1):
        a = i*pi/8
        x = (cos(a)-cos(limit*pi/8))/(1-cos(limit*pi/8))
        y = depth*sin(a)
        key = (z, 0 if limit==8 else i)
        if abs(i)==limit:
          if key not in saddle:
            saddle[key] = pants.add((0,y,z),
                {'Hips':hip,'LeftUpLeg':(1-hip)/2,'RightUpLeg':(1-hip)/2})
          index = saddle[key]
        else:
          calf = max(0, (.820-z)*1.65)
          index = pants.add((sign*width*x, y, z),
                            {side+'Leg':calf, side+'UpLeg':1-hip-calf,'Hips':hip})
        ring.append(index)
      if len(ring) < len(previous):
        pants.face([previous[0],previous[1],ring[0]])
        pants.face([previous[-2],previous[-1],ring[-1]])
        previous = previous[1:-1]
      pants.connect(previous,ring,closed=False)
      previous = ring
    for z,rx,ry,spine in [(1.218,.378,.299,.24),(1.318,.361,.276,.58),
                          (1.447,.350,.274,.96)]:
      ring = []
      for i in range(9):
        k = (i,z)
        if i in [0,8] and k in saddle:
          index = saddle[k]
        else:
          index = pants.add((sign*rx*sin(i*pi/8),-ry*cos(i*pi/8),z),
                            {'Spine':spine,'Hips':1-spine})
          if i in [0,8]:
            saddle[k] = index
        ring.append(index)
      pants.connect(previous,ring,closed=False)
      previous = ring
    topRings.extend(previous[:8] if sign==1 else list(reversed(previous[1:])))
  pants.face(topRings)
  return part(ctx, 'Leg', 'Stormcaller cloud trousers',
              pants.finish(ctx,'CloudTrousers',[Indigo],66))


def braid(ctx):
  """Twist the ribs around the waist path and pull two knotted ends forward."""
  belt = Strip()
  rings = []
  for i in range(80):
    ring = []
    for j in range(8):
      a = (i + 1.35*sin(j*tau/8))*tau/80
      r = [.068,.080,.082,.078][i%4]
      d = r*cos(j*tau/8)
      z = 1.295+r*sin(j*tau/8)
      ring.append(belt.add(((.355+d)*sin(a),-(.289+d)*cos(a),z),
                           {'Hips':.40,'Spine':.60}))
    if rings:
      belt.connect(rings[-1],ring,1 if i%4==1 else 0)
    rings.append(ring)
  belt.connect(rings[-1],rings[0])

  def strand(points, count=8, flutes=False):
    previous = None
    for i,(x,y,z,r) in enumerate(points):
      direction = (Vector(points[min(i+1,len(points)-1)][:3]) -
                   Vector(points[max(0,i-1)][:3])).normalized()
      tangent = direction.cross(Vector((0,1,0))).normalized()
      normal = direction.cross(tangent)
      ring = []
      for j in range(count):
        a = j*tau/count
        radius = r*(.898 if flutes and j%2==1 and i >= 7 else 1.)
        point = Vector((x,y,z)) + radius*(cos(a)*tangent+sin(a)*normal)
        ring.append(belt.add(point, {'Hips':.6,'Spine':.4}))
      if previous:
        belt.connect(previous,ring,1 if flutes and i==6 else 0)
      else:
        belt.face(list(reversed(ring)))
      previous = ring
    belt.face(previous)
  strand([(0,-.348,1.397,.038), (0,-.383,1.378,.062),
          (0,-.403,1.335,.075), (0,-.411,1.257,.073),
          (0,-.398,1.202,.050), (0,-.380,1.187,.029)], 10)
  for sign in [-1,1]:
    strand([(sign*.012,-.333,1.367,.046), (sign*.084,-.370,1.314,.057),
            (sign*.086,-.396,1.243,.053), (sign*.034,-.372,1.213,.040),
            (-sign*.011,-.347,1.253,.029)])
    strand([(sign*.065,-.374,1.267,.045), (sign*.108,-.414,1.182,.064),
            (sign*.116,-.427,1.101,.052), (sign*.118,-.429,1.073,.078),
            (sign*.120,-.431,1.042,.088), (sign*.121,-.432,1.005,.081),
            (sign*.123,-.434,.991,.065), (sign*.129,-.440,.941,.100),
            (sign*.145,-.448,.790,.128), (sign*.144,-.452,.766,.115)], 14, True)
  return part(ctx,'Belt','Stormcaller knotted rope',
              belt.finish(ctx,'KnottedRope',[Cord,CordShadow],68))


def shoes(ctx):
  """Build a curved toe box, golden outsole and inset chevron on each shaft."""
  boot = Strip()
  for sign,side in [(1,'Left'),(-1,'Right')]:
    previous = None
    # z, center y, width, length, tooth height, shade and shin weight
    for z,center,rx,ry,zig,shade,shin in [
        (.005,-.075,.144,.198,0,1,0),(.014,-.075,.155,.210,0,1,0),
        (.061,-.075,.155,.210,0,1,0),(.071,-.075,.149,.201,0,2,0),
        (.112,-.086,.143,.187,0,0,0),(.143,-.065,.134,.162,0,0,.14),
        (.151,-.020,.131,.142,.052,0,.46),
        (.210,-.005,.126,.122,.052,1,.76),
        (.293,0,.113,.112,0,0,1),(.326,0,.111,.117,0,0,1),
        (.330,0,.134,.133,0,3,1),(.351,0,.153,.155,0,3,1),
        (.383,0,.162,.163,0,3,1),(.416,0,.152,.150,0,3,1),
        (.435,0,.124,.127,0,3,1)]:
      ring = []
      for i in range(12):
        a = i*tau/12
        x = .236 + .013*(1-shin)
        toe = max(0,min(1,(-center + ry*cos(a)-.104)/.17))*(1-shin)
        ring.append(boot.add((sign*(x+rx*sin(a)), center-ry*cos(a),
                              z+zig*(i%2)),
               {side+'Leg':shin, side+'Foot':1-shin-toe, side+'ToeBase':toe}))
      if previous:
        # The gold flash crosses the instep and sides. The heel stays indigo.
        boot.connect(previous,ring,
                     (lambda i: 0 if 4 <= i < 8 else 1) if zig and shade else shade)
      else:
        boot.face(list(reversed(ring)),1)
      previous = ring
    boot.face(previous,3)
  return part(ctx,'Foot','Stormcaller lightning shoes',
              boot.finish(ctx,'LightningShoes',[Indigo,Sole,SunEdge,Cord],53))


def build(ctx):
  """Each wardrobe category is exported to an independently swappable GLB."""
  from gota_stormcaller_head import build as head
  from gota_stormcaller_drums import build as drums

  parts = [jacket(ctx), bracelets(ctx), trousers(ctx), braid(ctx), shoes(ctx)]
  parts += head(ctx) + [drums(ctx)]
  preset = dict(name='Stormcaller',group='Gota Reborn',pose='A_TPose',skin=17,
                hairColor='White',pupilColor='Blue',parts=[
                    dict(category='Eyes',item='07 Simple'),
                    dict(category='Mouth',item='10 Laugh'),
                    dict(category='Brow',item='11 Bushy')])
  return parts,preset
