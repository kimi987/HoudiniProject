"""Cook a standalone VEX snippet in a Wrangle and print its geometry statistics."""

import argparse
from pathlib import Path

import hou

from create_sop_network import WRANGLE_RUN_OVER, add_wrangle, create_grid
from houdini_common import format_json, load_sop, run_cli, save_hip, set_sop_output
from inspect_geometry import geometry_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vex", type=Path, required=True, help="VEX snippet file")
    parser.add_argument("--run-over", choices=WRANGLE_RUN_OVER, default="point")
    parser.add_argument("--hip", type=Path, help="Optional HIP input (requires --node)")
    parser.add_argument("--node", help="Input SOP path (requires --hip)")
    parser.add_argument("--output-hip", type=Path, help="Optional new HIP output path")
    args = parser.parse_args()
    if (args.hip is None) != (args.node is None):
        parser.error("--hip and --node must be supplied together")

    if args.hip is not None:
        source = load_sop(args.hip, args.node)
    else:
        hou.hipFile.clear(suppress_save_prompt=True)
        parent = hou.node("/obj").createNode("geo", "vex_test", run_init_scripts=False)
        source = create_grid(parent, 3, 3)

    wrangle = add_wrangle(source, "execute_vex", args.vex, args.run_over)
    report = geometry_report(wrangle)
    if args.output_hip is not None:
        set_sop_output(wrangle)
        wrangle.moveToGoodPosition()
        report["hip"] = str(save_hip(args.output_hip))
    print(format_json(report), end="")


if __name__ == "__main__":
    run_cli(main)
