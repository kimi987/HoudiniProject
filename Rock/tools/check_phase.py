"""Check saved Houdini project acceptance evidence without rerunning hython."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKPOINT = ROOT / "checkpoints"
EVIDENCE = CHECKPOINT / "evidence"
STATUS = ROOT / "PROJECT_STATUS.md"
RECOVERY_DOCS = ("AGENTS.md", "PROJECT_STATUS.md", "ARCHITECTURE.md", "TEST_REPORT.md")
CHECKPOINT_FILES = ("terrain.hip", "geometry.json", "preview.png")
PHASE_STATES = {"NOT_STARTED", "IN_PROGRESS", "TESTING", "FAILED", "BLOCKED", "COMPLETED"}
NEW_TESTS = {
    5: {"git_snapshot", "embedded_vex", "geometry_and_preview", "input_sha256"},
    6: {"custom_grid", "wrangle_classes", "empty_sop", "bad_node", "input_preserved"},
    7: {"failed_output_absent", "corrected_retry", "concurrent_publish", "checkpoint_unchanged", "resume_after_interrupt"},
    8: {"png_decodes", "resolution", "foreground_coverage", "foreground_colors"},
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_status() -> dict[int, str]:
    rows = re.findall(r"^\| (\d) \| [^|]+ \| ([A-Z_]+) \|", STATUS.read_text(encoding="utf-8"), re.M)
    phases = {int(phase): status for phase, status in rows}
    require(len(rows) == 10 and set(phases) == set(range(10)), "Expected one status row per phase")
    require(set(phases.values()).issubset(PHASE_STATES), "Invalid project phase status")
    return phases


def git_bytes(*arguments: str) -> bytes:
    result = subprocess.run(["git", *arguments], cwd=ROOT, capture_output=True)
    if result.returncode:
        details = (result.stdout + result.stderr).decode("utf-8", errors="replace")
        raise RuntimeError(f"Git {arguments} exited {result.returncode}\n{details}")
    return result.stdout


def git_output(*arguments: str) -> str:
    return git_bytes(*arguments).decode("utf-8", errors="replace").rstrip()


def committed_phases() -> dict[int, str]:
    commits = {}
    history = git_output("log", "--format=%H%x09%s", "--", STATUS.name)
    for line in history.splitlines():
        match = re.fullmatch(r"([0-9a-f]+)\tHoudini phase ([0-9]): .+", line)
        if match:
            commits.setdefault(int(match[2]), match[1])
    return commits


def first_pending_phase(phases: dict[int, str], commits: dict[int, str]) -> int | None:
    return next((phase for phase in range(10) if phases[phase] != "COMPLETED" or phase not in commits), None)


def checkpoint_hashes() -> dict:
    manifest = read_json(CHECKPOINT / "sha256.json")
    require(set(manifest) == set(CHECKPOINT_FILES), "Checkpoint manifest omits a required file")
    for name, expected in manifest.items():
        require(sha256(CHECKPOINT / name) == expected, f"Checkpoint SHA-256 mismatch: {name}")
    return manifest


def check_baseline() -> None:
    for name in RECOVERY_DOCS:
        require(bool((ROOT / name).read_text(encoding="utf-8").strip()), f"Empty recovery document: {name}")
    load_status()
    checkpoint_hashes()


def check_environment() -> None:
    report = read_json(EVIDENCE / "phase-01.json")
    environment = report["environment"]
    require(report["run"]["exit_code"] == 0 and not report["stderr"].strip(), "hython probe failed")
    require(environment["status"] == "passed" and environment["houdini_version"] == [20, 5, 487],
            "Houdini build verification failed")
    require(environment["python_version"].startswith("3.11.7 ") and not environment["ui_available"],
            "Python version or headless HOM verification failed")
    grid = environment["grid"]
    require((grid["points"], grid["primitives"]) == (4, 1) and not grid["errors"] and not grid["warnings"],
            "Environment Grid cook mismatched")


def check_cli_baseline() -> None:
    report = read_json(EVIDENCE / "phase-02.json")
    for name in ("create-network", "create-test", "export", "inspect", "render-karma", "valid-vex"):
        require(report[name]["exit_code"] == 0 and report[name]["stdout"].strip(), f"CLI did not pass: {name}")
    for name, diagnostic in {"invalid-vex": "Syntax error", "missing-hip": "FileNotFoundError",
                             "missing-node": "No SOP node", "same-hip": "FileExistsError"}.items():
        step = report[name]
        require(step["exit_code"] == 1 and "Traceback" in step["stderr"] and diagnostic in step["stderr"],
                f"Missing expected diagnostic: {name}")
    require(json.loads(report["inspect"]["stdout"]) == report["exported_geometry"], "CLI reports disagree")


def check_smoke() -> None:
    evidence = read_json(EVIDENCE / "phase-03.json")
    report = evidence["result"]
    require(report["status"] == "passed" and report["houdini_version"] == [20, 5, 487], "Smoke test failed")
    require(report["hip_sha256"] == checkpoint_hashes()["terrain.hip"], "Saved HIP hash differs from smoke test")
    names = ("create", "inspect", "export", "render", "verify", "reject_invalid_vex")
    require(tuple(step["name"] for step in report["steps"]) == names, "Missing smoke test steps")
    for step, expected in zip(report["steps"], (0, 0, 0, 0, 0, 1), strict=True):
        require(step["exit_code"] == step["expected_exit_code"] == expected,
                f"Wrong exit code for {step['name']}")
        require(all(step[stream] in evidence["logs"] for stream in ("stdout", "stderr")),
                f"Missing original logs for {step['name']}")
    geometry = report["checks"]["geometry"]
    require((geometry["point_count"], geometry["primitive_count"], geometry["vertex_count"]) == (441, 400, 1600),
            "Smoke topology mismatched")
    require((geometry["validated_center_points"], geometry["validated_edge_points"]) == (1, 80),
            "Smoke point validation mismatched")
    plain_geometry = {key: value for key, value in geometry.items() if not key.startswith("validated_")}
    require(plain_geometry == read_json(CHECKPOINT / "geometry.json"), "Checkpoint geometry differs from smoke test")
    require((report["checks"]["preview"]["width"], report["checks"]["preview"]["height"]) == (640, 480),
            "Smoke preview resolution mismatched")
    require("Syntax error" in evidence["logs"]["reject_invalid_vex.stderr.log"], "VEX negative evidence missing")


def check_standards() -> None:
    report = read_json(EVIDENCE / "phase-04.json")
    require(report["exit_code"] == 0 and report["powershell_parsed"] and report["python_parsed"] >= 10,
            "Static script checks failed")
    required = {"AGENTS.md", "docs/python-style.md", "docs/vex-style.md", "docs/houdini-20.5-api.md",
                "docs/automation-testing.md"}
    require(required.issubset(report["markdown_checked"]), "Standards documents were not all checked")
    require(read_json(EVIDENCE / "phase-03.json")["result"]["status"] == "passed", "Documented smoke command failed")


def check_new_tests(phase: int) -> None:
    report = read_json(EVIDENCE / f"phase-{phase:02}.json")
    require(report["status"] == "passed", f"Phase {phase} tests did not pass")
    checks = report["checks"]
    require(set(checks) == NEW_TESTS[phase] and all(value is True for value in checks.values()),
            f"Phase {phase} required checks did not pass: {checks}")
    manifest = checkpoint_hashes()
    require(report["checkpoint_sha256"] == manifest["terrain.hip"], "Tested HIP differs from checkpoint")
    if phase == 8:
        require(report["artist_review"] == "NEEDS_ARTIST_REVIEW", "Missing separate artist review status")
        require(report["preview_sha256"] == manifest["preview.png"] and report["launcher"]["exit_code"] == 0,
                "PNG checked by the preview tool differs from the versioned cache")


def check_commit_scope(commit: str, prefix: str) -> None:
    paths = git_output("diff-tree", "--root", "--no-commit-id", "--name-only", "-r", commit).splitlines()
    require(paths and all(path.startswith(prefix) for path in paths), f"Out-of-scope changes in {commit}: {paths}")


def audit_delivery() -> dict:
    phases = load_status()
    commits = committed_phases()
    prefix = git_output("rev-parse", "--show-prefix")
    require(prefix == "Rock/", f"Expected the Rock project in the parent Git repository, got {prefix!r}")
    for phase in range(9):
        require(phases[phase] == "COMPLETED" and phase in commits, f"Phase {phase} has no completed commit")
        check_phase(phase)
        check_commit_scope(commits[phase], prefix)
        record = f"phase-{phase:02}.json"
        committed = git_bytes("cat-file", "blob", f"HEAD:{prefix}checkpoints/evidence/{record}")
        require(json.loads(committed.decode("utf-8-sig")) == read_json(EVIDENCE / record),
                f"Committed evidence differs from the working file: {record}")

    manifest = checkpoint_hashes()
    committed_manifest = git_bytes("cat-file", "blob", f"HEAD:{prefix}checkpoints/sha256.json")
    require(json.loads(committed_manifest.decode("utf-8-sig")) == manifest, "Committed checkpoint manifest differs")
    for name, expected in manifest.items():
        content = git_bytes("cat-file", "blob", f"HEAD:{prefix}checkpoints/{name}")
        require(hashlib.sha256(content).hexdigest() == expected, f"Committed checkpoint differs: {name}")

    base = read_json(EVIDENCE / "phase-00.json")["source_commit"]
    git_output("diff", "--check", base, "--", ".")
    require("NEEDS_ARTIST_REVIEW" in STATUS.read_text(encoding="utf-8"), "Artist review must remain separately listed")
    return {"phase_commits": {phase: commits[phase] for phase in range(9)}, "checkpoint_sha256": manifest,
            "scope": prefix, "artist_review": "NEEDS_ARTIST_REVIEW"}


def check_phase(phase: int) -> None:
    if phase == 9:
        audit_delivery()
    elif phase >= 5:
        check_new_tests(phase)
    else:
        (check_baseline, check_environment, check_cli_baseline, check_smoke, check_standards)[phase]()


def resume_project() -> None:
    check_baseline()
    phases = load_status()
    working_tree = git_output("status", "--short", "--", ".")
    commits = committed_phases()
    pending = first_pending_phase(phases, commits)
    if working_tree:
        print(f"Rock worktree changes:\n{working_tree}")
    for phase in range(10 if pending is None else pending):
        check_phase(phase)
    if pending is None:
        check_commit_scope(commits[9], git_output("rev-parse", "--show-prefix"))
        final_report = read_json(EVIDENCE / "phase-09.json")
        require(final_report["status"] == "passed", "Final audit receipt is incomplete")
        committed = git_bytes("cat-file", "blob", f"{commits[9]}:Rock/checkpoints/evidence/phase-09.json")
        require(json.loads(committed.decode("utf-8-sig")) == final_report, "Final audit receipt differs from Git")
        print("Phases 0–9 complete; saved evidence verified")
    elif phases[pending] == "COMPLETED":
        check_phase(pending)
        print(f"Resume Phase {pending} (acceptance passed; commit pending)")
    else:
        print(f"Resume Phase {pending} ({phases[pending]})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", type=int, nargs="?", choices=range(10))
    args = parser.parse_args()
    if args.phase is None:
        resume_project()
        return
    check_phase(args.phase)
    print(f"Phase {args.phase} acceptance evidence passed")


if __name__ == "__main__":
    main()
