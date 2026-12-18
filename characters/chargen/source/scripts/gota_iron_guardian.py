"""Iron Guardian's six interchangeable foundry pieces on the GotA body.

Run with gota_common.py -- iron_guardian. The approved 35 degree A-pose
sheet uses 253.5 pixels per unit; sleeves are authored in the shared T rest.
"""
from math import pi, sin, cos, tau, radians
from mathutils import Vector, Matrix
from gota_common import mesh, part, smooth
from clothes import material

Colors = {
  'iron': '#504142', 'rim': '#635353', 'rivet': '#75625e',
  'soot': '#382e30', 'grille': '#8e3922', 'fire': '#ff7819',
  'apron': '#882d29', 'lining': '#71221f', 'hem': '#efbc85',
  'trouser': '#573a2c', 'wrap': '#9d302b', 'wrapEdge': '#862327',
  'skin': '#b87a4d',  # Authoring default. Runtime skin follows the wearer.
}


def mix(first, second, amount):
  """Linear bone transition, clamped at each support ring."""
  if amount <= 0:
    return {first: 1}
  if amount >= 1:
    return {second: 1}
  return {first: 1-amount, second: amount}


class Shell:
  """Loft ordered profile rings directly into a skinned module."""
  def __init__(self):
    self.verts, self.weights, self.faces, self.shades = [], [], [], []

  def face(self, indices, shade):
    self.faces.append(indices)
    self.shades.append(shade)

  def loft(self, rows, shade, skin, loop=False):
    """Connect closed rings, using a return profile for hollow shapes."""
    start = len(self.verts)
    n = len(rows[0])
    for r, row in enumerate(rows):
      assert len(row) == n
      for i, point in enumerate(row):
        self.verts.append(point)
        self.weights.append(skin(point) if callable(skin) else {skin: 1})
        if r or loop:
          a = start + ((r-1) % len(rows)) * n
          b = start + r * n
          j = (i+1) % n
          self.face((a+i, a+j, b+j, b+i),
                    shade(i, r) if callable(shade) else shade)
    if not loop:
      end = len(self.verts)
      cap = shade(0, 0) if callable(shade) else shade
      self.face(tuple(reversed(range(start, start+n))), cap)
      self.face(tuple(range(end-n, end)), cap)

  def ring(self, profile, origin, shade, skin, n=16, axis='Z', loop=False):
    x, y, z = origin
    def point(t, r, a):
      u, v = r*cos(a), r*sin(a)
      if axis == 'X':
        return x+t, y+u, z+v
      if axis == 'Y':
        return x+u, y+t, z+v
      return x+u, y+v, z+t
    self.loft([[point(t, r, i*tau/n) for i in range(n)]
               for t, r in profile], shade, skin, loop)

  def stud(self, origin, radius, direction, shade, skin, axis='Y'):
    """Domed rivet cheek and a flattened central face."""
    profile = [(direction*radius*d, radius*r)
               for d, r in [(-.2, .94), (.12, 1), (.43, .82), (.6, .46)]]
    self.ring(profile, origin, shade, skin, 12, axis)

  def finish(self, ctx, name, angle=42):
    palette = list(dict.fromkeys(self.shades))
    obj = mesh(ctx, name, self.verts, self.faces,
               [material(ctx.prefix+c, Colors[c]) for c in palette],
               weights=self.weights)
    for face, shade in zip(obj.data.polygons, self.shades):
      face.material_index = palette.index(shade)
    return smooth(obj, angle)


def trunk(p):
  z = p[2]
  if z < 1.34:
    return mix('Hips', 'Spine', (z-1.16)/.18)
  if z < 1.52:
    return mix('Spine', 'Spine1', (z-1.34)/.18)
  return mix('Spine1', 'Spine2', (z-1.52)/.17)


def furnace(ctx):
  """A vented kiln with a rolled edge and curved shoulder braces."""
  kiln, bands, harness = Shell(), Shell(), Shell()
  # Six windows face forward. Thin iron staves separate the fired panels.
  angles = [tau*i/12+a for i in range(12)
            for a in (-.177, 0, .177, pi/12)]
  kiln.loft([[(rx*sin(a), -ry*cos(a), z) for a in angles]
             for z,rx,ry in [(1.19,.35,.35),(1.45,.35,.35),(1.72,.36,.364)]],
            lambda i,r: 'fire' if r and i%4 < 2 else 'grille', trunk)
  for z, h, arch in [(1.454,.142,0), (1.729,.187,.071)]:
    def hoop(r,dz):
      return [(r*sin(a), -r*cos(a), z+dz-arch*sin(a)**2)
              for a in (i*tau/32 for i in range(32))]
    bands.loft([hoop(r,dz) for r,dz in
                [(.314,-h/2),(.397,-h/2),(.406,.008-h/2),
                 (.406,h/2-.008),(.397,h/2),(.314,h/2)]],
               'iron',trunk,loop=True)
    for side in [-1,1]:
      bands.stud((0,side*.405,z),.057,side,'rivet',trunk)

  for side in [-1,1]:
    # An arched shoulder over each arm, anchored by a yoke front and back.
    rows = []
    for i in range(15):
      a = i*pi/14
      row = []
      for w,t in [(-.064,-.064),(.064,-.064),(.064,.04),(-.064,.04)]:
        row.append((side*(.303+.018*sin(a)+w),
                    -(.348+t)*cos(a),
                    1.714+(.259+t)*sin(a)-w*.32*sin(a)))
      rows.append(row)
    harness.loft(rows,'iron','Spine2')
    # A shallow inner lining closes the yoke above the armhole.
    harness.loft([[(side*x,-.305*cos(i*tau/24),
                    1.754+.194*sin(i*tau/24)) for i in range(24)]
                  for x in [.262,.342]],'soot','Spine2')
    for sign in [-1,1]:
      harness.ring([(-.068,.093),(.058,.093),(.064,.086)],
                   (side*.300,sign*.324,1.72),'iron','Spine2',16,'Y')
      harness.stud((side*.300,sign*.387,1.72),.057,sign,'rivet','Spine2')
    # The rim follows the shoulder, leaving the armpit free to pivot.
    bone = 'LeftArm' if side==1 else 'RightArm'
    harness.ring([(side*d,r) for d,r in [
      (.296,.058),(.296,.156),(.368,.181),(.417,.16),(.428,.14),(.428,.05)]],
      (0,.015,1.78),'iron',bone,16,'X',loop=True)
  return [kiln.finish(ctx,'Firebox'), bands.finish(ctx,'Hoops'),
          harness.finish(ctx,'Yokes')]


def smithArms(ctx):
  """Taper thicker upper arms back into the shared forearm at the elbow."""
  arms=Shell()
  for side,name in [(-1,'Right'),(1,'Left')]:
    def weight(p):
      return mix(name+'Arm',name+'ForeArm',(abs(p[0])-.605)/.155)
    arms.ring([(side*x,r) for x,r in [
      (.296,.071),(.338,.118),(.434,.116),(.526,.118),(.582,.114),
      (.64,.106),(.686,.097),(.722,.088),(.75,.077),(.781,.062)]],
      (0,.015,1.78),'skin',weight,16,'X')
  return arms.finish(ctx,'SmithArms',55)


def flues(ctx):
  """Twin canted stacks with rolled tops and three inset orange ports."""
  obj = Shell()
  def support(p):
    return mix('Spine2','Head',.89*(p[2]-1.72)/.41)
  for side in [-1,1]:
    def at(x, y, z):
      up = z-1.77
      return (side*(.203+x+.104*up), .312+y+.39*up, z)
    def rim(z, w, d, cut):
      return [at(x,y,z) for x,y in [
        (-w+cut,-d),(w-cut,-d),(w,-d+cut),(w,d-cut),
        (w-cut,d),(-w+cut,d),(-w,d-cut),(-w,-d+cut)]]
    obj.loft([rim(1.72,.106,.118,.015),rim(2.128,.100,.114,.015)],
             'iron',support)
    obj.loft([rim(2.087,.129,.124,.016),rim(2.093,.14,.136,.018),
              rim(2.163,.14,.136,.018),rim(2.17,.129,.124,.016),
              rim(2.17,.087,.083,.012),rim(2.135,.087,.083,.012)],
             lambda i,r: 'soot' if r in (0,5) else 'rim',support)
    for x in [-.051,0,.051]:
      obj.loft([[at(x+dx,dy,z) for dx,dy in
                 [(-.011,.110),(.011,.110),(.011,.122),(-.011,.122)]]
                for z in [1.955,2.049]],'fire',support)
  return [obj.finish(ctx,'Chimneys',35)]


def breeches(ctx):
  obj = Shell()
  obj.loft([[(w*sin(i*tau/20),-d*cos(i*tau/20),z) for i in range(20)]
            for z,w,d in [(.936,.285,.15),(1.043,.301,.177),
                          (1.192,.318,.226),(1.29,.329,.25)]],
           'trouser',trunk)
  for side,name in [(-1,'Right'),(1,'Left')]:
    def leg(p):
      if p[2] < .82:
        return mix(name+'Leg',name+'UpLeg',(p[2]-.48)/.20)
      return mix(name+'UpLeg','Hips',(p[2]-.87)/.23)
    obj.loft([[(side*x+w*sin(i*tau/16),-d*cos(i*tau/16),z)
               for i in range(16)]
              for z,x,w,d in [(.18,.207,.109,.105),(.348,.247,.13,.131),
                              (.37,.257,.178,.183),(.422,.269,.22,.227),
                              (.482,.269,.223,.23),(.554,.265,.206,.206),
                              (.69,.247,.164,.162),(.853,.214,.132,.139),
                              (.992,.17,.136,.153),(1.106,.164,.15,.163)]],
             'trouser',leg)
  return [obj.finish(ctx,'Breeches',59)]


def apron(ctx):
  """Flared leather apron flaps with angular trim built into the topology."""
  belt,cloth = Shell(), Shell()
  belt.ring([(1.13,.298),(1.13,.398),(1.138,.406),(1.266,.406),
             (1.274,.398),(1.274,.298)],(0,0,0),'iron',trunk,32,loop=True)
  for sign in [-1,1]:
    belt.stud((0,sign*.405,1.202),.057,sign,'rivet',trunk)
  def drape(point):
    x,y,z = point
    # Keep the front apron over the raised thigh. The rear stays close to
    # the pelvis, allowing the bent calf to pass beneath the back hem.
    bias = max(0,min(1,(x+.062)/.124))
    rear = max(0,min(1,(y-.14)/.21))
    front = max(0,min(1,(-y+.027)/.35))
    drop = max(0,min(1,(1.141-z)/.566))
    k = max(0,min(.94,(1.141-z)*5.0)) * (1-.454*rear)
    k += .018*drop*front+.046*drop*max(0,min(1,(y+.04)/.22))
    knee = min(k, .576*(drop**1.605)*front)
    return {'Hips':1-k, 'LeftUpLeg':(k-knee)*bias,
            'RightUpLeg':(k-knee)*(1-bias),
            'LeftLeg' if x>0 else 'RightLeg':knee}
  def lining(point):
    x,y,z=point
    bias=max(0,min(1,(x+.16)/.32))
    knee=max(0,(1.14-z)*1.20)
    if y>0:
      rear=max(0,min(.55,(1.14-z)*2.85))
      return {'Hips':1-rear, 'LeftUpLeg':rear*bias,'RightUpLeg':rear*(1-bias)}
    return {'Hips':1-knee, 'LeftLeg':knee*bias,'RightLeg':knee*(1-bias)}
  for side in [-1,1]:
    # Central underflap, placed behind the slit on each side.
    span=.161 if side>0 else .187
    cloth.loft([[(x, side*(d-.03*(x/.20)**2+dy), z) for x,dy in
                 [(-span,-.014),(span,-.014),(span,0),(0,.019),(-span,0)]]
                for z,d in [(1.175,.303),(.91,.330),(.70,.352)]],
               'lining',lining)
    # Rings follow the hem chevrons. The two stripe columns follow the
    # outer edges all the way to the waistband, avoiding floating trim.
    grid = []
    for r in range(10):
      row=[]
      u=.052 if r%2 and r<7 else .005
      width=.038
      offsets=[0,.095]+[.095+i*(1-.190)/20 for i in range(1,20)]+[.905,1]
      offsets[1:2]=[u,u+width]
      offsets[-2:-1]=[1-u-width,1-u]
      for j,f in enumerate(offsets):
        t = [0,.17,.32,.46,.595,.72,.81,.918,.988,1][r]
        if r in [7,8] and 3<=j<=21:
          t-=.072*(.5-.5*cos((j-2)*pi/2))
        a=.211+.102*t
        f-=.035*sin(tau*f)*t
        theta=a+f*(pi-2*a)
        x=side*(.347+.205*t)*sin(theta)
        y=-(.336+.062*t)*cos(theta)
        if y>0:
          # Extra ease over the back of a bent knee.
          x*=1+.046*t*t*sin(2*theta)**2
          y*=1+.077*t*t*sin(2*theta)**2
        z=1.175-.602*t+.021*sin(theta)**2
        row.append((x,y,z))
      grid.append(row)
    # Return down the reverse side, providing thickness along the hem and slit.
    first=len(cloth.verts)
    rows=len(grid)
    cols=len(grid[0])
    def vertex(layer, i, j):
      return first+(layer*rows+i)*cols+j
    for layer in range(2):
      f=1-layer*.026
      for i,row in enumerate(grid):
        for j,(x,y,z) in enumerate(row):
          point=(x*f,y*f,z)
          cloth.verts.append(point)
          cloth.weights.append(drape(point))
          if i and j:
            idx=vertex(layer,i,j)
            edge=j in [2,cols-2] or (i==rows-2 and 2<j<cols-2)
            cloth.face((idx-cols-1,idx-cols,idx,idx-1),
                       'lining' if layer else 'hem' if edge else 'apron')
    for j in [0,cols-1]:
      for i in range(1,rows):
        cloth.face((vertex(0,i-1,j),vertex(0,i,j),vertex(1,i,j),
                    vertex(1,i-1,j)),'lining')
    for i in [0,rows-1]:
      for j in range(1,cols):
        cloth.face((vertex(0,i,j-1),vertex(0,i,j),vertex(1,i,j),
                    vertex(1,i,j-1)),'lining')
  return [belt.finish(ctx,'Belt'),cloth.finish(ctx,'SplitApron',48)]


def clogs(ctx):
  """Flattened soles, rounded cast toe, tapered greave and side pivot."""
  obj = Shell()
  for sign, leg in [(-1,'Right'),(1,'Left')]:
    def boot(p):
      return mix(leg+'Foot',leg+'Leg',(p[2]-.17)/.147)
    for profile,c in [
      ([(0,.277,.213,.24,-.057),(.009,.277,.221,.248,-.057),
        (.062,.277,.221,.248,-.057),(.067,.277,.217,.245,-.057)],'soot'),
      ([(.056,.277,.213,.239,-.057),(.102,.277,.211,.233,-.052),
        (.166,.277,.201,.202,-.028),(.198,.277,.186,.177,-.006),
        (.218,.277,.15,.163,0)],'iron'),
      ([(.163,.272,.19,.18,0),(.22,.266,.182,.174,0),
        (.232,.264,.18,.166,0),(.236,.264,.153,.151,0),
        (.408,.248,.149,.148,0)],'iron')]:
      obj.loft([[(sign*x+w*sin(i*tau/20),y-d*cos(i*tau/20),z)
                 for i in range(20)] for z,x,w,d,y in profile],c,boot)
    obj.stud((sign*.48,.014,.134),.062,sign,'rim',leg+'Foot','X')
  return [obj.finish(ctx,'IronClogs',49)]


def gauntlet(ctx):
  """Right hand bindings and one flared, articulated left gauntlet."""
  wraps, cuff, fist = Shell(), Shell(), Shell()
  for i in range(4):
    d=.66+i*.077
    r=.15-.005*i
    wraps.ring([(-d-u,v) for u,v in [
      (0,.062),(0,r-.011),(.014,r),(.071,r),(.086,r-.01),(.086,.06)]],
      (0,.015,1.78),lambda k,j: 'wrap' if j in (2,3) else 'wrapEdge',
      'RightForeArm',16,'X',loop=True)
  # The heavy bell droops slightly below the elbow-to-wrist axis.
  def bell(profile, color, n=24):
    rows=[]
    for t,r in profile:
      z=1.78-.226*(t-.667)
      rows.append([(t+.029+.224*r*sin(i*tau/n),.015+r*cos(i*tau/n),
                    z+r*sin(i*tau/n)) for i in range(n)])
    cuff.loft(rows,color,'LeftForeArm',loop=True)
  bell([(.642,.05),(.642,.184),(.658,.194),(.723,.194),
        (.743,.181),(.886,.245),(.89,.269),(.906,.281),
        (.993,.289),(1.005,.278),(1.005,.05)],
       lambda i,r: 'iron' if r==5 else 'rim' if r in [3,8] else 'soot')
  bell([(.992,.05),(.992,.266),(1.097,.183),(1.097,.05)],
       lambda i,r: 'fire' if r==2 and i%3 in (0,1) else 'grille',48)
  bell([(1.084,.06),(1.084,.192),(1.093,.201),(1.109,.201),
        (1.117,.19),(1.117,.06)],'soot')
  # A dark underglove supports two rows of knuckle plates around the fist.
  pivot=Vector((1.229,.015,1.639))
  turn=Matrix.Rotation(-.23,3,'Y') @ Matrix.Rotation(-.95,3,'Z')
  def wrist(p):
    # The bell extends past the wrist, supporting the base of the fist.
    return mix('LeftForeArm','LeftHand',.48*(p[0]-1.11)/.22)
  def padded(center, size, rot, c):
    matrix = Matrix.Rotation(rot,3,'X')
    u,v,w=size
    corners=[(-v,-w*.60),(-v*.64,-w),(v*.64,-w),(v,-w*.60),
             (v,w*.60),(v*.64,w),(-v*.64,w),(-v,w*.60)]
    rows=[]
    for x,k in [(-1,.53),(-.68,.90),(-.17,1),(.56,.98),(.91,.76),(1,.48)]:
      rows.append([pivot+turn@(Vector(center)+matrix@Vector((x*u,y*k,z*k)))
                   for y,z in corners])
    fist.loft(rows,c,wrist)
  padded((-.024,0,0),(.13,.147,.133),0,'soot')
  for i in range(4):
    a=i-1.5
    for j in [-1,1]:
      padded((.059-.017*a*a,.079*a,.066*j),(.091,.04,.075-.007*a*a),0,
             'iron' if j<0 else 'rim')
  padded((-.026,-.119,-.03),(.095,.059,.079),radians(18),'rim')
  return [wraps.finish(ctx,'GrudgeWraps'),cuff.finish(ctx,'BellCuff'),
          fist.finish(ctx,'Knuckles',58)]


def build(ctx):
  """Keep the six modules interchangeable without changing shared presets."""
  from gota_iron_guardian_face import expressions
  expressions(ctx)
  arms=smithArms(ctx)
  chest=part(ctx,'Chest','Iron Guardian furnace',furnace(ctx)+[arms])
  chest['skinNodes']=[arms.name]
  parts = [
    chest,
    part(ctx,'Back','Iron Guardian flues',flues(ctx)),
    part(ctx,'Belt','Iron Guardian smith apron',apron(ctx)),
    part(ctx,'Leg','Iron Guardian breeches',breeches(ctx)),
    part(ctx,'Foot','Iron Guardian clogs',clogs(ctx)),
    part(ctx,'Hand','Iron Guardian bell and wraps',gauntlet(ctx),
         hides=['Hand.Left'])
  ]
  preset = dict(name='Iron Guardian',group='Gota Reborn',pose='A_TPose',
                skin=1,hairColor='Chestnut',pupilColor='Amber',parts=[
    dict(category='Eyes',item='16 Determined'),
    dict(category='Brow',item='Iron Guardian stern'),
    dict(category='Mouth',item='Iron Guardian grin')])
  return parts, preset
