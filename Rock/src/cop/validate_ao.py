"""Check the ray bake on a known open plane and with an overhead blocker."""

import argparse
import sys
from pathlib import Path

import hou
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.cop.bake_textures import ray_bake
from src.python.utilities.hom import finish_report, run_cli


def create_fixture(heights):
    geometry = hou.Geometry()
    for height in heights:
        points = geometry.createPoints(((-20, -20, height), (-20, 20, height),
                                       (20, 20, height), (20, -20, height)))
        polygon = geometry.createPolygon()
        for point in points:
            polygon.addVertex(point)
    parent = hou.node("/obj").createNode("geo", run_init_scripts=False)
    stash = parent.createNode("stash", exact_type_name=True)
    stash.parm("stash").set(geometry)
    return stash


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    packed = np.zeros((1, 1, 13), np.float32)
    packed[0, 0, 10] = 1.0
    coverage = np.asarray([[True]])
    values = {}
    for label, heights in (("unobstructed", (0.0,)), ("overhead_blocker", (0.0, 0.3))):
        values[label] = float(ray_bake(create_fixture(heights), packed, coverage, 16, 0.22)[0, 0])
    passed = values == {"unobstructed": 1.0, "overhead_blocker": 0.0}
    finish_report({"status": "PASS" if passed else "FAIL", "ao_samples": 16,
                   "ao_distance_bounds_diagonal_fraction": 0.22, **values}, args.report)
    if not passed:
        raise AssertionError(f"Known AO visibility fixtures failed: {values}")


if __name__ == "__main__":
    run_cli(main)
