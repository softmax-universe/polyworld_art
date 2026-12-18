"""Sculpt the Venom Archer's swept hair on the common GotA head."""
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from gota_common import mesh, smooth


def locks(ctx):
    """Fit swept crown locks to the head and gather a side ponytail at the tie."""
    head = bpy.data.objects['Head'].data
    scalp = BVHTree.FromPolygons([v.co for v in head.vertices],
                                 [p.vertices[:] for p in head.polygons])
    centre = Vector((0, .015, 2.50))
    tie = Vector((0, .46, .89)).normalized()
    across = Vector((1, 0, 0))
    forward = tie.cross(-across)
    points, faces, shades = [], [], []

    def ring(p, u, v, segments, shade, last=None):
        start = len(points)
        for i in range(segments):
            a = math.tau * i / segments
            points.append(p + u * math.cos(a) + v * math.sin(a))
            if last is not None:
                j = (i + 1) % segments
                faces.append((last + i, last + j, start + j, start + i))
                shades.append(shade)
        return start

    def close(start, segments, shade):
        faces.append(tuple(range(start, start + segments)))
        shades.append(shade)

    def surface(direction):
        p = scalp.ray_cast(centre, direction)[0]
        return p

    # Angular hairline at the temples, rounded nape. Sweep about the local
    # crown axis rather than world Z so the locks track the skull backwards.
    temples = [(0, -.51, 2.64), (.105, -.50, 2.70), (.224, -.48, 2.71),
               (.342, -.43, 2.72), (.427, -.33, 2.57), (.48, -.178, 2.43),
               (.495, .015, 2.30), (.447, .267, 2.20), (.30, .40, 2.26),
               (.115, .47, 2.14)]
    tips = temples + [(-x, y, z) for x, y, z in reversed(temples[1:])]
    meridians = []
    for x, y, z in tips:
        direction = Vector((x, y, z + (.060 if y < .05 else .02))) - centre
        theta = math.atan2(direction.x, direction.dot(forward))
        bearing = across * math.sin(theta) + forward * math.cos(theta)
        meridians.append((bearing, direction.angle(tie)))

    def radial(i, t):
        bearing, arc = meridians[i]
        a = arc * (1 - t)
        return bearing * math.sin(a) + tie * math.cos(a)

    # Continuous undershell visible between swept locks. The bottom edge
    # is buried just beneath the skin to avoid exposing it at the temples.
    n = len(tips)
    last = None
    for t, gap in [(.04, -.010), (.10, .023), (.20, .041), (.36, .040),
                   (.56, .037), (.76, .038), (.96, .039)]:
        start = len(points)
        for i in range(n):
            normal = radial(i, t)
            points.append(surface(normal) + normal * gap)
            if last is not None:
                j = (i + 1) % n
                faces.append((last + i, last + j, start + j, start + i))
                shades.append(0)
        if last is None:
            # Close below the surface through the centre of the head.
            points.append(centre)
            for i in range(n):
                faces.append((start + i, start + (i + 1) % n, start + n))
                shades.append(0)
        last = start
    close(last, n, 0)

    for i in range(n):
        shade = 1 if i % 3 != 1 else 2
        near = min(i, n-i) < 6
        last = None
        for t, ratio, depth in [(0, .09, .01), (.09, .44, .037),
                                (.2, .61, .055), (.34, .70, .061),
                                (.52, .76, .069), (.7, .75, .047),
                                (.85, .86, .041), (.97, .95, .048)]:
            normal = radial(i, t)
            p = surface(normal)
            before = surface(radial(i-1, t))
            after = surface(radial((i+1) % n, t))
            width = max(.005, ratio * (after - before).length * .5)
            if i == 0:
                width *= 1.44
            if not near and t <= .2:
                width *= 1.18
            side = (after - before).normalized()
            outward = (normal - side * normal.dot(side)).normalized()
            p += outward * (.007 if t < .12 else .019)
            last = ring(p, side * width, outward * depth * (1 if near else 1.18),
                        8, shade, last)
            if t == 0:
                close(last, 8, shade)
        close(last, 8, shade)

    # Oval bronze band around the ponytail base. A narrow rolled edge keeps
    # the band legible from above and shades continuously across its width.
    last = None
    tie_axis = Vector((0, .70, .714)).normalized()
    for length, radius in [(-.061, .216), (-.043, .236), (.031, .237),
                           (.047, .225), (.05, .201)]:
        p = Vector((.012, .248, 3.009)) + tie_axis * length
        last = ring(p, across * radius, tie_axis.cross(-across) * radius * .96,
                    14, 3, last)
        if length == -.061:
            close(last, 14, 3)
    close(last, 14, 3)

    # Independent tapered S-curves give the gathered ropes a different
    # silhouette from every side. The last few sections are vermilion.
    tails = [
        [(-.08, .275, 3.06, .045), (-.103, .344, 3.13, .080),
         (-.091, .41, 3.166, .093), (.0, .52, 3.15, .115),
         (.113, .62, 3.134, .112), (.19, .68, 3.08, .106),
         (.21, .725, 2.956, .103), (.225, .79, 2.825, .095),
         (.295, .843, 2.735, .088), (.30, .855, 2.64, .071),
         (.27, .82, 2.56, .048), (.215, .75, 2.53, .008)],
        [(-.054, .163, 3.130, .059), (-.045, .177, 3.194, .079),
         (.037, .268, 3.206, .096), (.15, .388, 3.198, .115),
         (.267, .50, 3.155, .117), (.354, .62, 3.126, .112),
         (.424, .74, 3.03, .102), (.488, .817, 2.95, .088),
         (.571, .861, 2.908, .078), (.658, .893, 2.843, .072),
         (.729, .84, 2.752, .063), (.707, .807, 2.698, .047),
         (.662, .762, 2.641, .009)],
        [(.012, .195, 3.149, .055), (.075, .226, 3.172, .089),
         (.178, .273, 3.144, .109), (.275, .39, 3.13, .119),
         (.376, .477, 3.078, .12), (.418, .54, 2.961, .113),
         (.491, .605, 2.861, .107), (.508, .66, 2.688, .103),
         (.651, .735, 2.616, .099), (.747, .759, 2.54, .082),
         (.753, .733, 2.458, .061), (.729, .664, 2.380, .040),
         (.676, .61, 2.337, .007)],
        [(.101, .289, 3.067, .062), (.158, .278, 3.134, .081),
         (.26, .294, 3.09, .101), (.37, .342, 3.036, .113),
         (.435, .395, 2.942, .112), (.46, .425, 2.806, .102),
         (.478, .420, 2.680, .095), (.521, .46, 2.581, .098),
         (.611, .490, 2.515, .090), (.681, .515, 2.439, .083),
         (.695, .535, 2.337, .072), (.662, .552, 2.233, .065),
         (.613, .521, 2.165, .038), (.548, .507, 2.149, .007)],
        [(.0, .358, 3.038, .073), (.13, .483, 3.072, .11),
         (.218, .575, 3.021, .115), (.313, .638, 2.912, .12),
         (.333, .668, 2.798, .103), (.37, .705, 2.67, .098),
         (.42, .746, 2.563, .09), (.483, .772, 2.473, .088),
         (.473, .765, 2.382, .076), (.416, .731, 2.307, .06),
         (.399, .681, 2.242, .035), (.443, .634, 2.207, .009)]
    ]
    for index, control in enumerate(tails):
        # Round the last four changes of direction with a corner-cutting
        # pass while retaining the original low-poly taper and end point.
        path = control[:-5]
        for j in range(len(control)-5, len(control)-1):
            middle = Vector(control[j])
            for k in (j-1, j+1):
                path.append(tuple(middle.lerp(Vector(control[k]), .28)))
        path.append(control[-1])
        last = axis = None
        vectors = [Vector(c[:3]) for c in path]
        for j, p in enumerate(vectors):
            tangent = (vectors[min(j+1, len(path)-1)] -
                       vectors[max(0, j-1)]).normalized()
            axis = axis or tangent.orthogonal().normalized()
            normal = tangent.cross(axis).normalized()
            axis = normal.cross(tangent)
            radius = path[j][-1]
            shade = 1 + (index % 2) if j <= (6, 6, 6, 7, 5)[index] else 4
            last = ring(p, axis * radius, normal * radius, 8, shade, last)
            if j == 0:
                close(last, 8, shade)
        close(last, 8, shade)

    obj = mesh(ctx, 'VenomLocks', points, faces,
               ['#241920', '#423038', '#36242a', '#ad5619', '#ec3921'],
               bone='Head')
    for face, shade in zip(obj.data.polygons, shades):
        face.material_index = shade
    smooth(obj, 82)
    return [obj]
