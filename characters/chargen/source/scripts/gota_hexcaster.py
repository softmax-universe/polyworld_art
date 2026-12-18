"""Modular Hexcaster costume for the shared GotA humanoid.

The orthographic A-pose concept is in source/gota/hexcaster. All shapes
below are authored in the rig's T bind space, facing negative Y.
"""

from math import cos, sin, pi, tau

import bmesh
from mathutils import Vector

from gota_common import duplicate, mesh, part, smooth


# Matte material blocks. The argyle and sock stripes are changes of material
# at actual face boundaries, so they deform with the fabric without UVs.
INK = '#2d2436'
DARK = '#211b2c'
ROSE = '#cb246c'
IVORY = '#ffeeda'
CREAM = '#f4dcc6'
GOLD = '#f8c159'
EMERALD = '#09c67a'
WOOD = '#f3bf7a'
SIDES = [(-1, 'Right'), (1, 'Left')]


def between(first, second, frac):
  if frac <= 0:
    return {first: 1}
  if frac >= 1:
    return {second: 1}
  return {first: 1-frac, second: frac}


def torso_weight(z):
  if z < 1.29:
    return between('Hips', 'Spine', (z-1.07)/.22)
  if z < 1.52:
    return between('Spine', 'Spine1', (z-1.29)/.23)
  return between('Spine1', 'Spine2', (z-1.52)/.18)


def form(ctx, name, rings, colors, bone, paint=None, angle=50, caps=True):
  """Loft an ordered series of closed cross sections with shared seams."""
  n = len(rings[0])
  verts, faces, shades = [], [], []
  for row, ring in enumerate(rings):
    assert len(ring) == n
    start = len(verts)
    verts.extend(ring)
    if row:
      for i in range(n):
        j = (i+1)%n
        faces.append((start-n+i, start-n+j, start+j, start+i))
        shades.append(paint(row-1, i) if paint else 0)
  if caps:
    faces += [tuple(reversed(range(n))), tuple(range(start, start+n))]
    shades += [0, 0]
  if isinstance(bone, str):
    obj = mesh(ctx, name, verts, faces, colors, bone=bone)
  else:
    obj = mesh(ctx, name, verts, faces, colors, weights=[bone(*p) for p in verts])
  for p, shade in zip(obj.data.polygons, shades):
    p.material_index = shade
  return smooth(obj, angle)


def jewel(ctx, name, x, y, z, radius, bone, incline=0):
  """Raised, bevel-set emerald cut to a square turned 45 degrees."""
  rings = []
  for size, depth in [(1, -.025), (1, .004), (.86, .012), (.24, .042)]:
    ring = []
    for i in range(4):
      a = pi/2*i
      h = radius*size*cos(a)
      ring.append((x + radius*size*sin(a), y-depth + incline*h, z+h))
    rings.append(ring)
  obj = form(ctx, name, rings, [GOLD, EMERALD, '#06dd82', '#06a66b'], bone,
             lambda r, i: 0 if r < 2 else [1, 3, 1, 2][i], 1)
  obj.data.polygons[-1].material_index = 2
  return obj


def jacket(ctx):
  """Fitted double-point waist, elbow-length puffs and narrow inner sleeves."""
  panels = []
  n = 24
  for z, rx, ry, accent in [
      (1.394, .298, .247, 1), (1.414, .303, .251, 1),
      (1.483, .230, .201, 0), (1.562, .228, .206, 0),
      (1.753, .254, .237, 0), (1.857, .289, .225, 0),
      (1.912, .222, .184, 0), (1.958, .142, .151, 0),
      (2.027, .129, .134, 0)]:
    ring = []
    for i in range(n):
      a = tau*i/n
      # Two waist peaks at the front, swept to a clean edge at the sides.
      drop = max(0, 1-abs(min(i, n-i)-2)/2) * .117 * accent
      ring.append((rx*sin(a), -ry*cos(a), z-drop))
    panels.append(ring)
  pieces = [form(ctx, 'Doublet', panels, [INK, GOLD], lambda x,y,z:torso_weight(z),
                 lambda r,i: int(r == 0))]
  # Keep the doublet closed above the game's shared waist seam even
  # when the cropped pointed hem is paired with another hero's pants.
  lining = [[(rx*sin(tau*i/16),-ry*cos(tau*i/16),z) for i in range(16)]
            for z,rx,ry in [(1.188,.218,.128), (1.253,.234,.150),
                            (1.369,.217,.171), (1.469,.211,.162)]]
  pieces.append(form(ctx, 'WaistLining', lining, [INK],
                     lambda x,y,z:torso_weight(z)))
  for i, (z, y, tilt) in enumerate([(1.769, -.243, .05), (1.610, -.225, -.12),
                                     (1.457, -.232, .34)]):
    pieces.append(jewel(ctx, 'Clasp'+str(i), 0, y, z, .083,
                        lambda x,y,z:torso_weight(z), tilt))
  for sign, side in SIDES:
    def elbows(x,y,z):
      return between(side+'Arm', side+'ForeArm', (abs(x)-.603)/.174)
    rings = []
    for x, r in [(.284, .123), (.554, .116), (.657, .100), (.694,.096),
                 (.747,.100), (.865,.093), (.982,.078), (1.013,.075)]:
      rings.append([(sign*x, .015-r*cos(tau*i/14), 1.78+r*sin(tau*i/14))
                    for i in range(14)])
    pieces.append(form(ctx, 'FittedSleeve'+side, rings, [INK], elbows))
    puffs = []
    for x, r in [(.196,.087), (.235,.151), (.303,.202), (.396,.222),
                 (.496,.225), (.573,.194), (.638,.135), (.641,.095)]:
      puff = []
      for i in range(16):
        a = tau*i/16
        puff.append((sign*x, .013-r*cos(a), 1.792+r*sin(a)))
      puffs.append(puff)
    pieces.append(form(ctx, 'BalloonSleeve'+side, puffs, [ROSE, '#d82c76'],
                     side+'Arm', lambda row,i: int(i in (1, 6, 11, 14)), 27))
  return pieces


def gloves(ctx):
  """The glove shell follows the exact mitten curvature of the shared hand."""
  pieces = []
  for sign, side in SIDES:
    glove, = duplicate(ctx, 'Hand.'+side, 'Glove'+side, [IVORY])
    # Reuse the hand seam and weights with just enough thickness for a glove.
    for v in glove.data.vertices:
      v.co += .004*v.normal
    smooth(glove, 48)
    pieces.append(glove)
    cuffs = []
    for x, r in [(.817,.117), (.823,.137), (.853,.136),
                 (.992,.095), (1.010,.093), (1.024,.086)]:
      cuffs.append([(sign*x, .015-r*cos(tau*i/16), 1.78+r*sin(tau*i/16))
                    for i in range(16)])
    pieces.append(form(ctx, 'Gauntlet'+side, cuffs, [IVORY, CREAM],
                     side+'ForeArm', lambda r,i:int(r == 0 or r == 4), 44))
  return pieces


def breeches(ctx, sign, side):
  """Alternate the diagonal at each cell to lay out a true argyle weave."""
  vertices, faces, weights, checks = [], [], [], []
  n = 12
  rows = [(1.369, .124, .123, .108), (1.270, .16, .149, .145),
          (1.171, .182, .199, .175), (1.066, .191, .214, .186),
          (.958, .192, .223, .198), (.850, .194, .208, .203),
          (.772, .171, .175, .202), (.722, .117, .132, .202)]
  for row, (z, rx, ry, center) in enumerate(rows):
    for i in range(n):
      a = tau*i/n
      x = sign*max(-.009, center+rx*sin(a))
      y = .005-ry*cos(a)
      vertices.append((x, y, z))
      weights.append(between('Hips', side+'UpLeg', (1.254-z)/.278))
      if row:
        j = (i+1)%n
        a0, a1 = (row-1)*n+i, (row-1)*n+j
        b0, b1 = row*n+i, row*n+j
        if (row+i)%2:
          faces.extend([(a0, a1, b0), (a1, b1, b0)])
        else:
          faces.extend([(a0, a1, b1), (a0, b1, b0)])
        checks.extend([row%2, (row+1)%2])
  faces += [tuple(reversed(range(n))), tuple(range(len(vertices)-n, len(vertices)))]
  obj = mesh(ctx, 'Harlequin'+side, vertices, faces, [INK, IVORY], weights=weights)
  for p, mat in zip(obj.data.polygons, checks):
    p.material_index = mat
  return smooth(obj, 48)


def leggings(ctx):
  """Pleated garters divide the lozenge breeches from striped stockings."""
  items = []
  for sign, side in SIDES:
    items.append(breeches(ctx, sign, side))
    rings = []
    for z, r in [(.083,.061), (.174,.067), (.285,.071), (.452,.092),
                 (.560,.099), (.617,.105), (.727,.109), (.784,.107)]:
      rings.append([(sign*(.201+r*sin(tau*(i+.5)/20)), -r*cos(tau*(i+.5)/20),
                     z) for i in range(20)])
    items.append(form(ctx, 'Stocking'+side, rings, [DARK, IVORY],
                       lambda x,y,z: between(side+'Leg',side+'UpLeg',(z-.50)/.13),
                       lambda row, i: ((i+1)//2)%2))
    pleats = []
    for z, r, depth in [(.624,.122,.010), (.637,.153,.018), (.658,.154,.016),
                        (.740,.126,.011), (.756,.113,.009)]:
      ring = []
      for i in range(20):
        a = tau*i/20
        rr = r + (-1 if i%2 else 1)*depth
        ring.append((sign*(.201+rr*sin(a)), -rr*cos(a), z+.008*(i%2)))
      pleats.append(ring)
    items.append(form(ctx, 'Garter'+side, pleats, [IVORY], side+'UpLeg', angle=30))
  return items


def footwear(ctx):
  """Taper the toe of the slipper while maintaining a flat sole on Z=0."""
  items = []
  for sign, side in SIDES:
    def soles(x, y, z):
      return between(side+'Foot', side+'ToeBase', (-y-.089)/.16)
    rings = []
    for z, rx, yfront, yback in [
        (0,.109,-.256,.099), (.021,.112,-.261,.103), (.042,.111,-.258,.102),
        (.086,.106,-.217,.099), (.129,.099,-.145,.092), (.182,.088,-.095,.083),
        (.193,.087,-.093,.081)]:
      ring = []
      for i in range(16):
        a = tau*i/16
        y = (yfront+yback-(yback-yfront)*cos(a))/2
        ring.append((sign*(.201+rx*sin(a)), y, z))
      rings.append(ring)
    shoe = form(ctx, 'Slipper'+side, rings, [INK, DARK], soles, lambda r,i: int(r==0))
    items.append(shoe)
    # Nest a dark liner inside the striped socks for higher trouser hems.
    shaft = [[(sign*(.201+r*sin(tau*i/12)), -r*cos(tau*i/12), z)
              for i in range(12)] for z,r in [(.145,.048),(.249,.052)]]
    items.append(form(ctx, 'AnkleLining'+side, shaft, [DARK], side+'Leg'))
    items.append(jewel(ctx, 'ShoeClasp'+side, sign*.201, -.142, .171, .065,
                        side+'Foot', .775))
  return items


def ruff(ctx):
  """Pleated standing collar with a wide hollow fan behind the hair.

  The front softens into a narrow neck flounce. Every alternate radial
  spoke is recessed to keep the accordion folds legible at game scale.
  """
  # Cross sections go from the throat out around the head to the crown.
  outer = [(0,-.369,1.848), (.104,-.397,1.858), (.232,-.373,1.873),
           (.353,-.340,1.897), (.480,-.204,1.924), (.562,.002,1.976),
           (.666,.145,2.057), (.720,.224,2.170), (.757,.271,2.299),
           (.770,.475,2.430), (.773,.522,2.587), (.748,.567,2.730),
           (.692,.591,2.868), (.619,.603,3.001), (.517,.581,3.135),
           (.411,.557,3.221), (.277,.526,3.275), (.131,.507,3.309),
           (0,.502,3.321)]
  inside = [(0,-.151,2.020), (.05,-.149,2.017), (.101,-.139,2.015),
            (.135,-.118,2.010), (.160,-.063,2.005), (.173,.028,2.004),
            (.210,.093,2.012), (.271,.172,2.063), (.348,.302,2.175),
            (.389,.432,2.312), (.418,.526,2.464), (.415,.552,2.574),
            (.387,.567,2.660), (.359,.564,2.727), (.327,.553,2.810),
            (.264,.525,2.880), (.189,.505,2.935), (.10,.476,2.961),
            (0,.457,2.977)]
  outer = [Vector(p) for p in outer]
  inside = [Vector(p) for p in inside]
  rings = []
  for depth, t in [(0,0), (0,.97), (.016,1), (.102,1), (.102,.0)]:
    ring = []
    for sign, series in [(1,range(36)), (-1,range(36,0,-1))]:
      for j in series:
        idx, mid = divmod(j,2)
        if mid:
          a = inside[idx].lerp(inside[idx+1],.5)
          b = outer[idx].lerp(outer[idx+1],.5)
        else:
          a, b = inside[idx].copy(), outer[idx].copy()
        w = max(0,min(1,(j-10)/11))
        # Inset the inner fan behind the temples, leaving a notch for
        # the rear hair mass. Only the turned hem reaches full depth.
        a = a.lerp(b,.46*w)
        def clearance(x,z):
          return .592 - max(0,x-.25)**2*1.10 - max(0,z-2.95)*.429
        a.y += w*(clearance(a.x, a.z)-a.y)
        b.y += w*(clearance(b.x, b.z)-b.y)
        b.y -= max(0, min(1, (j-10)/8))*.032
        p = a.lerp(b,t)
        crease = (.056 + .01*min(1,j/16)) * (.24+.76*t) * mid
        # At the base the folds dip up and down. Behind the head they
        # progress in depth instead, preserving a narrow profile.
        blend = max(0,min(1,(j-6)/10))
        p.y += depth + blend*crease
        p.z -= depth*(1-blend)*.36
        p.x -= blend*mid*.022*t*(p.x/.762)
        p.z += (1-blend)*crease - blend*mid*.032*t*max(0, min(1,(j-20)/9))
        p.x *= sign
        ring.append(tuple(p))
    rings.append(ring)
  fan = form(ctx, 'PaperRuff', rings, [IVORY, GOLD, CREAM], 'Head',
             lambda r,i: 1 if r==1 and min(i,71-i)<8 else 2 if r==2 else 0,
             angle=12, caps=False)
  # Bridge the rim inside the neck explicitly to keep the hollow center.
  bm = bmesh.new()
  bm.from_mesh(fan.data)
  bm.verts.ensure_lookup_table()
  n = len(rings[0])
  last = (len(rings)-1)*n
  for i in range(n):
    j = (i+1)%n
    bm.faces.new([bm.verts[k] for k in (last+i,last+j,j,i)])
  bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
  bm.to_mesh(fan.data)
  bm.free()
  # An inner row of fan pleats flares down over the shoulder blades.
  folds = []
  for i in range(25):
    a = (i/24-.5)*1.96
    x = .772*sin(a)
    y = .650 + .061*(i%2) - .140*sin(a)**2
    z = 2.450 - .155*sin(a)**2 - .039*(i%2)*cos(a)
    x0 = .351*sin(a)
    y0 = .231*cos(a)+.072
    z0 = 1.901+.068*cos(a)
    # A curved backing cup follows the nape before the upper fan flares.
    xm = .464*sin(a)
    ym = .554 + .054*(i%2) - .151*sin(a)**2
    zm = 2.157 - .105*sin(a)**2
    folds.append([(x0,y0,z0), (xm,ym,zm), (x,y,z), (x,y-.071,z),
                  (xm,ym-.071,zm), (x0,y0-.071,z0)])
  rear = form(ctx, 'RearRuff', folds, [IVORY], 'Head', angle=1, caps=False)
  # The non-planar end of each pleat has a bent profile, so split the
  # cap at the bend to keep its triangles outside the adjoining folds.
  bm = bmesh.new()
  bm.from_mesh(rear.data)
  bm.verts.ensure_lookup_table()
  for start in (0,(len(folds)-1)*6):
    for corners in [(0,1,4,5), (1,2,3,4)]:
      bm.faces.new([bm.verts[start+i] for i in corners])
  bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
  bm.to_mesh(rear.data)
  bm.free()
  return [fan,rear]


def tail(ctx, sign, side):
  """The split lining rolls away from the velvet at the end of each tail.

  Path keys mark the outside and inside seams in the front elevation.
  A depth spline carries them behind the leg and inward through the curl.
  """
  # Outer x,z, inner x,z and depth. The ribbon has a shallow lens section.
  stations = [
     (.224,1.445,.024,1.392,.116),
     (.303,1.324,.100,1.294,.152),
     (.414,1.157,.222,1.098,.205),
     (.529,.984,.338,.928,.237),
     (.643,.789,.440,.818,.281),
     (.752,.548,.540,.694,.339),
     (.774,.349,.645,.422,.391),
     (.613,.143,.604,.271,.329),
     (.414,.195,.495,.281,.224),
     (.359,.332,.455,.328,.168),
     (.487,.441,.492,.354,.177),
     (.585,.386,.537,.331,.241),
     (.567,.292,.546,.303,.244)]
  rings = []
  for j,(xo,zo,xi,zi,cy) in enumerate(stations):
    depth = [.078,.090,.106,.110,.117,.125,.110,.063,.044,.044,.038,.028,.017][j]
    ring = []
    for i in range(10):
      a = tau*i/10
      blend = .5-.5*cos(a)
      q = [.019,-.071,-.110,-.144,-.148,-.150,-.080,-.046,.009,.062,.007,-.028,-.031][j]
      x = xo+(xi-xo)*blend
      z = zo+(zi-zo)*blend
      y = cy-depth*sin(a) + q*(blend-.5)
      ring.append((sign*x,y,z))
    rings.append(ring)
  def color(r,i):
    if r>=6:
      return 1
    if r==5:
      return 0 if i in (0,9) else 1
    return 1 if i in (2,3,4,5,6) else 0
  def lift(x,y,z):
    # Keep the root pinned at the belt. A small share of torso pitch
    # lifts the hanging spirals away from the floor in a deep crouch.
    t = max(0, min(1, (1.39-z)/.774))
    return between('Hips', 'Spine2', .33*t*t*(3-2*t))
  obj = form(ctx, 'Swallowtail'+side, rings, [INK, ROSE], lift, color, 40)
  obj.data.polygons[-1].material_index = 1
  return obj


def belt(ctx):
  """A removable tail belt with two tucked wooden marionette handles."""
  items = []
  band = [[(.243*sin(tau*i/24), -.215*cos(tau*i/24), z)
            for i in range(24)] for z in (1.453,1.514)]
  items.append(form(ctx,'Sash',band,[INK],'Spine'))
  for sign, side in SIDES:
    items.append(tail(ctx, sign, side))
    # Tapered light hardwood control sticks meet at the bottom, with a
    # turned spherical grip and dark retaining loop for each.
    rings = []
    for t, r in [(0,.013),(.009,.019),(.255,.018),(.261,.018),
                  (.264,.034),(.268,.035),(.307,.035),(.313,.018),
                  (.365,.018),(.370,.028),(.382,.042),(.404,.048),
                  (.428,.042),(.445,.025),(.451,.009)]:
      ring=[]
      for i in range(12):
        a = tau*i/12
        ring.append((sign*(.024+t*.252+r*.968*sin(a)), .264+r*cos(a),
                     1.166+t*.968-r*.252*sin(a)))
      rings.append(ring)
    items.append(form(ctx, 'ControlRod'+side, rings, [WOOD, INK], 'Spine',
                 lambda row,i: int(3<=row<=6), 50))
  return items


def build(ctx):
  """Fit independent parts while retaining the game's shared face decals."""
  parts = [
    part(ctx, 'Chest', 'Hexcaster doublet', jacket(ctx), hides=['GotaSkinUpper']),
    part(ctx, 'Leg', 'Hexcaster harlequin breeches', leggings(ctx)),
    part(ctx, 'Foot', 'Hexcaster stage slippers', footwear(ctx)),
    part(ctx, 'Hand', 'Hexcaster silk gloves', gloves(ctx),
         hides=['Hand.Left', 'Hand.Right']),
    part(ctx, 'Belt', 'Hexcaster swallowtails', belt(ctx)),
    part(ctx, 'Back', 'Hexcaster fan ruff', ruff(ctx))]
  from hexcaster_hair import head
  parts.extend(head(ctx))
  preset = dict(name='Hexcaster', group='Gota Reborn', pose='A_TPose',
                skin=17, hairColor='Violet', pupilColor='Green', parts=[
                    dict(category='Eyes', item='08 Sly'),
                    dict(category='Mouth', item='16 Sly grin'),
                    dict(category='Brow', item='14 Cocky')])
  return parts, preset
