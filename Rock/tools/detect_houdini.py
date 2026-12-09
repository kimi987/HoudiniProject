"""Verify the target hython build, SOP node types and an actual closed Box cook."""

import argparse
import json
import os
import sys
from pathlib import Path

import hou


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    version = hou.applicationVersion()
    if version != (20, 5, 487):
        raise RuntimeError(f"Required Houdini 20.5.487, found {version}")

    obj = hou.node("/obj").createNode("geo", "environment_probe", run_init_scripts=False)
    box = obj.createNode("box", exact_type_name=True)
    box.cook(force=True)
    geometry = box.geometry()
    counts = (geometry.intrinsicValue("pointcount"), geometry.intrinsicValue("primitivecount"))
    if counts != (8, 6) or box.errors():
        raise RuntimeError((counts, box.errors()))

    nodes = {}
    requested = {
        "Sop": ("box", "attribwrangle", "voronoifracture", "clip::2.0", "normal", "subnet", "output",
                "uvunwrap", "uvflatten::3.0", "convexhull", "polyreduce::2.0", "rop_fbx", "vdbfrompolygons", "convertvdb"),
        "Driver": ("karma", "filmboxfbx"),
        "Object": ("cam", "hlight::2.0", "envlight", "cop2net"),
        "Cop2": ("file", "noise", "rop_comp", "constant"),
    }
    for category, wanted in requested.items():
        known = hou.nodeTypeCategories().get(category)
        nodes[category] = {item: bool(known and known.nodeType(item)) for item in wanted}

    report = json.dumps({
        "status": "PASS", "houdini_version": version, "hython": sys.executable,
        "python": sys.version, "HFS": hou.getenv("HFS"), "license": hou.licenseCategory().name(),
        "headless": not hou.isUIAvailable(), "packages_disabled": os.environ.get("HOUDINI_PACKAGE_SKIP") == "1",
        "box": {"points": counts[0], "primitives": counts[1], "warnings": box.warnings()},
        "hom": {"SopNode.geometry": callable(hou.SopNode.geometry),
                "OpNode.createDigitalAsset": callable(hou.OpNode.createDigitalAsset),
                "RopNode.render": callable(hou.RopNode.render)},
        "node_types": nodes,
    }, indent=2) + "\n"
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        with args.report.open("x", encoding="utf-8", newline="\n") as output:
            output.write(report)
    print(report, end="")


if __name__ == "__main__":
    main()
