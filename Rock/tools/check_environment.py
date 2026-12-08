"""Probe the installed Houdini build from its own hython interpreter."""

import argparse
import json
import os
import sys
import traceback
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True, help="New JSON report path")
    args = parser.parse_args()

    report = {
        "status": "failed",
        "expected_houdini_version": [20, 5, 487],
        "executable": sys.executable,
        "python_version": sys.version,
        "package_processing_disabled": os.environ.get("HOUDINI_PACKAGE_SKIP") == "1",
        "user_env_disabled": os.environ.get("HOUDINI_NO_ENV_FILE") == "1",
    }
    try:
        import hou

        report.update(
            houdini_version=list(hou.applicationVersion()),
            hom_module=hou.__file__,
            installation=hou.getenv("HFS"),
            license=hou.licenseCategory().name(),
            ui_available=hou.isUIAvailable(),
            preferences=hou.getenv("HOUDINI_USER_PREF_DIR"),
            houdini_path=list(hou.houdiniPath()),
        )
        if report["houdini_version"] != report["expected_houdini_version"]:
            raise RuntimeError(f"Expected Houdini 20.5.487, got {hou.applicationVersionString()}")

        container = hou.node("/obj").createNode("geo", "environment_probe", run_init_scripts=False)
        grid = container.createNode("grid", "grid", exact_type_name=True)
        grid.parm("rows").set(2)
        grid.parm("cols").set(2)
        grid.cook(force=True)
        geometry = grid.geometry()
        grid_report = {
            "node": grid.path(),
            "node_type": grid.type().name(),
            "points": geometry.intrinsicValue("pointcount"),
            "primitives": geometry.intrinsicValue("primitivecount"),
            "errors": list(grid.errors()),
            "warnings": list(grid.warnings()),
        }
        report["grid"] = grid_report
        if grid_report["errors"] or (grid_report["points"], grid_report["primitives"]) != (4, 1):
            raise RuntimeError(f"Unexpected Grid cook result: {grid_report}")
        report["status"] = "passed"
    except Exception:
        report["traceback"] = traceback.format_exc()
        print(report["traceback"], file=sys.stderr, end="")

    with args.report.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, ensure_ascii=False)
        output.write("\n")
    print(f"Environment check {report['status']}: {args.report.resolve()}")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
