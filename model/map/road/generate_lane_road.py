"""Generate a curved road from selected Blender curve centerlines.

Run this file in Blender with one or more Curve objects selected. Set a curve's
``lane_count`` and ``lane_width`` custom properties to customize it. Missing
lane_count defaults to one; missing lane_width defaults to 3.5 m. The public
``build_lane_road(curve_obj, lane_count, lane_width)`` function also accepts
those values directly.
"""

from bisect import bisect_right

import bpy
import bmesh
import math
from mathutils import Vector, geometry


DEFAULT_LANE_COUNT = 1
DEFAULT_LANE_WIDTH = 3.5
SIDEWALK_WIDTH = 1.2
SIDEWALK_HEIGHT = 0.18
ROAD_BOTTOM = -0.42
SAMPLE_SPACING = 0.8
ROAD_COLLECTION = "Stargrid | Generated Roads"
CROSSWALK_COLLECTION = "Stargrid | Crosswalks"
CROSSWALK_STRIPE_WIDTH = 0.15
CROSSWALK_STRIPE_GAP = 0.20
CROSSWALK_Z_OFFSET = 0.025
LANE_LINE_WIDTH = 0.15
LANE_DASH_LENGTH = 3.0
LANE_DASH_GAP = 3.0
LANE_LINE_SETBACK = 0.30
MIN_CROSSING_SIN = 0.2
CUTTER_WIDTH_CLEARANCE = 0.06


def get_material(name, color, roughness=0.85):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.roughness = roughness
    return mat


def get_road_collection():
    collection = bpy.data.collections.get(ROAD_COLLECTION)
    if collection is None:
        collection = bpy.data.collections.new(ROAD_COLLECTION)
        bpy.context.scene.collection.children.link(collection)
    return collection


def _world_point(curve_obj, point):
    return curve_obj.matrix_world @ Vector(point[:3])


def _spline_points(curve_obj, spline, resolution=24):
    """Read one curve spline into a dense list of world-space points."""
    points = []
    if spline.type == "BEZIER":
        bezier = spline.bezier_points
        segment_count = len(bezier) if spline.use_cyclic_u else len(bezier) - 1
        for i in range(segment_count):
            a = bezier[i]
            b = bezier[(i + 1) % len(bezier)]
            segment = geometry.interpolate_bezier(
                a.co, a.handle_right, b.handle_left, b.co, resolution
            )
            points.extend(_world_point(curve_obj, p) for p in segment[:-1])
        if bezier:
            points.append(_world_point(curve_obj, bezier[0].co if spline.use_cyclic_u else bezier[-1].co))
    elif spline.type == "POLY":
        points = [_world_point(curve_obj, p.co) for p in spline.points]
        if spline.use_cyclic_u and points:
            points.append(points[0].copy())
    else:
        # NURBS curves are converted from their evaluated curve data.
        evaluated = curve_obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
        finally:
            evaluated.to_mesh_clear()
    return points


def _resample(points, spacing):
    """Resample a polyline at even arc-length intervals."""
    clean = []
    for point in points:
        if not clean or (point - clean[-1]).length > 1e-6:
            clean.append(point)
    if len(clean) < 2:
        return []

    distances = [0.0]
    for i in range(1, len(clean)):
        distances.append(distances[-1] + (clean[i] - clean[i - 1]).length)
    total = distances[-1]
    if total < 1e-5:
        return []

    targets = [i * spacing for i in range(int(total // spacing) + 1)]
    if not targets or total - targets[-1] > spacing * 0.25:
        targets.append(total)
    else:
        targets[-1] = total

    result = []
    segment = 0
    for distance in targets:
        while segment < len(distances) - 2 and distances[segment + 1] < distance:
            segment += 1
        length = distances[segment + 1] - distances[segment]
        factor = 0.0 if length <= 1e-8 else (distance - distances[segment]) / length
        result.append(clean[segment].lerp(clean[segment + 1], factor))

    frames = []
    for i, point in enumerate(result):
        before = result[max(0, i - 1)]
        after = result[min(len(result) - 1, i + 1)]
        delta = after - before
        tangent = Vector((delta.x, delta.y, 0.0))
        if tangent.length < 1e-8:
            tangent = Vector((1.0, 0.0, 0.0))
        else:
            tangent.normalize()
        frames.append((point, tangent))
    return frames


def find_curve_intersections(curve_a, curve_b):
    """Return XY centerline crossings as (point, tangent_a, tangent_b, sin_angle)."""
    def paths(curve_obj):
        result = []
        for spline in curve_obj.data.splines:
            frames = _resample(_spline_points(curve_obj, spline), SAMPLE_SPACING * 0.5)
            if len(frames) >= 2:
                result.append(frames)
        return result

    intersections = []
    for path_a in paths(curve_a):
        for path_b in paths(curve_b):
            for i in range(len(path_a) - 1):
                a0, a1 = path_a[i][0], path_a[i + 1][0]
                r = Vector((a1.x - a0.x, a1.y - a0.y, 0.0))
                if r.length < 1e-7:
                    continue
                for j in range(len(path_b) - 1):
                    b0, b1 = path_b[j][0], path_b[j + 1][0]
                    s = Vector((b1.x - b0.x, b1.y - b0.y, 0.0))
                    if s.length < 1e-7:
                        continue
                    cross_rs = r.x * s.y - r.y * s.x
                    if abs(cross_rs) < 1e-8:
                        continue
                    delta = Vector((b0.x - a0.x, b0.y - a0.y, 0.0))
                    ta = (delta.x * s.y - delta.y * s.x) / cross_rs
                    tb = (delta.x * r.y - delta.y * r.x) / cross_rs
                    if not (-1e-5 <= ta <= 1.00001 and -1e-5 <= tb <= 1.00001):
                        continue
                    tangent_a = r.normalized()
                    tangent_b = s.normalized()
                    sin_angle = abs(tangent_a.x * tangent_b.y - tangent_a.y * tangent_b.x)
                    if sin_angle < MIN_CROSSING_SIN:
                        continue
                    point = a0.lerp(a1, max(0.0, min(1.0, ta)))
                    if not any((point - old[0]).length < 0.7 for old in intersections):
                        intersections.append((point, tangent_a, tangent_b, sin_angle))
    return intersections


def _make_profile_object(curve_obj, object_name, profile, mat):
    """Sweep one closed cross-section along every spline in a curve object."""
    vertices = []
    faces = []
    for spline in curve_obj.data.splines:
        frames = _resample(_spline_points(curve_obj, spline), SAMPLE_SPACING)
        if len(frames) < 2:
            continue
        if spline.use_cyclic_u and (frames[-1][0] - frames[0][0]).length < 1e-4:
            frames.pop()
        if len(frames) < 2:
            continue
        ring_start = len(vertices)
        for point, tangent in frames:
            lateral = Vector((-tangent.y, tangent.x, 0.0))
            for offset, z in profile:
                world = point + lateral * offset
                vertices.append((world.x, world.y, point.z + z))

        ring_count = len(frames)
        is_closed = spline.use_cyclic_u
        span_count = ring_count if is_closed else ring_count - 1
        for ring in range(span_count):
            next_ring = (ring + 1) % ring_count
            a = ring_start + ring * len(profile)
            b = ring_start + next_ring * len(profile)
            for side in range(len(profile)):
                next_side = (side + 1) % len(profile)
                faces.append((a + side, a + next_side, b + next_side, b + side))

        if not is_closed:
            first = ring_start
            last = ring_start + (ring_count - 1) * len(profile)
            faces.append(tuple(first + i for i in reversed(range(len(profile)))))
            faces.append(tuple(last + i for i in range(len(profile))))

    if not vertices:
        raise ValueError(f"Curve '{curve_obj.name}' has no usable path points")

    mesh = bpy.data.meshes.new(f"{object_name} | Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(object_name, mesh)
    get_road_collection().objects.link(obj)
    return obj


def _set_road_properties(obj, curve_obj, lane_count, lane_width, component):
    obj["source_curve_name"] = curve_obj.name
    obj["lane_count"] = lane_count
    obj["lane_width_m"] = lane_width
    obj["road_width_m"] = lane_count * lane_width
    obj["sidewalk_width_each_m"] = SIDEWALK_WIDTH
    obj["road_component"] = component


def build_lane_road(curve_obj, lane_count=None, lane_width=None):
    """Create a closed road; omitted lane_count/width use 1 lane and 3.5 m."""
    assembly = _build_lane_base(curve_obj, lane_count, lane_width)
    _add_lane_markings(curve_obj, assembly, [])
    return assembly


def _build_lane_base(curve_obj, lane_count=None, lane_width=None):
    """Build solid parts first so paint never participates in Boolean cuts."""
    if curve_obj is None or curve_obj.type != "CURVE":
        raise TypeError("build_lane_road expects a Blender Curve object")

    if lane_count is None:
        lane_count = curve_obj.get("lane_count", DEFAULT_LANE_COUNT)
    lane_count = max(1, int(lane_count))
    curve_obj["lane_count"] = lane_count
    if lane_width is None:
        lane_width = curve_obj.get("lane_width", DEFAULT_LANE_WIDTH)
    lane_width = max(0.5, float(lane_width))
    curve_obj["lane_width"] = lane_width

    for old in list(bpy.data.objects):
        if old.get("source_curve_name") == curve_obj.name or old.get("crosswalk_source_curve") == curve_obj.name:
            bpy.data.objects.remove(old, do_unlink=True)
    legacy_name = f"{curve_obj.name} | {lane_count} lane road"
    old = bpy.data.objects.get(legacy_name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    asphalt = get_material("Stargrid | Asphalt", (0.075, 0.105, 0.13))
    sidewalk = get_material("Stargrid | Sidewalk", (0.62, 0.60, 0.54))
    half_road = lane_count * lane_width * 0.5
    road_obj = _make_profile_object(
        curve_obj,
        f"{curve_obj.name} | {lane_count} lane road",
        [(-half_road, 0.0), (-half_road, ROAD_BOTTOM), (half_road, ROAD_BOTTOM), (half_road, 0.0)],
        asphalt,
    )
    left = _make_profile_object(
        curve_obj,
        f"{curve_obj.name} | left sidewalk",
        [(-half_road - SIDEWALK_WIDTH, SIDEWALK_HEIGHT),
         (-half_road - SIDEWALK_WIDTH, ROAD_BOTTOM),
         (-half_road, ROAD_BOTTOM), (-half_road, SIDEWALK_HEIGHT)],
        sidewalk,
    )
    right = _make_profile_object(
        curve_obj,
        f"{curve_obj.name} | right sidewalk",
        [(half_road, SIDEWALK_HEIGHT), (half_road, ROAD_BOTTOM),
         (half_road + SIDEWALK_WIDTH, ROAD_BOTTOM),
         (half_road + SIDEWALK_WIDTH, SIDEWALK_HEIGHT)],
        sidewalk,
    )
    all_objects = [road_obj, left, right]
    for obj, component in zip(all_objects, ("road", "left sidewalk", "right sidewalk")):
        _set_road_properties(obj, curve_obj, lane_count, lane_width, component)
    return {
        "road": road_obj,
        "sidewalks": [left, right],
        "all": all_objects,
        "lane_count": lane_count,
        "lane_width": lane_width,
        "road_half_width": half_road,
        "full_half_width": half_road + SIDEWALK_WIDTH,
    }


def make_swept_curve_cutter(name, curve_obj, half_width):
    """Make one raised cutter that follows the full source road curve."""
    half_width += CUTTER_WIDTH_CLEARANCE
    profile = [(-half_width, -1.0), (-half_width, 1.2),
               (half_width, 1.2), (half_width, -1.0)]
    cutter = _make_profile_object(
        curve_obj, name, profile,
        get_material("Stargrid | Temporary Cutter", (0.8, 0.1, 0.1))
    )
    cutter.hide_render = True
    return cutter


def _aabb_overlaps(a, b):
    bpy.context.view_layer.update()
    a_points = [a.matrix_world @ Vector(corner) for corner in a.bound_box]
    b_points = [b.matrix_world @ Vector(corner) for corner in b.bound_box]
    for axis in range(3):
        if max(point[axis] for point in a_points) < min(point[axis] for point in b_points) - 1e-5:
            return False
        if max(point[axis] for point in b_points) < min(point[axis] for point in a_points) - 1e-5:
            return False
    return True


def recalculate_outside_normals(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def seal_boundary_loops(bm):
    """Seal any boundary loops left by Boolean difference, one loop at a time."""
    boundary = {edge for edge in bm.edges if edge.is_boundary}
    by_vertex = {}
    for edge in boundary:
        for vert in edge.verts:
            by_vertex.setdefault(vert, set()).add(edge)
    while boundary:
        seed = boundary.pop()
        component = {seed}
        stack = [seed]
        while stack:
            edge = stack.pop()
            for vert in edge.verts:
                for neighbor in by_vertex.get(vert, ()):
                    if neighbor in boundary:
                        boundary.remove(neighbor)
                        component.add(neighbor)
                        stack.append(neighbor)
        result = bmesh.ops.holes_fill(bm, edges=list(component), sides=0)
        new_faces = result.get("faces", ())
        if new_faces:
            bmesh.ops.triangulate(bm, faces=list(new_faces), quad_method="BEAUTY", ngon_method="BEAUTY")


def subtract_cutter(target, cutter):
    if cutter is None:
        return False
    if not _aabb_overlaps(target, cutter):
        return False
    recalculate_outside_normals(target)
    recalculate_outside_normals(cutter)
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    modifier = target.modifiers.new("Stargrid | Junction sidewalk cut", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.context.view_layer.update()
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bm = bmesh.new()
    bm.from_mesh(target.data)
    seal_boundary_loops(bm)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(target.data)
    bm.free()
    target.data.update()
    return True


def remove_degenerate_intersection_islands(obj, max_faces=12, max_xy_area=0.02, min_xy_extent=0.08):
    """Remove tiny detached Boolean slivers while preserving real sidewalk runs."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    unseen = set(bm.faces)
    remove_verts = set()
    while unseen:
        seed = unseen.pop()
        component = {seed}
        stack = [seed]
        while stack:
            face = stack.pop()
            for edge in face.edges:
                for neighbor in edge.link_faces:
                    if neighbor in unseen:
                        unseen.remove(neighbor)
                        component.add(neighbor)
                        stack.append(neighbor)
        if len(component) > max_faces:
            continue
        verts = {vert for face in component for vert in face.verts}
        points = [obj.matrix_world @ vert.co for vert in verts]
        dx = max(point.x for point in points) - min(point.x for point in points)
        dy = max(point.y for point in points) - min(point.y for point in points)
        if dx * dy <= max_xy_area and min(dx, dy) < min_xy_extent:
            remove_verts.update(verts)

    if remove_verts:
        bmesh.ops.delete(bm, geom=list(remove_verts), context="VERTS")
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()
    return len(remove_verts)


def _offset_path(frames, offset):
    return [p + Vector((-t.y, t.x, 0)) * offset for p, t in frames]


def _road_paths(curve):
    for spline in curve.data.splines:
        frames = _resample(_spline_points(curve, spline), SAMPLE_SPACING)
        if len(frames) < 2:
            continue
        if spline.use_cyclic_u:
            frames[-1] = frames[0]
        yield frames


def _street_mask(curve, half_width):
    """Cover the whole intersecting street, including the gaps between zebra bars."""
    radius = half_width + LANE_LINE_SETBACK + LANE_LINE_WIDTH / 2
    for frames in _road_paths(curve):
        low, high = (_offset_path(frames, side * radius) for side in (-1, 1))
        for i in range(len(frames) - 1):
            quad = (low[i], low[i+1], high[i+1], high[i])
            xs, ys = zip(*((p.x, p.y) for p in quad))
            yield min(xs), max(xs), min(ys), max(ys), quad


def _inside_interval(a, b, quad):
    """Clip segment a..b to the four inward half-planes of a street strip."""
    enter, leave = 0.0, 1.0
    for p, q in zip(quad, quad[1:] + quad[:1]):
        dx, dy = q.x - p.x, q.y - p.y
        da = dx * (a.y - p.y) - dy * (a.x - p.x)
        db = dx * (b.y - p.y) - dy * (b.x - p.x)
        if da < 0 and db < 0:
            return None
        if da < 0:
            enter = max(enter, da / (da - db))
        elif db < 0:
            leave = min(leave, da / (da - db))
        if enter >= leave:
            return None
    return enter, leave


def _paint_runs(path, distances, mask):
    """Merge all junction cuts along this divider before emitting visible runs."""
    cuts = []
    for i, (a, b) in enumerate(zip(path, path[1:])):
        x0, x1 = sorted((a.x, b.x))
        y0, y1 = sorted((a.y, b.y))
        for xmin, xmax, ymin, ymax, quad in mask:
            if x1 < xmin or x0 > xmax or y1 < ymin or y0 > ymax:
                continue
            interval = _inside_interval(a, b, quad)
            if interval:
                length = distances[i+1] - distances[i]
                cuts.append(tuple(distances[i] + t * length for t in interval))
    start = 0.0
    for lo, hi in sorted(cuts):
        if lo - start > 1e-4:
            yield start, lo
        start = max(start, hi)
    if distances[-1] - start > 1e-4:
        yield start, distances[-1]


def _paint_bands(start, end, solid):
    if solid:
        yield start, end
        return
    # Keep adjacent dashed rows in phase, even when their junction cuts differ.
    pitch = LANE_DASH_LENGTH + LANE_DASH_GAP
    dash = math.floor(start / pitch) * pitch
    while dash < end:
        lo, hi = max(start, dash), min(end, dash + LANE_DASH_LENGTH)
        # Omit short offcuts that would read as isolated dots at a skew crossing.
        if hi - lo >= LANE_DASH_LENGTH / 4:
            yield lo, hi
        dash += pitch


def _add_lane_markings(curve, assembly, mask):
    lanes, width = assembly["lane_count"], assembly["lane_width"]
    assembly["lane_markings"] = None
    if lanes < 2:
        return
    verts, faces = [], []
    for frames in _road_paths(curve):
        distances = [0.0]
        for (p, _), (q, _) in zip(frames, frames[1:]):
            distances.append(distances[-1] + (q - p).length)
        for divider in range(1, lanes):
            offset = (divider - lanes / 2) * width
            solid = 2 * divider == lanes
            path = _offset_path(frames, offset)
            edges = [_offset_path(frames, offset + side * LANE_LINE_WIDTH / 2)
                     for side in (-1, 1)]
            for start, end in _paint_runs(path, distances, mask):
                for lo, hi in _paint_bands(start, end, solid):
                    first = len(verts)
                    # Share vertices at each road cross-section inside a painted band.
                    begin = bisect_right(distances, lo + 1e-6)
                    stop = bisect_right(distances, hi - 1e-6)
                    stations = [lo] + distances[begin:stop] + [hi]
                    for s in stations:
                        i = min(bisect_right(distances, s) - 1, len(frames) - 2)
                        t = (s - distances[i]) / (distances[i+1] - distances[i])
                        base = len(verts)
                        for edge in edges:
                            v = edge[i].lerp(edge[i+1], t)
                            verts.append((v.x, v.y, v.z + CROSSWALK_Z_OFFSET))
                        if base > first:
                            faces.append((base-2, base, base+1, base-1))
    if not faces:
        return
    name = f"{curve.name} | lane markings"
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(get_material("Stargrid | Lane White", (0.92, 0.92, 0.86)))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    get_road_collection().objects.link(obj)
    _set_road_properties(obj, curve, lanes, width, "lane markings")
    assembly["lane_markings"] = obj
    assembly["all"].append(obj)


def _cut_span(path, curbs, point, distances):
    """Measure both curb hits in the same sidewalk centerline coordinates."""
    ends = []
    for curb in curbs:
        hits = []
        for i, (a, b) in enumerate(zip(path, path[1:])):
            for c, d in zip(curb, curb[1:]):
                hit = geometry.intersect_line_line_2d(a.xy, b.xy, c.xy, d.xy)
                if hit is not None:
                    fraction = (hit - a.xy).length / max((b.xy - a.xy).length, 1e-8)
                    station = distances[i] + fraction * (distances[i+1] - distances[i])
                    hits.append(((hit - point.xy).length, station))
        if not hits:
            return None
        ends.append(min(hits)[1])
    return sorted(ends)


def _clip_stripe(poly, limit, direction):
    """Clip the unrolled crossing to one edge of a painted band."""
    result = []
    for a, b in zip(poly[-1:] + poly[:-1], poly):
        if min(a.x, b.x) < limit < max(a.x, b.x):
            result.append(a.lerp(b, (limit - a.x) / (b.x - a.x)))
        if direction * (b.x - limit) >= 0:
            result.append(b)
    return result


def _stripe_faces(edges, curbs, point, width, gap):
    centers = [a.lerp(b, 0.5) for a, b in zip(*edges)]
    distances = [0.0]
    for a, b in zip(centers, centers[1:]):
        distances.append(distances[-1] + (b - a).length)
    spans = [_cut_span(edge, curbs, point, distances) for edge in edges]
    if not all(spans):
        return
    (a, b), (c, d) = spans
    outline = [Vector((a, 0)), Vector((b, 0)), Vector((d, 1)), Vector((c, 1))]

    def surface(station, lateral):
        for i, end in enumerate(distances[1:]):
            if station <= end + 1e-5:
                t = (station - distances[i]) / max(end - distances[i], 1e-8)
                left, right = (edge[i].lerp(edge[i+1], t) for edge in edges)
                return left.lerp(right, lateral)
        return edges[0][-1].lerp(edges[1][-1], lateral)

    # Center the pattern and trim the end bars to the oblique curb cuts.
    mid = (a + b + c + d) / 4
    pitch = width + gap
    start = mid - width / 2
    start += math.floor((min(a, c) - start) / pitch) * pitch
    while start < max(b, d):
        poly = _clip_stripe(_clip_stripe(outline, start, 1), start + width, -1)
        start += pitch
        if len(poly) < 3:
            continue
        face = [surface(p.x, p.y) for p in poly]
        normal = geometry.normal(face)
        if normal.z < 0:
            face.reverse()
        if abs(normal.z) > 1e-6:
            yield face


def _junction_frames(curve, point, radius):
    paths = [_resample(_spline_points(curve, s), SAMPLE_SPACING) for s in curve.data.splines]
    nearest = min((path for path in paths if len(path) >= 2),
                  key=lambda path: min((p - point).length for p, _ in path))
    k = min(range(len(nearest)), key=lambda i: (nearest[i][0] - point).length)
    n = math.ceil(radius / SAMPLE_SPACING) + 2
    return nearest[max(0, k-n):k+n+1]


def build_crosswalk_object(curve_obj, assembly, crossing_specs):
    """Continue both sidewalk edges across the intersecting carriageway."""
    if not crossing_specs:
        return None
    lane_count = assembly["lane_count"]
    lane_width = assembly["lane_width"]
    half_road = assembly["road_half_width"]
    stripe_width = CROSSWALK_STRIPE_WIDTH
    gap = CROSSWALK_STRIPE_GAP
    material = get_material("Stargrid | Crosswalk White", (0.92, 0.92, 0.86))
    vertices, faces, counts = [], [], []

    for point, other, other_half, sin_angle in crossing_specs:
        radius = (half_road + other_half + SIDEWALK_WIDTH) * 1.5 / sin_angle
        road = _junction_frames(curve_obj, point, radius)
        sidewalk = _junction_frames(other, point, radius)
        curbs = [_offset_path(road, sign * half_road) for sign in (-1, 1)]
        for sign in (-1, 1):
            edges = [_offset_path(sidewalk, sign * width)
                     for width in (other_half, other_half + SIDEWALK_WIDTH)]
            before = len(faces)
            for face in _stripe_faces(edges, curbs, point, stripe_width, gap):
                base = len(vertices)
                vertices.extend((p.x, p.y, p.z + CROSSWALK_Z_OFFSET) for p in face)
                faces.append(tuple(range(base, len(vertices))))
            if len(faces) > before:
                counts.append(len(faces) - before)

    if not faces:
        return None
    mesh = bpy.data.meshes.new(f"{curve_obj.name} | Crosswalk Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(f"Crosswalk | {curve_obj.name}", mesh)
    collection = bpy.data.collections.get(CROSSWALK_COLLECTION)
    if collection is None:
        collection = bpy.data.collections.new(CROSSWALK_COLLECTION)
        bpy.context.scene.collection.children.link(collection)
    collection.objects.link(obj)
    obj["crosswalk_source_curve"] = curve_obj.name
    obj["lane_count"] = lane_count
    obj["lane_width_m"] = lane_width
    obj["stripe_counts"] = counts
    obj["stripe_width_m"] = stripe_width
    obj["target_stripe_gap_m"] = gap
    obj["road_component"] = "crosswalk"
    return obj


def build_lane_network(curve_objects):
    """Build a network, trim sidewalks at crossings, then place zebra crossings."""
    sources = sorted(
        [obj for obj in curve_objects if obj is not None and obj.type == "CURVE"],
        key=lambda obj: obj.name,
    )
    if not sources:
        raise RuntimeError("No Curve objects were supplied")

    parts = {source.name: _build_lane_base(source) for source in sources}
    crossing_pairs = {}
    crossing_specs = {source.name: [] for source in sources}
    road_cutters = {}
    street_cutters = {}
    for source in sources:
        assembly = parts[source.name]
        road_cutters[source.name] = make_swept_curve_cutter(
            f"TEMP | Raised road cutter | {source.name}",
            source,
            assembly["road_half_width"],
        )
        street_cutters[source.name] = make_swept_curve_cutter(
            f"TEMP | Raised street cutter | {source.name}",
            source,
            assembly["full_half_width"],
        )

    # Only intersecting pairs are processed, but each cutter follows the whole
    # source curve. One continuous cutter handles every crossing in a pair.
    for later_index, later in enumerate(sources):
        for earlier in sources[:later_index]:
            crossings = find_curve_intersections(earlier, later)
            if not crossings:
                continue
            crossing_pairs[(earlier.name, later.name)] = crossings
            earlier_parts = parts[earlier.name]
            later_parts = parts[later.name]

            subtract_cutter(later_parts["road"], road_cutters[earlier.name])
            for sidewalk in parts[earlier.name]["sidewalks"]:
                subtract_cutter(sidewalk, street_cutters[later.name])
            for sidewalk in parts[later.name]["sidewalks"]:
                subtract_cutter(sidewalk, road_cutters[earlier.name])

    for cutter in list(road_cutters.values()) + list(street_cutters.values()):
        bpy.data.objects.remove(cutter, do_unlink=True)

    for assembly in parts.values():
        for obj in assembly["all"]:
            remove_degenerate_intersection_islands(obj)
            recalculate_outside_normals(obj)

    for (earlier_name, later_name), crossings in crossing_pairs.items():
        earlier_parts = parts[earlier_name]
        later_parts = parts[later_name]
        for point, tangent_a, tangent_b, sin_angle in crossings:
            crossing_specs[earlier_name].append(
                (point, bpy.data.objects[later_name], later_parts["road_half_width"], sin_angle)
            )
            crossing_specs[later_name].append(
                (point, bpy.data.objects[earlier_name], earlier_parts["road_half_width"], sin_angle)
            )

    masks = {source.name: list(_street_mask(source, parts[source.name]["full_half_width"]))
             for source in sources}
    for source in sources:
        assembly = parts[source.name]
        specs = crossing_specs[source.name]
        neighbors = {other.name for _, other, _, _ in specs}
        _add_lane_markings(source, assembly, [cell for name in neighbors for cell in masks[name]])
        assembly["crosswalk"] = build_crosswalk_object(source, assembly, specs)
    return parts


def generate_selected_curves():
    curves = [obj for obj in bpy.context.selected_objects if obj.type == "CURVE"]
    if not curves and bpy.context.active_object and bpy.context.active_object.type == "CURVE":
        curves = [bpy.context.active_object]
    if not curves:
        raise RuntimeError("Select at least one Curve object before running this script")
    # Rebuild all centerlines in the same input collection, so intersection
    # cuts and crosswalks stay synchronized when one curve's lane props change.
    collections = {collection for curve in curves for collection in curve.users_collection}
    for collection in collections:
        curves.extend(obj for obj in collection.objects if obj.type == "CURVE" and obj not in curves)
    return build_lane_network(curves)


if __name__ == "__main__":
    generate_selected_curves()
