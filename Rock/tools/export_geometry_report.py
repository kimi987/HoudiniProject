"""Export the inspection report for a SOP to a new UTF-8 JSON file."""

import argparse
from pathlib import Path

from houdini_common import add_scene_arguments, format_json, load_sop, new_output, run_cli, staged_output
from inspect_geometry import geometry_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_scene_arguments(parser)
    parser.add_argument("--output", type=Path, required=True, help="New JSON report path")
    args = parser.parse_args()
    output = new_output(args.output, (".json",))
    report = geometry_report(load_sop(args.hip, args.node))
    with staged_output(output) as staged_path:
        staged_path.write_text(format_json(report), encoding="utf-8", newline="\n")
    print(f"Saved geometry report to {output}")


if __name__ == "__main__":
    run_cli(main)
