"""Reopen a HIP or install a HDA and validate its true Houdini geometry."""

import argparse
import hashlib
import sys
from array import array
from pathlib import Path
from time import perf_counter

import hou

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.python.hda.definition import TYPE_NAME
from src.python.inspect.geometry import check_geometry
from src.python.utilities.hom import cook, finish_report, load_hip, run_cli


def signature(geometry) -> str:
    digest = hashlib.sha256(array("f", geometry.pointFloatAttribValues("P")).tobytes())
    for polygon in geometry.prims():
        points = tuple(point.number() for point in polygon.points())
        digest.update(array("I", (len(points), *points)).tobytes())
    return digest.hexdigest()


def sample(output, stage: int) -> dict:
    start = perf_counter()
    geometry = cook(output)
    runtime = perf_counter() - start
    return {"cook_seconds": runtime, "signature": signature(geometry), **check_geometry(geometry, stage)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--hip", type=Path)
    source.add_argument("--hda", type=Path)
    parser.add_argument("--stage", type=int, default=6)
    parser.add_argument("--quality-matrix", action="store_true")
    parser.add_argument("--modular-matrix", action="store_true", help="Validate the modular output in Preview and Final")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    input_path = args.hip or args.hda
    before = hashlib.sha256(input_path.read_bytes()).hexdigest()
    if args.hda:
        hou.hda.installFile(args.hda.resolve().as_posix())
        container = hou.node("/obj").createNode("geo", "hda_import", run_init_scripts=False)
        asset = container.createNode(TYPE_NAME, "asset", exact_type_name=True)
    else:
        load_hip(args.hip)
        asset = hou.node("/obj/cliff/asset")
    output = asset.node("OUT")
    report = {"status": "PASS", "input": str(input_path), "sha256": before, "type": asset.type().name(),
              "geometry": sample(output, args.stage)}
    if args.quality_matrix:
        asset.parm("quality").set(0)
        preview = sample(output, args.stage)
        if preview["signature"] != sample(output, args.stage)["signature"]:
            raise AssertionError("Repeated Preview geometry depends on cook")
        asset.parm("quality").set(1)
        final = sample(output, args.stage)
        if final["primitives"] <= preview["primitives"]:
            raise AssertionError("Final quality must produce more faces")
        original_seed = asset.parm("seed").eval()
        asset.parm("seed").set(original_seed + 1)
        alternative = sample(output, args.stage)
        if alternative["signature"] == final["signature"]:
            raise AssertionError("Seed did not alter the geometry")
        asset.parm("seed").set(original_seed)
        report.update(preview=preview, final=final, parameter_change=alternative)
    if args.modular_matrix:
        from src.python.modular.validate import validate_seam

        asset.parm("output_mode").set(1)
        widths = asset.parm("size_x").eval()
        modular = {}
        for quality, label in ((0, "preview"), (1, "final")):
            asset.parm("quality").set(quality)
            geometry = sample(output, 7)
            seam = validate_seam(cook(output), widths)
            if seam["status"] != "PASS":
                raise AssertionError(f"{label} modular seam failed: {seam}")
            modular[label] = {"geometry": geometry, "seam": seam}
        report["modular"] = modular
    if hashlib.sha256(input_path.read_bytes()).hexdigest() != before:
        raise AssertionError("Validation input changed")
    finish_report(report, args.report)


if __name__ == "__main__":
    run_cli(main)
