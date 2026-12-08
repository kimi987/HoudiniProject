"""Verify output retry, concurrent publication and checkpoint integrity."""

import argparse
import json
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import mkdtemp
from threading import Barrier

from create_sop_network import OUTPUT_SOP
from houdini_common import cook_sop, format_json, load_sop, run_cli, staged_output
from run_smoke_test import digest, run_step

PROJECT_DIRECTORY = Path(__file__).resolve().parent.parent
OUTPUT_ROOT = PROJECT_DIRECTORY / "artifacts" / "phase-07"
CHECKPOINT = PROJECT_DIRECTORY / "checkpoints" / "terrain.hip"


def check_retry(directory: Path, steps: list[dict], checks: dict[str, bool]) -> None:
    output = directory / "retry.hip"
    vex = directory / "retry.vex"
    arguments = ("--vex", str(vex), "--hip", str(CHECKPOINT), "--node", OUTPUT_SOP, "--output-hip", str(output))
    vex.write_text("v@Cd = set(\n", encoding="utf-8")
    run_step(directory, steps, "initial_failure", "execute_vex.py", *arguments, expected_exit=1)
    stderr = (directory / "initial_failure.stderr.log").read_text(encoding="utf-8")
    if any(marker not in stderr for marker in ("Traceback", "Syntax error", "execute_vex")):
        raise AssertionError(f"Missing VEX compilation diagnostic: {stderr}")
    if output.exists() or output.is_symlink() or any(directory.glob(".houdini-*")):
        raise AssertionError(f"Failed invocation left a published or staged output for {output}")
    checks["failed_output_absent"] = True

    vex.write_text("i@retry_marker = 73;\n", encoding="utf-8")
    report_path = run_step(directory, steps, "corrected_retry", "execute_vex.py", *arguments)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    geometry = cook_sop(load_sop(output, report["node"]))
    values = tuple(geometry.pointIntAttribValues("retry_marker"))
    if geometry.intrinsicValue("pointcount") != 441 or values != (73,) * 441:
        raise AssertionError(f"Saved retry HIP does not contain the corrected marker on all points: {output}")
    checks["corrected_retry"] = True


def attempt_publish(output: Path, content: bytes, both_staged: Barrier) -> bool:
    try:
        with staged_output(output) as staged_path:
            staged_path.write_bytes(content)
            both_staged.wait(timeout=30)
    except FileExistsError:
        return False
    return True


def check_publish(directory: Path, checks: dict[str, bool]) -> None:
    publish_directory = directory / "publish"
    publish_directory.mkdir()
    output = publish_directory / "artifact.bin"
    candidates = (b"first artifact\n" * 8192, b"second artifact\n" * 4097)
    both_staged = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(attempt_publish, output, content, both_staged) for content in candidates]
        outcomes = [job.result() for job in jobs]
    if outcomes.count(True) != 1:
        raise AssertionError(f"Expected one winner and one collision, got {outcomes}")
    if output.read_bytes() != candidates[outcomes.index(True)]:
        raise AssertionError(f"Published artifact differs from the winning staged bytes: {output}")
    if any(publish_directory.glob(".houdini-*")):
        raise AssertionError(f"Concurrent publishers left staged output in {publish_directory}")
    checks["concurrent_publish"] = True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    root = args.output_root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    directory = Path(mkdtemp(prefix="retry-and-publish-", dir=root))
    checks = {
        "failed_output_absent": False,
        "corrected_retry": False,
        "concurrent_publish": False,
        "checkpoint_unchanged": False,
    }
    result = {
        "status": "failed",
        "checks": checks,
        "checkpoint_sha256": None,
        "steps": [],
        "run_directory": str(directory),
    }
    result_path = directory / "result.json"
    try:
        checkpoint_sha256 = digest(CHECKPOINT)
        result["checkpoint_sha256"] = checkpoint_sha256
        with ThreadPoolExecutor(max_workers=1) as pool:
            publication = pool.submit(check_publish, directory, checks)
            with redirect_stdout(sys.stderr):
                check_retry(directory, result["steps"], checks)
            publication.result()
        if digest(CHECKPOINT) != checkpoint_sha256:
            raise AssertionError(f"Checkpoint SHA-256 changed: {CHECKPOINT}")
        checks["checkpoint_unchanged"] = True
        result["status"] = "passed"
    except Exception:
        result["traceback"] = traceback.format_exc()
        print(f"Retry and publication checks failed. Full results: {result_path}", file=sys.stderr)
        raise
    finally:
        result_path.write_text(format_json(result), encoding="utf-8", newline="\n")
    print(format_json(result), end="")


if __name__ == "__main__":
    run_cli(main)
