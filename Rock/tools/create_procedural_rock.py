"""Create an editable Houdini rock in a new HIP file."""

import argparse
from dataclasses import asdict
from pathlib import Path

import hou

from houdini_common import HIP_SUFFIXES, format_json, new_output, run_cli, save_hip, set_sop_output
from inspect_geometry import geometry_report
from rock_geometry import RockSettings, build_rock_geometry


def build_rock_scene(settings: RockSettings) -> hou.SopNode:
    hou.hipFile.clear(suppress_save_prompt=True)
    container = hou.node("/obj").createNode("geo", "procedural_rock", run_init_scripts=False)
    source = build_rock_geometry(container, settings)

    output = container.createNode("null", "OUT_ROCK", exact_type_name=True)
    output.setInput(0, source)
    set_sop_output(output)
    output.setCurrent(True, clear_all_selected=True)
    container.layoutChildren()
    container.setCurrent(True, clear_all_selected=True)
    return output


def main() -> None:
    defaults = RockSettings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New HIP output path")
    parser.add_argument("--seed", type=int, default=defaults.seed)
    parser.add_argument("--size", type=float, default=defaults.size, help="Longest horizontal dimension")
    parser.add_argument("--proportions", nargs=3, type=float, metavar=("X", "Y", "Z"), default=defaults.proportions)
    parser.add_argument("--planes", type=int, default=defaults.planes, help="Number of candidate fracture planes")
    parser.add_argument("--weathering", type=float, default=defaults.weathering, help="Erosion and rounding from 0 to 1")
    parser.add_argument("--resolution", type=int, default=defaults.resolution, help="Polygon sphere frequency")
    args = parser.parse_args()
    try:
        settings = RockSettings(args.seed, args.size, tuple(args.proportions), args.planes, args.weathering, args.resolution)
    except ValueError as error:
        parser.error(str(error))
    target = new_output(args.output, HIP_SUFFIXES)

    output = build_rock_scene(settings)
    report = geometry_report(output)
    if report["warnings"]:
        raise RuntimeError(f"Rock geometry reported warnings: {report['warnings']}")
    report["settings"] = asdict(settings)
    report["hip"] = str(save_hip(target))
    print(format_json(report), end="")


if __name__ == "__main__":
    run_cli(main)
