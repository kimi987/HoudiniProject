"""Batch export verified rock or cliff meshes through Houdini's native FBX ROP."""

import argparse
import hashlib
import math
import sys
from pathlib import Path

import hou

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.python.export.pipeline import build_collision, build_lod, export_fbx, inspect_fbx
from src.python.inspect.geometry import check_geometry, require
from src.python.utilities.hom import cook, finish_report, load_hip, publish, run_cli


def export_one(asset, seed: int, directory: Path, geometry_dir: Path, mode: str) -> dict:
    asset.parm("seed").set(seed)
    geometry = cook(asset.node("OUT")).freeze()
    metrics = check_geometry(geometry, 6 if mode == "rock" else 7)
    product = "KTT_Rock" if mode == "rock" else "KTT_Cliff"
    branch = hou.node("/obj").createNode("geo", "export_branch", run_init_scripts=False)
    try:
        source = branch.createNode("stash", "lod0", exact_type_name=True)
        source.parm("stash").set(geometry)
        triangles = branch.createNode("divide", "triangulate_before_uv", exact_type_name=True)
        triangles.setInput(0, source)
        for name, value in (("convex", 1), ("usemaxsides", 1), ("numsides", 3), ("planar", 1)):
            triangles.parm(name).set(value)
        source = branch.createNode("uvunwrap", "production_uv_atlas", exact_type_name=True)
        source.setInput(0, triangles)
        source.parm("spacing").set(2.0)
        geometry_path = geometry_dir / f"{product}.bgeo.sc"
        with publish(geometry_path) as staging:
            cook(source).saveToFile(staging.as_posix())
        lod = build_lod(source, 52.0)
        collision = build_collision(source)
        files = {}
        for suffix, node in (("LOD0", source), ("LOD1", lod), ("Collision", collision)):
            path = export_fbx(node, directory / f"{product}_{suffix}.fbx")
            imported = inspect_fbx(path)
            imported.update(file=str(path), bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            attributes = set(imported["vertex_attributes"]) | set(imported["point_attributes"])
            require("N" in attributes and (suffix == "Collision" or "uv" in attributes), f"FBX attributes missing: {path}")
            files[suffix] = imported
        require(files["LOD1"]["primitive_count"] < files["LOD0"]["primitive_count"], "LOD1 did not reduce polygon count")
        require(files["Collision"]["primitive_count"] == 6, "Collision AABB did not round-trip as six polygons")
        lower, upper = metrics["bounds"]
        expected = ((lower[0], lower[2], -upper[1]), (upper[0], upper[2], -lower[1]))
        require(all(math.isclose(actual, want, rel_tol=2e-5, abs_tol=2e-5)
                    for bbox, expected_corner in zip(files["LOD0"]["bounds"], expected, strict=True)
                    for actual, want in zip(bbox, expected_corner, strict=True)), "Unexpected FBX up axis or units")
    finally:
        branch.destroy()
    return {"seed": seed, "geometry": str(geometry_path), "source_metrics": metrics, "fbx": files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hip", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--geometry-out", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--mode", choices=("rock", "cliff"), default="rock")
    parser.add_argument("--seed", type=int, action="append")
    args = parser.parse_args()
    load_hip(args.hip)
    before = hashlib.sha256(args.hip.read_bytes()).hexdigest()
    asset = hou.node("/obj/cliff/asset")
    asset.parm("quality").set(1)
    asset.parm("output_mode").set(int(args.mode == "cliff"))
    seeds = args.seed or [asset.parm("seed").eval()]
    if len(set(seeds)) != len(seeds) or not all(0 <= seed <= 65535 for seed in seeds):
        parser.error("Seeds must be unique and in 0..65535")
    result = []
    for seed in seeds:
        folder = f"seed-{seed}" if len(seeds) > 1 else ""
        result.append(export_one(asset, seed, args.out / folder, args.geometry_out / folder, args.mode))
    require(hashlib.sha256(args.hip.read_bytes()).hexdigest() == before, "Input HIP changed during export")
    finish_report({"status": "PASS", "input": str(args.hip), "input_sha256": before, "mode": args.mode, "assets": result}, args.report)


if __name__ == "__main__":
    run_cli(main)
