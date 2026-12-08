"""Create the fixed 21-by-21 Grid fixture and print its geometry statistics."""

import argparse
from pathlib import Path

from create_sop_network import build_sop_network
from houdini_common import format_json, run_cli, save_hip
from inspect_geometry import geometry_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New HIP output path")
    args = parser.parse_args()
    output = build_sop_network()
    report = geometry_report(output)
    report["hip"] = str(save_hip(args.output))
    print(format_json(report), end="")


if __name__ == "__main__":
    run_cli(main)
