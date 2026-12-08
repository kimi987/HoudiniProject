"""Create and verify the Houdini terrain fixture in isolated hython processes."""

import argparse
import hashlib
import json
import subprocess
import sys
import traceback
from pathlib import Path
from tempfile import mkdtemp
from time import perf_counter

from create_sop_network import OUTPUT_SOP
from houdini_common import HOUDINI_VERSION, format_json, run_cli

TOOLS_DIRECTORY = Path(__file__).resolve().parent
DEFAULT_OUTPUT_ROOT = TOOLS_DIRECTORY.parent / "artifacts" / "smoke"
WIDTH = 640
HEIGHT = 480


def run_step(
    directory: Path, steps: list[dict], name: str, script: str, *arguments: str, expected_exit: int = 0
) -> Path:
    command = [sys.executable, "-u", str(TOOLS_DIRECTORY / script), *arguments]
    stdout_path = directory / f"{name}.stdout.log"
    stderr_path = directory / f"{name}.stderr.log"
    step = {
        "name": name,
        "command": command,
        "stdout": stdout_path.name,
        "stderr": stderr_path.name,
        "expected_exit_code": expected_exit,
        "exit_code": None,
    }
    steps.append(step)
    print(f"Running {name}: {script}", flush=True)
    started = perf_counter()
    try:
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            status = subprocess.run(command, cwd=directory, stdout=stdout, stderr=stderr, check=False)
        step["exit_code"] = status.returncode
    finally:
        step["seconds"] = round(perf_counter() - started, 3)
    if status.returncode != expected_exit:
        raise RuntimeError(
            f"{name} returned {status.returncode}, expected {expected_exit}. Full logs: {stdout_path}, {stderr_path}"
        )
    return stdout_path


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def smoke_test(directory: Path, result: dict) -> None:
    hip = directory / "terrain.hip"
    geometry_report = directory / "geometry.json"
    preview = directory / "preview.png"
    steps = result["steps"]
    scene_args = ("--hip", str(hip), "--node", OUTPUT_SOP)

    created = run_step(directory, steps, "create", "create_test_hip.py", "--output", str(hip))
    hash_before = digest(hip)
    inspected = run_step(directory, steps, "inspect", "inspect_geometry.py", *scene_args)
    run_step(directory, steps, "export", "export_geometry_report.py", *scene_args, "--output", str(geometry_report))
    run_step(directory, steps, "render", "render_preview.py", *scene_args, "--output", str(preview),
             "--width", str(WIDTH), "--height", str(HEIGHT))
    verified = run_step(directory, steps, "verify", "verify_test_hip.py", "--hip", str(hip),
                        "--report", str(geometry_report), "--preview", str(preview),
                        "--width", str(WIDTH), "--height", str(HEIGHT))

    invalid_vex = directory / "invalid.vex"
    invalid_vex.write_text("v@Cd = set(\n", encoding="utf-8")
    invalid_hip = directory / "invalid.hip"
    run_step(directory, steps, "reject_invalid_vex", "execute_vex.py", "--vex", str(invalid_vex),
             "--output-hip", str(invalid_hip), expected_exit=1)
    failure_log = (directory / "reject_invalid_vex.stderr.log").read_text(encoding="utf-8")
    if invalid_hip.exists() or any(marker not in failure_log for marker in ("Traceback", "Syntax error", "execute_vex")):
        raise AssertionError(f"Invalid VEX did not produce the expected diagnostic: {failure_log}")

    creation_report = json.loads(created.read_text(encoding="utf-8"))
    creation_report.pop("hip")
    if creation_report != json.loads(inspected.read_text(encoding="utf-8")):
        raise AssertionError("Geometry statistics changed after reopening the HIP")
    if digest(hip) != hash_before:
        raise AssertionError(f"The saved HIP changed after read-only operations: {hip}")

    result["artifacts"] = {"hip": hip.name, "geometry": geometry_report.name, "preview": preview.name}
    result["hip_sha256"] = hash_before
    result["checks"] = json.loads(verified.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    args = parser.parse_args()
    output_root = args.output_root.resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    directory = Path(mkdtemp(prefix="run-", dir=output_root))
    result = {"status": "failed", "houdini_version": list(HOUDINI_VERSION), "steps": []}
    result_path = directory / "result.json"
    try:
        smoke_test(directory, result)
        result["status"] = "passed"
    except Exception:
        result["traceback"] = traceback.format_exc()
        print(f"Smoke test failed. Full results: {result_path}", file=sys.stderr)
        raise
    finally:
        result_path.write_text(format_json(result), encoding="utf-8", newline="\n")
    print(f"Smoke test passed: {result_path}")


if __name__ == "__main__":
    run_cli(main)
