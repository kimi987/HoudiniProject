"""Exercise custom Grid dimensions and Wrangle classes through the CLI tools."""

import argparse
import json
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import mkdtemp

from create_sop_network import OUTPUT_SOP
from houdini_common import cook_sop, format_json, load_sop, run_cli
from run_smoke_test import digest, run_step

OUTPUT_ROOT = Path(__file__).resolve().parent.parent / "artifacts" / "phase-06"
ATTRIBUTE_NAME = "cli_owner_marker"
ATTRIBUTE_VALUE = 42
OWNER_COUNTS = {"point": 24, "primitive": 15, "vertex": 60, "detail": 1}


def check_custom_grid(directory: Path, steps: list[dict]) -> Path:
    hip_path = directory / "grid.hip"
    run_step(directory, steps, "create_grid", "create_sop_network.py", "--rows", "4", "--cols", "6",
             "--output", str(hip_path))
    inspection_path = run_step(directory, steps, "inspect_grid", "inspect_geometry.py", "--hip", str(hip_path),
                               "--node", OUTPUT_SOP)
    report = json.loads(inspection_path.read_text(encoding="utf-8"))
    counts = {owner: report[f"{owner}_count"] for owner in ("point", "primitive", "vertex")}
    expected = {owner: OWNER_COUNTS[owner] for owner in counts}
    if counts != expected:
        raise AssertionError(f"4x6 Grid counts were {counts}, expected {expected}")
    geometry = cook_sop(load_sop(hip_path, OUTPUT_SOP))
    if any(len(primitive.vertices()) != 4 for primitive in geometry.prims()):
        raise AssertionError("4x6 Grid contains a non-quad primitive")
    return hip_path


def run_wrangle(directory: Path, steps: list[dict], source: Path, vex: Path, owner: str) -> tuple[Path, dict]:
    output = directory / f"wrangle_{owner}.hip"
    report_path = run_step(directory, steps, f"wrangle_{owner}", "execute_vex.py", "--hip", str(source),
                           "--node", OUTPUT_SOP, "--vex", str(vex), "--run-over", owner,
                           "--output-hip", str(output))
    return output, json.loads(report_path.read_text(encoding="utf-8"))


def verify_wrangle(owner: str, hip_path: Path, report: dict) -> None:
    found = {
        attribute_owner: attribute
        for attribute_owner, attributes in report["attributes"].items()
        for attribute in attributes
        if attribute["name"] == ATTRIBUTE_NAME
    }
    expected = {owner: {"name": ATTRIBUTE_NAME, "type": "Int", "size": 1, "array": False}}
    if found != expected:
        raise AssertionError(f"{owner} Wrangle reported {found}, expected {expected}")

    geometry = cook_sop(load_sop(hip_path, report["node"]))
    values_by_owner = {
        "point": geometry.pointIntAttribValues,
        "primitive": geometry.primIntAttribValues,
        "vertex": geometry.vertexIntAttribValues,
        "detail": lambda name: (geometry.attribValue(name),),
    }
    values = tuple(values_by_owner[owner](ATTRIBUTE_NAME))
    if values != (ATTRIBUTE_VALUE,) * OWNER_COUNTS[owner]:
        raise AssertionError(f"{owner} Wrangle wrote unexpected values: {values}")


def check_wrangle_classes(directory: Path, steps: list[dict], source: Path) -> None:
    hip_before = digest(source)
    vex = directory / "owner_marker.vex"
    vex.write_text(f"i@{ATTRIBUTE_NAME} = {ATTRIBUTE_VALUE};\n", encoding="utf-8")
    with ThreadPoolExecutor(max_workers=len(OWNER_COUNTS)) as pool:
        jobs = {owner: pool.submit(run_wrangle, directory, steps, source, vex, owner) for owner in OWNER_COUNTS}
        for owner, job in jobs.items():
            verify_wrangle(owner, *job.result())
    if digest(source) != hip_before:
        raise AssertionError(f"Wrangle CLI modified its input HIP: {source}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    root = args.output_root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    directory = Path(mkdtemp(prefix="geometry-", dir=root))
    result = {
        "status": "failed",
        "checks": {"custom_grid": False, "wrangle_classes": False},
        "steps": [],
        "run_directory": str(directory),
    }
    result_path = directory / "result.json"
    try:
        with redirect_stdout(sys.stderr):
            source = check_custom_grid(directory, result["steps"])
            result["checks"]["custom_grid"] = True
            check_wrangle_classes(directory, result["steps"], source)
            result["checks"]["wrangle_classes"] = True
        result["status"] = "passed"
    except Exception:
        result["traceback"] = traceback.format_exc()
        print(f"Geometry CLI checks failed. Full results: {result_path}", file=sys.stderr)
        raise
    finally:
        result_path.write_text(format_json(result), encoding="utf-8", newline="\n")
    print(format_json(result), end="")


if __name__ == "__main__":
    run_cli(main)
