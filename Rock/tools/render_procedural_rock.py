"""Render the studio saved in a procedural-rock HIP to a new PNG."""

import argparse
from pathlib import Path

import hou

from houdini_common import cook_sop, load_sop, new_output, positive_int, run_cli, staged_output
from rock_geometry import ROCK_OUTPUT, SEED_RANGE
from rock_studio import ROCK_CAMERA, ROCK_RENDER


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hip", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="New PNG output path")
    parser.add_argument("--seed", type=int, help="Optional in-memory seed change")
    parser.add_argument("--width", type=positive_int)
    parser.add_argument("--height", type=positive_int)
    parser.add_argument("--samples", type=positive_int)
    args = parser.parse_args()
    if args.seed is not None and not SEED_RANGE[0] <= args.seed <= SEED_RANGE[1]:
        parser.error(f"seed must be between {SEED_RANGE[0]} and {SEED_RANGE[1]}")
    output = new_output(args.output, (".png",))

    sop = load_sop(args.hip, ROCK_OUTPUT)
    camera = hou.node(ROCK_CAMERA)
    render = hou.node(ROCK_RENDER)
    if not isinstance(camera, hou.ObjNode) or not isinstance(render, hou.RopNode):
        raise ValueError(f"Rock studio is missing from {args.hip}")
    if args.seed is not None:
        sop.parent().parm("rock_seed").set(args.seed)
    cook_sop(sop)
    if args.width is not None:
        camera.parm("resx").set(args.width)
    if args.height is not None:
        camera.parm("resy").set(args.height)
    if args.samples is not None:
        render.parm("pathtracedsamples").set(args.samples)

    with staged_output(output) as staged_path:
        render.parm("picture").set(staged_path.as_posix())
        try:
            render.render(frame_range=(1, 1), verbose=True)
        except hou.Error as error:
            diagnostics = "\n".join(render.errors() + render.warnings())
            raise RuntimeError(f"Karma CPU render failed at {render.path()}\n{diagnostics}") from error
        if render.errors():
            raise RuntimeError("\n".join(render.errors()))
    print(f"Saved {render.parm('resolutionx').eval()}x{render.parm('resolutiony').eval()} rock preview to {output}")


if __name__ == "__main__":
    run_cli(main)
