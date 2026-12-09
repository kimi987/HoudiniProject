"""Cook a KTT stage, check geometry and save a new standalone HIP checkpoint."""

import argparse
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.python.build.network import STAGES, build_scene
from src.python.inspect.geometry import check_geometry
from src.python.utilities.hom import cook, finish_report, new_output, run_cli, save_hip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=int, choices=STAGES, required=True)
    parser.add_argument("--hip", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--size", type=float, nargs=3, default=(4, 2, 5))
    parser.add_argument("--seed", type=int, default=1234)
    parser.add_argument("--final", action="store_true")
    parser.add_argument("--separation", type=float, default=0.0)
    args = parser.parse_args()
    if not all(0.25 <= size <= 50.0 for size in args.size) or not 0 <= args.seed <= 65535:
        parser.error("Size must be 0.25..50 on every axis and seed must be 0..65535")
    if not 0.0 <= args.separation <= 0.8:
        parser.error("Separation must be 0..0.8")
    new_output(args.hip)
    new_output(args.report)
    options = dict(zip(("size_x", "size_y", "size_z"), args.size, strict=True))
    options.update(seed=args.seed, quality=int(args.final), separation=args.separation, output_mode=int(args.stage == 7))
    _, output, _ = build_scene(args.stage, options)
    start = perf_counter()
    geometry = cook(output)
    seconds = perf_counter() - start
    report = check_geometry(geometry, args.stage)
    save_hip(args.hip)
    finish_report({"status": "PASS", "stage": args.stage, "name": STAGES[args.stage], "parameters": options,
                   "hip": str(args.hip), "node": output.path(), "cook_seconds": seconds, "geometry": report}, args.report)


if __name__ == "__main__":
    run_cli(main)
