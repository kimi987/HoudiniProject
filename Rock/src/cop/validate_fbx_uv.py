"""Verify the LOD0 FBX uses the baked geometry snapshot's triangle UVs."""

import argparse
import hashlib
import sys
from collections import Counter
from pathlib import Path

import hou

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.python.utilities.hom import cook, finish_report, menu, run_cli

QUANTIZATION = 100_000


def corner_records(geometry, z_up):
    vertex_uv = geometry.findVertexAttrib("uv")
    point_uv = geometry.findPointAttrib("uv")
    if vertex_uv is None and point_uv is None:
        raise RuntimeError("Mesh has no UV attribute")

    for polygon in geometry.prims():
        corners = []
        for vertex in polygon.vertices():
            x, y, z = vertex.point().position()
            uv = vertex.attribValue(vertex_uv) if vertex_uv is not None else vertex.point().attribValue(point_uv)
            position = (x, z, -y) if z_up else (x, y, z)
            corners.append(tuple(round(value * QUANTIZATION) for value in (*position, *uv[:2])))
        if len(corners) != 3:
            raise ValueError(f"Expected exact LOD0 triangle atlas, got polygon {polygon.number()} with {len(corners)} corners")
        yield tuple(sorted(corners))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", required=True, type=Path)
    parser.add_argument("--fbx", required=True, type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    geometry_path = args.geometry.resolve(strict=True)
    fbx_path = args.fbx.resolve(strict=True)
    source = hou.Geometry()
    source.loadFromFile(geometry_path.as_posix())
    holder = hou.node("/obj").createNode("geo", "check_fbx_uv", run_init_scripts=False)
    node = holder.createNode("file", exact_type_name=True)
    menu(node, "filemode", "read")
    node.parm("file").set(f"{fbx_path.as_posix()}#,convertunits")
    want = Counter(corner_records(source, True))
    got = Counter(corner_records(cook(node), False))
    missing = sum((want - got).values())
    unexpected = sum((got - want).values())
    status = "PASS" if want and not missing and not unexpected else "FAIL"
    finish_report({"status": status, "snapshot": str(geometry_path), "fbx": str(fbx_path),
                   "snapshot_sha256": hashlib.sha256(geometry_path.read_bytes()).hexdigest(),
                   "fbx_sha256": hashlib.sha256(fbx_path.read_bytes()).hexdigest(),
                   "position_uv_quantization": 1.0 / QUANTIZATION,
                   "snapshot_faces": sum(want.values()), "fbx_faces": sum(got.values()),
                   "unmatched_snapshot_faces": missing, "unmatched_fbx_faces": unexpected}, args.report)
    if status != "PASS":
        raise ValueError("LOD0 FBX triangle corners differ from the baked UV snapshot")


if __name__ == "__main__":
    run_cli(main)
