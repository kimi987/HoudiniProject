"""Measure coincident Main interfaces and the shading normals around them."""

import math
from collections import Counter, defaultdict

import hou


def _collect(geometry, side):
    point_numbers = set()
    points = Counter()
    cap_edges = Counter()
    cap_normals_x = []
    outer_normals = defaultdict(list)
    lo = math.inf
    hi = -math.inf
    for primitive in geometry.prims():
        if primitive.attribValue("module_id") != side:
            continue
        x_coords = [point.position().x() for point in primitive.points()]
        lo = min(lo, *x_coords)
        hi = max(hi, *x_coords)
        face = primitive.attribValue("face_id")
        if face == 0:
            cap_normals_x.append(primitive.normal().x())
            positions = []
            for point in primitive.points():
                position = tuple(point.position())
                positions.append(position)
                if point.number() not in point_numbers:
                    points[position] += 1
                    point_numbers.add(point.number())
            for start, end in zip(positions, positions[1:] + positions[:1], strict=True):
                cap_edges[tuple(sorted((start, end)))] += 1
        elif face >= 2:
            for vertex in primitive.vertices():
                point = vertex.point()
                if point.attribValue("fmask_px") > 0.5:
                    key = face, tuple(point.position())
                    outer_normals[key].append(hou.Vector3(vertex.attribValue("N")))
    outline = {edge for edge, incidence in cap_edges.items() if incidence == 1}
    return points, cap_edges, outline, cap_normals_x, outer_normals, (lo, hi)


def _normal_comparison(left, right):
    common_keys = left.keys() & right.keys()
    dots = [sum(left[key], hou.Vector3()).normalized().dot(sum(right[key], hou.Vector3()).normalized())
            for key in common_keys]
    return {
        "matched_corner_samples": len(dots),
        "distinct_left": len(left),
        "distinct_right": len(right),
        "minimum_dot": min(dots, default=None),
        "mean_dot": math.fsum(dots) / len(dots) if dots else None,
        "continuous_at_sampled_corners": bool(dots and left.keys() == right.keys() and min(dots) >= 1.0 - 1e-5),
        "comparison": "vertex normals grouped by original face and exact point position, then averaged and normalized",
    }


def validate_seam(geometry: hou.Geometry, width: float) -> dict:
    """Compare module IDs 0 and 1 at the analytically fixed X=width/2 plane."""
    left, left_edges, left_outline, left_caps, left_normals, left_x = _collect(geometry, 0)
    right, right_edges, right_outline, right_caps, right_normals, right_x = _collect(geometry, 1)
    interface = width * 0.5
    tolerance = width * 1e-6
    offset = max((abs(position[0] - interface) for position in left.keys() | right.keys()), default=None)
    coincident = bool(left and left == right and left_edges == right_edges and left_outline and left_outline == right_outline)
    planar = offset is not None and offset <= tolerance
    sided = (left_x[0] < interface - tolerance and left_x[1] <= interface + tolerance
             and right_x[0] >= interface - tolerance and right_x[1] > interface + tolerance)
    opposite = bool(left_caps and right_caps and min(left_caps) >= 1.0 - 1e-5 and max(right_caps) <= -1.0 + 1e-5)
    return {
        "status": "PASS" if coincident and planar and sided and opposite else "FAIL",
        "interface_x": interface,
        "max_plane_delta": offset,
        "modules_on_opposite_sides": sided,
        "exact_coincident_samples_and_edges": coincident,
        "opposing_cap_winding": opposite,
        "left_point_samples": left.total(),
        "right_point_samples": right.total(),
        "left_outline_edges": len(left_outline),
        "right_outline_edges": len(right_outline),
        "outer_normal_comparison": _normal_comparison(left_normals, right_normals),
        "welded": False,
        "visual_light_leaks_and_shading": "NEEDS_ARTIST_REVIEW",
    }
