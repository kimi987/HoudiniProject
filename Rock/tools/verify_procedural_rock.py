"""Verify a saved rock and regenerate its seed and parameter boundary cases."""

import argparse
import hashlib
import math
from array import array
from collections import Counter, defaultdict
from dataclasses import asdict
from itertools import product
from pathlib import Path

import hou

from create_procedural_rock import build_rock_scene
from houdini_common import cook_sop, format_json, load_sop, run_cli
from rock_geometry import ROCK_OUTPUT, RockSettings
from rock_studio import ROCK_CAMERA
from run_smoke_test import digest


def read_settings(container: hou.ObjNode) -> RockSettings:
    return RockSettings(
        seed=container.parm("rock_seed").eval(),
        size=container.parm("rock_size").eval(),
        proportions=container.parmTuple("rock_proportions").eval(),
        planes=container.parm("rock_planes").eval(),
        weathering=container.parm("rock_weathering").eval(),
        resolution=container.parm("rock_resolution").eval(),
    )


def inspect_mesh(node: hou.SopNode, settings: RockSettings) -> dict:
    geometry = cook_sop(node)
    positions = geometry.pointFloatAttribValues("P")
    points = [hou.Vector3(point) for point in zip(positions[0::3], positions[1::3], positions[2::3], strict=True)]
    if not points or any(not math.isfinite(value) for value in positions):
        raise AssertionError("Rock positions must be finite and nonempty")
    if any(sop.errors() or sop.warnings() for sop in node.parent().children()):
        raise AssertionError([(sop.path(), sop.errors(), sop.warnings()) for sop in node.parent().children()])

    bounds = geometry.boundingBox()
    extent = bounds.sizevec()
    if not math.isclose(max(extent.x(), extent.z()), settings.size, rel_tol=2e-6):
        raise AssertionError(f"Incorrect rock width: {extent}, requested {settings.size}")
    ground_tolerance = 1e-6 * settings.size
    if abs(bounds.minvec().y()) > ground_tolerance:
        raise AssertionError(f"Rock is off ground: {bounds}")
    cap_group = geometry.findPrimGroup("base_cap")
    caps = cap_group.prims() if cap_group is not None else ()
    if len(caps) != 1 or caps[0].normal().y() > -0.999:
        raise AssertionError(f"Expected one downward-facing base cap, got {caps}")
    if any(abs(point.position().y()) > ground_tolerance for point in caps[0].points()):
        raise AssertionError("The base cap is not on the ground plane")

    signature = hashlib.sha256(array("f", positions).tobytes())
    edge_faces = defaultdict(list)
    winding = Counter()
    referenced_points = set()
    signed_volume = 0.0
    primitives = geometry.prims()
    for polygon in primitives:
        identifiers = tuple(point.number() for point in polygon.points())
        area = polygon.intrinsicValue("measuredarea")
        if len(identifiers) < 3 or len(set(identifiers)) != len(identifiers) or not math.isfinite(area) or area <= 0.0:
            raise AssertionError(f"Degenerate rock face {polygon.number()}")
        referenced_points.update(identifiers)
        signature.update(array("I", (len(identifiers), *identifiers)).tobytes())
        for first, second in zip(identifiers, identifiers[1:] + identifiers[:1], strict=True):
            edge = tuple(sorted((first, second)))
            edge_faces[edge].append(polygon.number())
            winding[edge] += 1 if first < second else -1
        origin = points[identifiers[0]]
        for first, second in zip(identifiers[1:-1], identifiers[2:], strict=True):
            signed_volume += origin.dot(points[first].cross(points[second])) / 6.0
    if any(len(faces) != 2 for faces in edge_faces.values()) or any(winding.values()):
        raise AssertionError("The rock must be closed and consistently oriented")
    neighbors = [set() for _ in primitives]
    for first, second in edge_faces.values():
        neighbors[first].add(second)
        neighbors[second].add(first)
    visited = {0}
    pending = [0]
    while pending:
        new_points = neighbors[pending.pop()] - visited
        visited.update(new_points)
        pending.extend(new_points)
    if len(visited) != len(primitives) or len(referenced_points) != len(points):
        raise AssertionError("Rock faces must form one edge-connected shell using all points")
    if not math.isfinite(signed_volume) or signed_volume == 0.0:
        raise AssertionError("The rock must enclose a finite nonzero volume")

    normals = geometry.vertexFloatAttribValues("N")
    if len(normals) != 3 * geometry.intrinsicValue("vertexcount") or any(
        not math.isclose(math.hypot(x, y, z), 1.0, rel_tol=1e-4)
        for x, y, z in zip(normals[0::3], normals[1::3], normals[2::3], strict=True)
    ):
        raise AssertionError("The rock contains a non-unit vertex normal")
    colors = geometry.pointFloatAttribValues("Cd")
    red = colors[0::3]
    if len(colors) != len(positions) or any(not 0.0 < color < 1.0 for color in colors) or max(red) - min(red) < 0.03:
        raise AssertionError("The rock contains invalid stone colors")

    return {
        "settings": asdict(settings), "points": len(points), "primitives": len(primitives), "edges": len(edge_faces),
        "dimensions": list(extent), "volume": abs(signed_volume), "base_area": caps[0].intrinsicValue("measuredarea"),
        "mesh_sha256": signature.hexdigest(),
    }


def inspect_camera_framing(node: hou.SopNode) -> list[list[int]]:
    camera = hou.node(ROCK_CAMERA)
    bounds = node.geometry().boundingBox()
    inverse = camera.worldTransform().inverted()
    limits = zip(bounds.minvec(), bounds.maxvec(), strict=True)
    camera_points = [hou.Vector3(corner) * inverse for corner in product(*limits)]
    cases = ((960, 720), (480, 960), (1600, 600))
    for width, height in cases:
        camera.parmTuple("res").set((width, height))
        half_width = 0.5 * camera.parm("orthowidth").eval()
        half_height = half_width * height / width
        near = camera.parm("near").eval()
        far = camera.parm("far").eval()
        if any(abs(x) > half_width or abs(y) > half_height or not near < -z < far for x, y, z in camera_points):
            raise AssertionError(f"Rock bounds leave the {width}x{height} camera frustum")
    return [list(case) for case in cases]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hip", type=Path, required=True)
    args = parser.parse_args()
    hip_hash = digest(args.hip)
    saved_node = load_sop(args.hip, ROCK_OUTPUT)
    settings = read_settings(saved_node.parent())
    saved = inspect_mesh(saved_node, settings)
    rebuilt_node = build_rock_scene(settings)
    rebuilt = inspect_mesh(rebuilt_node, settings)
    rebuilt["camera_resolutions"] = inspect_camera_framing(rebuilt_node)
    if saved["mesh_sha256"] != rebuilt["mesh_sha256"]:
        raise AssertionError("Saved and freshly generated rocks differ under the same settings")

    seeds = set((0, 37, 81, 206, 65535)) - {settings.seed}
    variants = []
    for seed in sorted(seeds):
        alternate = RockSettings(seed, settings.size, settings.proportions, settings.planes,
                                 settings.weathering, settings.resolution)
        variants.append(inspect_mesh(build_rock_scene(alternate), alternate))
    signatures = {case["mesh_sha256"] for case in [saved, *variants]}
    if len(signatures) != len(variants) + 1:
        raise AssertionError("Different seeds produced identical rock meshes")

    boundaries = (
        RockSettings(0, 0.05, (1.8, 0.3, 0.3), 10, 0.0, 8),
        RockSettings(65535, 100.0, (0.3, 1.8, 0.3), 40, 1.0, 64),
    )
    extreme_cases = []
    for case in boundaries:
        node = build_rock_scene(case)
        geometry = inspect_mesh(node, case)
        geometry["camera_resolutions"] = inspect_camera_framing(node)
        extreme_cases.append(geometry)
    if digest(args.hip) != hip_hash:
        raise AssertionError(f"Input HIP changed: {args.hip}")
    print(format_json({"status": "passed", "hip_sha256": hip_hash, "saved": saved, "rebuilt": rebuilt,
                       "seed_variants": variants, "parameter_boundaries": extreme_cases}), end="")


if __name__ == "__main__":
    run_cli(main)
