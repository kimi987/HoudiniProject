"""Check empty SOP reporting, invalid node errors, and HIP input protection."""

import argparse
import json
import shutil
import sys
import traceback
from pathlib import Path
from tempfile import mkdtemp

import hou

from create_sop_network import OUTPUT_SOP
from houdini_common import format_json, run_cli, save_hip
from run_smoke_test import digest, run_step

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT = PROJECT_ROOT / "checkpoints" / "terrain.hip"
DEFAULT_OUTPUT_ROOT = PROJECT_ROOT / "artifacts" / "phase-06"


def check_cli_io(directory: Path, result: dict) -> None:
    steps = result["steps"]
    checks = result["checks"]
    checkout_hash = digest(CHECKPOINT)

    hou.hipFile.clear(suppress_save_prompt=True)
    parent = hou.node("/obj").createNode("geo", "empty_fixture", run_init_scripts=False)
    empty = parent.createNode("null", "OUT", exact_type_name=True)
    empty_node = empty.path()
    empty_hip = save_hip(directory / "空 几何.hip")
    empty_report = directory / "空 统计.json"
    run_step(directory, steps, "empty_sop", "export_geometry_report.py", "--hip", str(empty_hip),
             "--node", empty_node, "--output", str(empty_report))
    geometry = json.loads(empty_report.read_text(encoding="utf-8"))
    if (geometry["point_count"], geometry["primitive_count"], geometry["vertex_count"], geometry["bounds"]) != (0, 0, 0, None):
        raise AssertionError(f"Unexpected empty SOP geometry: {geometry}")
    checks["empty_sop"] = True

    missing_node = "/obj/terrain/does_not_exist"
    run_step(directory, steps, "bad_node", "inspect_geometry.py", "--hip", str(CHECKPOINT),
             "--node", missing_node, expected_exit=1)
    diagnostic = (directory / "bad_node.stderr.log").read_text(encoding="utf-8")
    if any(marker not in diagnostic for marker in ("Traceback", "No SOP node at", missing_node)):
        raise AssertionError(f"Missing invalid node diagnostic: {diagnostic}")
    checks["bad_node"] = True

    case_input = directory / "保留 输入.hip"
    shutil.copyfile(CHECKPOINT, case_input)
    vex = directory / "着色 测试.vex"
    vex.write_text("v@Cd = {0.25, 0.5, 0.75};\n", encoding="utf-8")
    run_step(directory, steps, "input_preserved", "execute_vex.py", "--vex", str(vex),
             "--hip", str(case_input), "--node", OUTPUT_SOP, "--output-hip", str(case_input), expected_exit=1)
    diagnostic = (directory / "input_preserved.stderr.log").read_text(encoding="utf-8")
    if any(marker not in diagnostic for marker in ("Traceback", "FileExistsError", case_input.name)):
        raise AssertionError(f"Missing collision diagnostic: {diagnostic}")
    if digest(case_input) != checkout_hash or digest(CHECKPOINT) != checkout_hash:
        raise AssertionError("The HIP input or checkout checkpoint changed")
    checks["input_preserved"] = True
    result["hip_sha256"] = checkout_hash


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    args = parser.parse_args()
    output_root = args.output_root.resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    directory = Path(mkdtemp(prefix="cli-io-", dir=output_root))
    result_path = directory / "result.json"
    result = {
        "status": "failed",
        "checks": {"empty_sop": False, "bad_node": False, "input_preserved": False},
        "steps": [],
        "run_directory": str(directory),
    }
    try:
        check_cli_io(directory, result)
        result["status"] = "passed"
    except Exception:
        result["traceback"] = traceback.format_exc()
        print(f"CLI I/O checks failed: {result_path}", file=sys.stderr)
        raise
    finally:
        result_path.write_text(format_json(result), encoding="utf-8", newline="\n")
    print(f"CLI I/O checks passed: {result_path}")


if __name__ == "__main__":
    run_cli(main)
