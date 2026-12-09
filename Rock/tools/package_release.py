"""Build and verify a versioned Houdini Digital Asset and its release HIP."""

import argparse
import sys
from pathlib import Path
from time import perf_counter

import hou

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.python.build.network import build_scene
from src.python.hda.definition import TYPE_NAME, embed, write_library
from src.python.inspect.geometry import check_geometry
from src.python.utilities.hom import cook, finish_report, new_output, publish, run_cli


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hip", type=Path, required=True)
    parser.add_argument("--hda", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--single", action="store_true", help="Build the phase 6 single-rock checkpoint")
    args = parser.parse_args()
    for path in (args.hip, args.hda, args.report):
        new_output(path)
    stage = 6 if args.single else 7
    asset, _, _ = build_scene(stage, {"separation": 0.13})
    asset = embed(asset)
    start = perf_counter()
    rock = cook(asset.node("OUT"))
    runtime = perf_counter() - start
    report = {"status": "PASS", "type": TYPE_NAME, "hda": str(args.hda), "hip": str(args.hip),
              "embedded": asset.type().definition().libraryFilePath() == "Embedded",
              "single_rock": check_geometry(rock, 6), "preview_cook_seconds": runtime}
    if not args.single:
        from src.python.modular.validate import validate_seam

        asset.parm("output_mode").set(1)
        modular = cook(asset.node("OUT"))
        seams = validate_seam(modular, asset.parm("size_x").eval())
        if seams["status"] != "PASS":
            raise RuntimeError(f"Cannot publish a cliff with a failed seam: {seams}")
        report["cliff_geometry"] = check_geometry(modular, 7)
        report["seams"] = seams
        asset.parm("output_mode").set(0)
        cook(asset.node("OUT"))
    with publish(args.hda) as library, publish(args.hip) as scene:
        write_library(asset, library)
        hou.hipFile.save(scene.as_posix(), save_to_recent_files=False)
    finish_report(report, args.report)


if __name__ == "__main__":
    run_cli(main)
