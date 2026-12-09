"""Run the block, fracture, surface, assembly and quality acceptance matrix."""

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.python.build.network import build_scene
from src.python.inspect.geometry import check_geometry, require
from src.python.modular.validate import validate_seam
from src.python.utilities.hom import cook, finish_report, run_cli


def triples(geometry, name):
    data = geometry.pointFloatAttribValues(name)
    return tuple(zip(data[0::3], data[1::3], data[2::3], strict=True))


def check_selected_faces(geometry, size):
    origin = triples(geometry, "rest")
    displaced = triples(geometry, "P")
    maxima = [0.0] * 6
    protected = 0.0
    volumetric = 0.0
    selected = {0, 2, 4}
    for rest, point in zip(origin, displaced, strict=True):
        x, y, z = rest
        distances = (size[0] / 2 - x, x + size[0] / 2, size[1] / 2 - y, y + size[1] / 2, size[2] - z, z)
        touching = {index for index, distance in enumerate(distances) if distance < 5e-5}
        delta = math.dist(rest, point)
        for face in touching:
            maxima[face] = max(delta, maxima[face])
        if touching - selected:
            protected = max(protected, delta)
        if not touching:
            volumetric = max(volumetric, delta)
    require(all(maxima[index] > 0.004 for index in selected), f"A selected face did not erode: {maxima}")
    require(protected <= 1e-7 and volumetric <= 1e-7, f"Protected or interior point drift: {protected}, {volumetric}")
    return {"face_max_displacement": maxima, "protected_max": protected, "fracture_only_max": volumetric}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    asset, output, nodes = build_scene(7)
    base = check_geometry(cook(nodes[1]), 1)
    primary = check_geometry(cook(nodes[2]), 2)
    secondary = check_geometry(cook(nodes[3]), 3)
    require(primary["piece_count"] == 16 and secondary["piece_count"] == 20, "Unexpected default primary/secondary distribution")
    primary_volumes = primary["piece_volumes"]
    secondary_volumes = secondary["piece_volumes"]
    removed = set(primary_volumes) - set(secondary_volumes)
    inserted = set(secondary_volumes) - set(primary_volumes)
    require(len(removed) == 1 and len(inserted) == 5, f"Secondary fracture was not local: {removed}, {inserted}")
    require(math.isclose(sum(primary_volumes.values()), 40.0, abs_tol=1e-5), "Default block volume changed during primary fracture")
    require(math.isclose(sum(secondary_volumes.values()), 40.0, abs_tol=1e-5), "Default block volume changed during secondary fracture")

    eroded = check_selected_faces(cook(nodes[4]), (4.0, 2.0, 5.0))
    cracks = cook(nodes[5])
    crack_summary = check_geometry(cracks, 5)
    masks = cracks.pointFloatAttribValues("crack_mask")
    require(max(masks) > 0.1 and len({round(value, 3) for value in masks}) > 6, "No variable width crack relief")
    asset.parm("crack_branch").set(0.0)
    masks_no_branch = cook(nodes[5]).pointFloatAttribValues("crack_mask")
    branch_changes = sum(not math.isclose(a, b, abs_tol=1e-6) for a, b in zip(masks, masks_no_branch, strict=True))
    require(branch_changes > 0, "Crack branch control produced no sample changes")
    asset.parm("crack_branch").revertToDefaults()

    asset.parm("separation").set(0.13)
    separated = check_geometry(cook(output), 6)
    require(separated["bounds"][1][0] - separated["bounds"][0][0] > crack_summary["bounds"][1][0] - crack_summary["bounds"][0][0],
            "Structural displacement did not open the rock silhouette")
    asset.parm("output_mode").set(1)
    assembly = cook(output)
    seam = validate_seam(assembly, 4.0)
    require(seam["status"] == "PASS", f"Seam check: {seam}")
    integrated_cliff = check_geometry(assembly, 7)
    asset.parm("output_mode").set(0)
    asset.parm("quality").set(1)
    final = check_geometry(cook(output), 6)
    require(final["primitives"] > separated["primitives"], "Final quality did not increase surface samples")

    cube, _, cube_nodes = build_scene(5, {"size_y": 4.0, "size_z": 4.0, "seed": 73, "quality": 1})
    cube_geometry = cook(cube_nodes[4])
    original_position = triples(cube_geometry, "P")
    corner_mask = cube_geometry.pointFloatAttribValues("corner_mask")
    cube.parm("corner_damage").set(0.0)
    comparison = triples(cook(cube_nodes[4]), "P")
    corner_delta = max(math.dist(before, after) for before, after, mask in zip(original_position, comparison, corner_mask, strict=True) if mask > 0.9)
    require(corner_delta > 0.005, f"Cube corner damage did not change an original corner: {corner_delta}")
    finish_report({"status": "PASS", "A_primary": primary, "B_cube_corner_displacement": corner_delta,
                   "C_selected_faces": eroded, "D_branch_changes": branch_changes, "D_local_fracture": secondary["piece_count"],
                   "E_assembled_geometry": integrated_cliff, "E_seams": seam,
                   "F_preview_primitives": separated["primitives"], "F_final_primitives": final["primitives"],
                   "base_points": base["points"]}, args.report)


if __name__ == "__main__":
    run_cli(main)
