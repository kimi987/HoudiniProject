"""Build the test SOP network and optionally choose the Grid density."""

import argparse
from pathlib import Path

import hou

from houdini_common import cook_sop, run_cli, save_hip, set_menu_choice, set_sop_output

VEX_DIRECTORY = Path(__file__).resolve().parent.parent / "vex"
OUTPUT_SOP = "/obj/terrain/OUT"
WRANGLE_RUN_OVER = ("point", "primitive", "vertex", "detail")


def create_grid(parent: hou.ObjNode, rows: int, columns: int) -> hou.SopNode:
    if min(rows, columns) < 2:
        raise ValueError("Grid rows and columns must both be at least 2")
    grid = parent.createNode("grid", "grid", exact_type_name=True)
    set_menu_choice(grid, "type", "poly")
    set_menu_choice(grid, "orient", "zx")
    grid.parmTuple("size").set((2.0, 2.0))
    grid.parm("rows").set(rows)
    grid.parm("cols").set(columns)
    return grid


def add_wrangle(source: hou.SopNode, name: str, vex_path: Path, run_over: str) -> hou.SopNode:
    code = vex_path.read_text(encoding="utf-8-sig")
    if not code.strip():
        raise ValueError(f"VEX file contains no code: {vex_path}")
    wrangle = source.parent().createNode("attribwrangle", name, exact_type_name=True)
    wrangle.setInput(0, source)
    set_menu_choice(wrangle, "class", run_over)
    wrangle.parm("snippet").set(code)
    return wrangle


def build_sop_network(rows: int = 21, columns: int = 21) -> hou.SopNode:
    hou.hipFile.clear(suppress_save_prompt=True)
    parent = hou.node("/obj").createNode("geo", "terrain", run_init_scripts=False)
    grid = create_grid(parent, rows, columns)
    height = add_wrangle(grid, "height", VEX_DIRECTORY / "height.vex", "point")

    normals = parent.createNode("normal", "normals", exact_type_name=True)
    normals.setInput(0, height)
    set_menu_choice(normals, "type", "typepoint")

    color = add_wrangle(normals, "color", VEX_DIRECTORY / "color.vex", "point")
    output = parent.createNode("null", "OUT", exact_type_name=True)
    output.setInput(0, color)
    set_sop_output(output)
    parent.layoutChildren()
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=21)
    parser.add_argument("--cols", type=int, default=21)
    parser.add_argument("--output", type=Path, required=True, help="New HIP output path")
    args = parser.parse_args()
    output = build_sop_network(args.rows, args.cols)
    cook_sop(output)
    print(f"Saved {output.path()} to {save_hip(args.output)}")


if __name__ == "__main__":
    run_cli(main)
