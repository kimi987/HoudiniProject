"""Check contract attributes, closed pieces and finite numeric data."""

import math
from collections import Counter, defaultdict, deque

FACE_MASKS = tuple(f"fmask_{side}" for side in ("px", "nx", "py", "ny", "pz", "nz"))
BASE_MASKS = (*FACE_MASKS, "edge_mask", "corner_mask", "boundary_mask")
SURFACE_MASKS = ("erosion_mask", "crack_mask", "strata_mask")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def check_geometry(geometry, stage: int, *, require_uv: bool = True) -> dict:
    counts = {label: geometry.intrinsicValue(f"{kind}count")
              for label, kind in (("points", "point"), ("primitives", "primitive"), ("vertices", "vertex"))}
    require(all(counts.values()), f"Empty geometry: {counts}")
    p = geometry.pointFloatAttribValues("P")
    require(all(math.isfinite(value) for value in p), "Position contains NaN/Inf")
    rest = geometry.findPointAttrib("rest")
    require(rest is not None and rest.size() == 3, "Missing point rest vector")
    require(all(math.isfinite(value) for value in geometry.pointFloatAttribValues("rest")), "Nonfinite rest")

    mask_ranges = {}
    masks = BASE_MASKS + (SURFACE_MASKS if stage >= 5 else (("erosion_mask",) if stage >= 4 else ()))
    for name in masks:
        attrib = geometry.findPointAttrib(name)
        require(attrib is not None and attrib.size() == 1, f"Missing point mask {name}")
        values = geometry.pointFloatAttribValues(name)
        require(all(0.0 <= value <= 1.0 for value in values), f"Out of range or nonfinite {name}")
        mask_ranges[name] = (min(values), max(values))

    face_id = geometry.primIntAttribValues("face_id")
    surface_type = geometry.primIntAttribValues("surface_type")
    pieces = geometry.primIntAttribValues("piece_id")
    require(set(surface_type) <= {0, 1, 2, 3}, "Unexpected surface type")
    require(all(face in range(6) or (face == -1 and surface == 1)
                for face, surface in zip(face_id, surface_type, strict=True)), "Invalid original face classification")
    require(not any(face >= 0 and surface == 1 for face, surface in zip(face_id, surface_type, strict=True)),
            "An original face is tagged as a generated interior")
    require(set(range(6)) <= set(face_id), "Some original faces are missing")
    if stage >= 2:
        require(1 in surface_type and len(set(pieces)) > 1, "Expected structural fragments and interior surfaces")
    if require_uv:
        uv = geometry.findVertexAttrib("uv")
        require(uv is not None and uv.size() == 3, "Expected native vertex UV")
        require(all(math.isfinite(value) for value in geometry.vertexFloatAttribValues("uv")), "Nonfinite UV")
    normals = geometry.findVertexAttrib("N")
    if stage >= 6:
        require(normals is not None and normals.size() == 3, "Final rock needs vertex normals")
    if normals is not None:
        values = geometry.vertexFloatAttribValues("N")
        require(len(values) == counts["vertices"] * 3 and all(0.99 < math.hypot(x, y, z) < 1.01
                    for x, y, z in zip(values[0::3], values[1::3], values[2::3], strict=True)), "Invalid vertex normals")

    by_piece = defaultdict(list)
    points = tuple(zip(p[0::3], p[1::3], p[2::3], strict=True))
    for primitive, piece in zip(geometry.prims(), pieces, strict=True):
        vertices = tuple(point.number() for point in primitive.points())
        require(len(set(vertices)) == len(vertices) >= 3 and primitive.intrinsicValue("measuredarea") > 0.0,
                f"Degenerate polygon {primitive.number()}")
        by_piece[piece].append(vertices)

    piece_volumes = {}
    for piece, faces in by_piece.items():
        adjacent = defaultdict(list)
        winding = Counter()
        signed_volume = 0.0
        for index, face in enumerate(faces):
            for start, end in zip(face, face[1:] + face[:1], strict=True):
                edge = (min(start, end), max(start, end))
                adjacent[edge].append(index)
                winding[edge] += 1 if start < end else -1
            ax, ay, az = points[face[0]]
            for left, right in zip(face[1:-1], face[2:], strict=True):
                bx, by, bz = points[left]
                cx, cy, cz = points[right]
                signed_volume += (ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)) / 6.0
        bad = sum(len(refs) != 2 or winding[edge] != 0 for edge, refs in adjacent.items())
        require(not bad, f"Piece {piece} has {bad} open, non-manifold or misoriented edges")
        neighbors = defaultdict(set)
        for left, right in adjacent.values():
            neighbors[left].add(right)
            neighbors[right].add(left)
        visited = {0}
        queue = deque([0])
        while queue:
            new = neighbors[queue.popleft()] - visited
            queue.extend(new)
            visited.update(new)
        require(len(visited) == len(faces) and abs(signed_volume) > 1e-9, f"Piece {piece} is disconnected or has zero volume")
        piece_volumes[piece] = abs(signed_volume)

    bounds = geometry.boundingBox()
    return {**counts, "bounds": [list(bounds.minvec()), list(bounds.maxvec())], "piece_count": len(by_piece),
            "piece_volumes": piece_volumes, "surface_counts": dict(Counter(surface_type)), "face_counts": dict(Counter(face_id)),
            "masks": mask_ranges, "vertex_normals": normals is not None, "vertex_uv": geometry.findVertexAttrib("uv") is not None}
