"""Original Venom Archer outfit, built as seven interchangeable Chargen parts.

Use Blender with gota_common.py -- venom_archer. The spine stripe and leg
markings are inlaid mesh regions on the fitted suit, with no texture maps.
"""

from math import cos, sin, pi, tau, radians
from mathutils import Vector

from clothes import bodySurface, clip, interpolate, material, meshObject, offset
from gota_common import bind, mesh, part, smooth
from venom_locks import locks


Ink = '#242334'
Teal = '#15c4bd'
Tide = '#119e98'
Mango = '#ff8c25'
Coral = '#fc503d'
Raspberry = '#bd2d44'
Saffron = '#ef6820'
Berry = '#852531'
Lime = '#cddd14'
Glass = '#edf1d7'


def clamp(x):
  return min(1., max(0., x))


class Loft:
  """Link rings with quads, preserving the seams between colored segments."""
  def __init__(self):
    self.faces, self.vertices, self.weights, self.shades = [], [], [], []

  def face(self, indices, color):
    self.faces.append(tuple(indices))
    self.shades.append(color)

  def rings(self, rings, colors, weight):
    n = len(rings[0])
    start = len(self.vertices)
    for j, row in enumerate(rings):
      assert len(row) == n
      for point in row:
        self.vertices.append(point)
        self.weights.append(weight if isinstance(weight, dict) else weight(point))
      base = start + j*n
      if j:
        for i in range(n):
          a, b = base+i, base+(i+1)%n
          self.face((a-n, b-n, b, a), colors[j-1])
    self.face(reversed(range(start, start+n)), colors[0])
    self.face(range(base, base+n), colors[-1])

  def lathe(self, transform, profile, colors, weight, n=10):
    """Turn a sequence of height and radius pairs around a local axis."""
    rings = [[transform(r*sin(tau*i/n), -r*cos(tau*i/n), h)
              for i in range(n)] for h, r in profile]
    self.rings(rings, colors, weight)

  def finish(self, ctx, name, angle=53):
    palette = list(dict.fromkeys(self.shades))
    obj = mesh(ctx, name, self.vertices, self.faces, palette, weights=self.weights)
    for polygon, color in zip(obj.data.polygons, self.shades):
      polygon.material_index = palette.index(color)
    smooth(obj, angle)
    return obj


def refine(faces):
  """Bisect the fitted chest panels for a clean curved inlay."""
  result = []
  for face in faces:
    if len(face) != 4:
      result.append(face)
      continue
    a, b, c, d = face
    u, v, w, r = [interpolate(p, q, .5) for p, q in
                  [(a,b), (b,c), (c,d), (d,a)]]
    center = interpolate(u, w, .5)
    result.extend([[a,u,center,r], [u,b,v,center],
                   [center,v,c,w], [r,center,w,d]])
  return result


def fitted(ctx, name, faces, field):
  """Split fitted surfaces at the turquoise design and weld their edges."""
  surfaces = [(clip(faces, lambda p: -field(p)), 0), (clip(faces, field), 1)]
  mats = [material(ctx.prefix+name+'Ink', Ink),
          material(ctx.prefix+name+'Jade', Teal)]
  obj = meshObject(ctx.collection, ctx.prefix+name, surfaces, mats, preserveNormals=True)
  return bind(ctx, obj)


def tailor(surface):
  """Curve the tunic and waistband back to the common lower-body seam."""
  def adjust(point, normal, weights):
    u = clamp((point.z-1.265)/.125)*clamp((1.677-point.z)/.225)
    u *= clamp((.40 - abs(point.x))/.070)
    scale = Vector((1-.29*u, 1-.076*u, 1))
    return point*scale, normal, weights

  return [[adjust(*v) for v in face] for face in surface]


def suit(ctx, source):
  """Sweep a constricting stripe from one shoulder to the opposite hip."""
  def seam(p):
    width = .211 + .100*clamp((1.913-p.z)/.313)
    return width + .068*clamp((1.672-p.z)/.065) - abs(p.x)

  # Keep authentic skinned arms and uninterrupted wrist loops, so any gloves
  # can replace the bracers. The special cut of the suit replaces hidden skin.
  upper = clip(source, lambda p: p.z - 1.225)
  arms = tailor(clip(upper, lambda p: -seam(p)))
  skin = meshObject(ctx.collection,ctx.prefix+'Forearms',
                    [(arms,0)],list(ctx.body.data.materials),preserveNormals=True)
  bind(ctx,skin)
  chest = clip(upper, lambda p: 2.034 - p.z)
  chest = refine(tailor(clip(chest, seam)))

  def pattern(p):
    if p.y < 0:
      # The shoulder, chest disk, and taper are all part of the original cloth.
      u = clamp((p.z - 1.41) / .5)
      cx = -.088 + .263*u
      w = .045 + .028*u
      stroke = max(w-abs(p.x-cx),
                   .184-((p.x-.087)**2+((p.z-1.632)*1.28)**2)**.5)
      disk = ((p.x-.09)**2 + (p.z-1.633)**2)**.5 - .095
      return min(stroke, disk, -.006-p.y, 1.952-p.z)
    u = clamp((p.z-1.32)/.58)
    return min(.055+.115*sin(pi*u)**2-abs(p.x+.031),
               ((p.x+.084)**2 + (p.z-1.51)**2)**.5-.092,
               p.y, 1.945-p.z)

  tunic = fitted(ctx, 'ViperTunic', chest, pattern)
  descriptor = part(ctx,'Chest','Venom Archer sleeveless tunic',
                    [tunic,skin],hides=['GotaSkinUpper'])
  descriptor['skinNodes'] = [skin.name]
  return descriptor


def tights(ctx, source):
  """Two different curved markings flow around the thighs and knees."""
  surface = tailor(offset(clip(source, lambda p: 1.324-p.z), .013))
  def pattern(p):
    t = clamp((p.z-.600)/.27)
    x = abs(p.x)-.201
    # Opposite side knees have different rises and one extended tail.
    mid = -.114 + .193*t + .020*sin(pi*t)
    if p.x < 0:
      mid = -.048 + .135*t + .100*clamp((.650-p.z)/.24)
    rise = .606 if p.x > 0 else .365
    # As the diagonal turns the inner knee, carry the band through to the
    # opposite side instead of ending it on the front of the shin.
    wrap = .067*clamp((.775-p.z)/.10)*clamp((-x-.021)/.068) if p.x > 0 else 0
    return min(.046+.006*(1-t)+wrap-abs(x-mid),p.z-rise,.98-p.z)

  return fitted(ctx,'ViperTights',surface,pattern)


def bracers(ctx):
  """Fitted guards with turned edges and a slight taper toward the hands."""
  cuffs = Loft()
  for side,bone in [(-1,'Right'), (1,'Left')]:
    cuffs.lathe(lambda x,y,z: (side*z, .015+x, 1.78+y),
                [(.823,.070),(.830,.091),(.846,.093),
                 (.948,.086),(.962,.083),(.966,.062)],
                [Ink]*5,{bone+'ForeArm':1},14)
  return cuffs.finish(ctx,'Bracers')


def shoes(ctx):
  """Separate padded boots with three raised toes and crossed ankle bands."""
  shoes = Loft()
  for side, bone in [(-1,'Right'), (1,'Left')]:
    x = .201*side
    def ankle(point):
      toe = clamp((-point[1]-.083)/.11)*.5
      leg = clamp((point[2]-.086)/.124)
      return {bone+'ToeBase': toe*(1-leg), bone+'Foot': (1-toe)*(1-leg),
              bone+'Leg': leg}

    rings = []
    for z, width, y, radius in [
      (.004,.114,-.064,.172), (.020,.125,-.064,.179),
      (.092,.122,-.061,.176),(.146,.114,-.032,.145),
      (.188,.106,-.009,.125), (.246,.107,0,.119),
      (.36,.114,0,.130), (.406,.116,0,.131)]:
      rings.append([(x+width*sin(i*tau/14), y-radius*cos(i*tau/14), z)
                    for i in range(14)])
    shoes.rings(rings,[Ink]*7,ankle)
    for t in [-1,0,1]:
      def toe(u, v, h):
        return (x+t*.079+u, -.236+abs(t)*.035+v, h)
      shoes.lathe(toe, [(.005,.026),(.018,.037),(.068,.036),
                        (.089,.029),(.10,.016)],[Teal]*4,ankle, n=9)

    # The heel has one broad pad, echoing the three gripping toes.
    shoes.lathe(lambda u,v,h:(x+u, .109+v*.48, h),
                [(.005,.055),(.018,.071),(.066,.069),(.089,.059),(.099,.032)],
                [Teal]*4,ankle, n=10)

    # Layer broad ribbon loops around each ankle at opposite slants.
    for z, radius, tilt, color in [(.191,.127,-.034,Mango),
                                   (.240,.123,.053,Saffron),
                                   (.303,.128,.064,Tide),
                                   (.351,.133,-.054,Teal),
                                   (.419,.134,.034,Mango)]:
      rings = []
      for dz, dr in [(-.043,-.010),(-.036,0),(.034,0),(.041,-.008)]:
        row = []
        for i in range(14):
          theta = tau*i/14
          row.append((x+(radius+dr)*sin(theta),
                      -(radius+.015+dr)*cos(theta)-(.020 if z<.2 else .0),
                      z+dz+tilt*side*sin(theta)+(.026*cos(theta) if z<.2 else 0)))
        rings.append(row)
      shoes.rings(rings, [color]*3, ankle)
  return shoes.finish(ctx,'VenomBoots')


def shoulder(ctx):
  """Four overlapping swept blades grow out of her left shoulder."""
  fan = Loft()
  # (tip, guide) projected to the front and side of the neutral pose.
  specs = [
    ((.641,.243,2.078), (.522,-.006,2.093)),
    ((.849,.352,1.926), (.555,-.026,2.079)),
    ((.859,.348,1.694), (.623,-.033,1.982)),
    ((.728,.311,1.556), (.560,.015,1.901)),
  ]
  for i,(tip,guide) in enumerate(specs):
    p, q = Vector(tip), Vector(guide)
    root = Vector((.184+.025*i, -.184+.023*i, 1.79-.017*i))
    rings=[]
    for t, scale in [(0,.16),(.18,.70),(.34,.94),(.48,1),
                     (.61,.98),(.79,.74),(.94,.28),(1,.024)]:
      center = root*(1-t)**2+q*(2*t*(1-t))+p*t*t
      direction = ((q-root)*(1-t)+(p-q)*t).normalized()
      width = Vector((0,0,1))
      normal = width.cross(direction).normalized()
      axis = direction.cross(normal).normalized()
      rings.append([center + scale*(axis*h + normal*w) for w,h in
                    [(0,.075),(.077,.031),(.104,-.011),(.012,-.049),
                     (-.078,-.030),(-.101,.028)]])
    fan.rings(rings,[Teal,Teal,Tide,Coral,Coral,Coral,Coral],{'LeftShoulder':1})
  return fan.finish(ctx,'BarbedScales',68)


def flaps(ctx):
  """Wrap layered petal panels around the belt, following the moving legs."""
  skirt = Loft()
  def hem(p):
    leg = clamp((1.27-p[2])/.51)*.69
    left = clamp(.5+p[0]*4)
    return {'Hips':1-leg,'LeftUpLeg':leg*left,'RightUpLeg':leg*(1-left)}

  # Flaps sweep sideways in a spiral from a shared belt line. Each row is
  # returned through a second skin for an actual visible edge and a lining.
  panels = [(180,180,38,.943,Coral,.038)]
  for side in [-1,1]:
    for angle, tip, width, bottom, color, lift in [
           (142,132,47,.810,Mango,.001), (103,112,42,.934,Coral,.024),
           (82,82,33,.894,Saffron,.00),
           (25,59,39,.785,Mango,.005), (32,82,39,.956,Coral,.028)]:
      panels.append((angle*side,tip*side,width,bottom,color,lift))

  for base, tip, width, z, color, lift in panels:
    rows=[]
    for t,w in [(0,.87),(.21,1),(.43,.939),(.66,.701),(.86,.396),(.99,.038)]:
      angle = base+(tip-base)*t**1.41
      arc = min(w*width, abs(angle)-.37)
      def point(u,inside):
        phi = radians(angle + arc*u)
        dr = (lift+.018*(1-u*u))*clamp(t*3) - .014*inside
        radius = .314 + .107*sin(t*pi*.52)
        depth = .281 + .057*sin(t*pi*.57)
        return ((radius+dr)*sin(phi),-(depth+dr)*cos(phi),
                1.345+(z-1.345)*t)
      rows.append([point(u/2,0) for u in [-2,-1,0,1,2]] +
                  [point(u/2,1) for u in [2,1,0,-1,-2]])
    skirt.rings(rows,([Berry]+[color]*4 if abs(tip)==82 else [color]*5),hem)
  return skirt.finish(ctx,'PetalGuard',61)


def equipment(ctx):
  """Waist wraps, a side quiver for four darts and three potion flasks."""
  belt = Loft()
  mount={'Hips':.68, 'Spine':.32}
  for j, (color,slope) in enumerate([(Saffron,-.037),(Mango,.039)]):
    rings=[]
    for h, dr in [(-.043,-.02),(-.038,.0),(.035,.0),(.041,-.015)]:
      rings.append([((.352+dr+.008*j)*sin(i*tau/20),
                     -(.304+dr+.018*j)*cos(i*tau/20),
                     1.338+slope*sin(i*tau/20)+h) for i in range(20)])
    belt.rings(rings, [color]*3, mount)
  def pouch(x,y,z):
    return (.398-.18*(z-1.01)+x, -.246-.035*(z-1.01)+y, z)
  belt.lathe(pouch, [(.972,.018),(.993,.045),(1.042,.059),(1.216,.078),
                     (1.221,.092),(1.25,.092),(1.26,.084),(1.26,.068),
                     (1.217,.068)],
                [Raspberry,Raspberry,Raspberry,Coral,Raspberry,Raspberry,Berry,Berry],mount,12)
  for i in range(4):
    def dart(x,y,z):
      spread=(i-1.5)*(.031+.065*(z-1.237))
      return (.359+spread+x-.164*(z-1.24),
              -.253+.016*(i%2)+y+.03*(z-1.24), z+.008*sin(i*pi/3))
    belt.lathe(dart, [(1.207,.009),(1.322,.009),(1.327,.017),
                      (1.402,.017),(1.414,.01),(1.449,.009)],
                      ['#915128',Lime,Lime,Lime,'#b87b40'],mount,7)
  # The quiver has a leather collar attached to the waist wrap.
  belt.lathe(lambda x,y,z:(.302+x,-.216+y,z),
             [(1.236,.047),(1.248,.057),(1.298,.057),(1.331,.035)],
             [Berry]*3,mount,8)
  waist=belt.finish(ctx,'DartBelt')
  vials=Loft()
  for i in [-1,0,1]:
    def jar(x,y,z):
      return (.153*i+x,.386-.036*abs(i)+y,z+.025)
    vials.lathe(lambda x,y,z:jar(x, z, y+1.339),
                [(-.1,.036),(-.05,.037),(.0,.033)],[Berry]*2,mount,8)
    vials.lathe(jar,[(1.209,.027),(1.218,.05),(1.248,.067),
                     (1.292,.068),(1.309,.061),(1.328,.041),
                     (1.345,.027),(1.39,.027),(1.396,.043),
                     (1.419,.043),(1.426,.032)],
                    [Lime,Lime,Lime,Lime,Glass,Glass,Glass,'#afada4',
                     '#dcdad3','#f7f3ed'],mount,10)
  return [waist, vials.finish(ctx,'VenomVials')]


def build(ctx):
  source = bodySurface([ctx.body])
  parts = [
    suit(ctx,source),
    part(ctx,'Leg','Venom Archer spiral tights',[tights(ctx,source),flaps(ctx)]),
    part(ctx,'Hand','Venom Archer wrist guards',bracers(ctx)),
    part(ctx,'Foot','Venom Archer climbing boots',shoes(ctx)),
    part(ctx,'Back','Venom Archer barbed scales',shoulder(ctx)),
    part(ctx,'Belt','Venom Archer dart belt',equipment(ctx)),
    part(ctx,'Hair','Venom Archer firetip locks',locks(ctx)),
  ]
  preset=dict(name='Venom Archer', group='Gota Reborn', skin=13,
              hairColor='Jet black',pupilColor='Chartreuse',parts=[
    dict(category='Eyes', item='Monster 05 Viper'),
    dict(category='Mouth', item='06 Tense'),
    dict(category='Brow', item='13 Slit')])
  return parts,preset
