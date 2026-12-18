"""Frost Warden's skinned snow boots with petal gaiters and coral drawcords."""

import math

from mathutils import Vector

from gota_common import mesh, part, smooth


def build_boots(ctx):
    """Keep both boots in a single Foot selection, independent of leggings."""
    objects = []
    for side, direction in (('Left', 1), ('Right', -1)):
        center = direction * .220
        vertices, faces, shades, weights = [], [], [], []
        ivory, mint, coral, sole, tread, lining = range(6)
        colors = ['#fff1db', '#94dfcf', '#ff805d', '#3784a1', '#276c8e', '#efd9c3']

        def vertex(x, y, z):
            """Keep the toe box firm, with the boot shaft bending above the ankle."""
            ankle = min(1, max(0, (.28 - z) / .18 + max(0, -y - .18) * 4.2))
            knee = min(.62, max(0, (z - .434) * 3.7))
            influence = {side + 'Foot': ankle, side + 'Leg': 1 - ankle - knee,
                         side + 'UpLeg': knee}
            weights.append({k: v for k, v in influence.items() if v > 1e-6})
            vertices.append((x + center, y, z))
            return len(vertices) - 1

        def face(shade, indices):
            faces.append(tuple(indices))
            shades.append(shade)

        def link(a, b, shade):
            for i in range(len(a)):
                face(shade, (a[i-1], a[i], b[i], b[i-1]))

        # A single profile from tread to cuff lining. Squared-off toe sections
        # blend into a round calf. Each row stores height, width, front, rear,
        # superellipse power and the panel color leading up to the row.
        sections = [
            (0,    .181, .401, .145, .63, tread),
            (.012, .189, .410, .153, .63, tread),
            (.085, .181, .402, .150, .64, sole),
            (.092, .168, .390, .140, .66, sole),
            (.130, .174, .394, .142, .72, ivory),
            (.187, .165, .352, .144, .79, ivory),
            (.225, .154, .284, .145, .85, ivory),
            (.268, .143, .198, .147, .94, ivory),
            (.345, .136, .152, .143, 1,   ivory),
            (.445, .142, .150, .150, 1,   ivory),
            (.452, .170, .173, .173, 1,   lining),
            (.475, .188, .195, .195, 1,   ivory),
            (.529, .195, .205, .205, 1,   ivory),
            (.572, .185, .193, .193, 1,   ivory),
            (.600, .158, .170, .170, 1,   ivory),
            (.604, .112, .113, .113, 1,   ivory),
            (.552, .101, .102, .102, 1,   lining),
        ]
        rings = []
        for z, width, fore, aft, power, shade in sections:
            ring = []
            for i in range(16):
                angle = math.tau * i / 16
                u, v = math.sin(angle), -math.cos(angle)
                x = math.copysign(abs(u) ** power, u) * width
                y = (math.copysign(abs(v) ** power, v) * (fore + aft) + aft - fore) / 2
                ring.append(vertex(x, y, z))
            if rings:
                link(rings[-1], ring, shade)
            rings.append(ring)
        face(tread, reversed(rings[0]))
        face(lining, rings[-1])

        # Three traction ribs wrap the toe end and two protect the heel.
        for x, width, y, z, sign in [(0, .077, -.424, .137, -1),
                                    (-.111, .026, -.392, .11, -1),
                                    (.111, .026, -.392, .11, -1),
                                    (-.103, .032, .155, .105, 1),
                                    (.103, .032, .155, .105, 1)]:
            levels = []
            for h, shrink in [(0, 0), (z, .012)]:
                # Rise slightly inside the tread to avoid a coplanar sole face.
                levels.append([vertex(x + j * (width - .006 * h / z),
                                      y - sign * (depth + shrink), h if h or not depth else .008)
                               for j, depth in [(-1, 0), (1, 0), (1, .052), (-1, .052)]])
            link(*levels, sole)
            face(sole, levels[0])
            face(sole, levels[1])

        # Five lower green petals alternate with five shorter ivory leaves.
        # The bent center ridge and taper give each petal a real side profile.
        for i in range(10):
            a = math.pi * i / 5
            lower = i % 2
            drop = .139 if not lower else .185
            if i == 0:
                drop = .099
            tint = mint if lower else ivory
            rows = []
            for t, span, bulge in [(0, .56, .148), (.4, .72, .184), (.73, .4, .192)]:
                row = []
                for u, depth in [(-1, -.017), (-.42, .002), (.42, .002),
                                 (1, -.017), (.38, -.035), (-.38, -.035)]:
                    radius = bulge + depth + (.011 if not lower else 0)
                    row.append(vertex(radius * math.sin(a + u * span),
                                      -radius * math.cos(a + u * span),
                                      .469 - t * drop + abs(u) * .01))
                if rows:
                    link(rows[-1], row, tint)
                rows.append(row)
            face(tint, rows[0])
            tip = vertex(.204 * math.sin(a), -.204 * math.cos(a), .469 - drop)
            for j in range(6):
                face(tint, (rows[-1][j-1], rows[-1][j], tip))

        # Rounded coral knot and a hanging loop with an actual opening.
        knot = []
        for y, radius in [(-.175, .026), (-.208, .04), (-.237, .035), (-.248, .019), (-.239, .014)]:
            ring = [vertex(radius * math.sin(i * math.pi / 4), y,
                           .437 + radius * math.cos(i * math.pi / 4)) for i in range(8)]
            if knot:
                link(knot[-1], ring, coral)
            knot.append(ring)
        face(coral, knot[0])
        face(lining, knot[-1])
        path = [Vector((x, -.216, z)) for x, z in [
            (0, .43), (.017, .397), (.035, .357), (.034, .325), (.020, .304),
            (0, .298), (-.020, .304), (-.034, .325), (-.035, .357), (-.017, .397)]]
        cord = []
        for i, point in enumerate(path):
            tangent = (path[(i + 1) % len(path)] - path[i-1]).normalized()
            cross = tangent.cross(Vector((0, 1, 0)))
            cord.append([vertex(*(point + .017 * (math.cos(a) * cross +
                         Vector((0, math.sin(a), 0)))))
                         for a in (j * math.tau / 6 for j in range(6))])
        for i in range(len(cord)):
            link(cord[i-1], cord[i], coral)

        obj = mesh(ctx, 'snowboot_' + side, vertices, faces, colors, weights=weights)
        for poly, shade in zip(obj.data.polygons, shades):
            poly.material_index = shade
        objects.append(smooth(obj, 68))
    return part(ctx, 'Foot', 'Frost Warden snowdrop boots', objects)
