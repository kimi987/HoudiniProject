"""Verify the saved terrain fixture, its JSON report and decoded PNG."""

import argparse
import json
import math
from pathlib import Path

from PySide2.QtGui import QImage

from create_sop_network import OUTPUT_SOP
from houdini_common import format_json, load_sop, positive_int, run_cli
from inspect_geometry import geometry_report

TOLERANCE = 1e-6


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def near(value: float, expected: float) -> bool:
    return math.isclose(value, expected, rel_tol=0.0, abs_tol=TOLERANCE)


def verify_geometry(hip_path: Path, report_path: Path) -> dict:
    sop = load_sop(hip_path, OUTPUT_SOP)
    report = geometry_report(sop)
    saved_report = json.loads(report_path.read_text(encoding="utf-8"))
    check(report == saved_report, f"Fresh SOP statistics differ from {report_path}: {report}")
    counts = (report["point_count"], report["primitive_count"], report["vertex_count"])
    check(counts == (441, 400, 1600), f"Unexpected topology counts: {counts}")
    check(report["bounds"] == {"min": [-1.0, 0.0, -1.0], "max": [1.0, 0.25, 1.0]},
          f"Unexpected bounds: {report['bounds']}")
    check(not report["warnings"], f"Unexpected SOP warnings: {report['warnings']}")

    expected_nodes = (
        ("OUT", "null"), ("color", "attribwrangle"), ("normals", "normal"),
        ("height", "attribwrangle"), ("grid", "grid"),
    )
    node = sop
    for name, node_type in expected_nodes:
        check(node is not None and (node.name(), node.type().name()) == (name, node_type),
              f"Expected {name} ({node_type}), found {node}")
        check(not node.errors() and not node.warnings(), f"SOP diagnostics at {node.path()}")
        node = node.input(0)
    check(node is None, f"Unexpected Grid input: {node}")
    check(sop.isDisplayFlagSet() and sop.isRenderFlagSet(), "OUT display or render flag is missing")

    geometry = sop.geometry()
    check(all(len(primitive.vertices()) == 4 for primitive in geometry.prims()),
          "Grid contains a non-quad primitive")
    point_attributes = {item["name"]: item for item in report["attributes"]["point"]}
    for name in ("P", "N", "Cd"):
        check(point_attributes.get(name) == {"name": name, "type": "Float", "size": 3, "array": False},
              f"Expected point vector {name}, found {point_attributes.get(name)}")

    center_count = 0
    edge_count = 0
    for point in geometry.points():
        x, y, z = point.position()
        expected_height = 0.25 * (1.0 - x * x) * (1.0 - z * z)
        check(near(y, expected_height), f"Point {point.number()} height {y}, expected {expected_height}")

        nx, ny, nz = point.attribValue("N")
        check(near(math.hypot(nx, ny, nz), 1.0) and ny > 0.0,
              f"Point {point.number()} has invalid normal {(nx, ny, nz)}")
        fraction = 4.0 * expected_height
        expected_color = (0.10 + 0.80 * fraction, 0.24 + 0.40 * fraction, 0.46 - 0.22 * fraction)
        color = point.attribValue("Cd")
        check(all(0.0 <= channel <= 1.0 and near(channel, expected)
                  for channel, expected in zip(color, expected_color, strict=True)),
              f"Point {point.number()} color {color}, expected {expected_color}")

        if near(x, 0.0) and near(z, 0.0):
            check(near(y, 0.25) and near(ny, 1.0), "Center height or normal is incorrect")
            center_count += 1
        if near(abs(x), 1.0) or near(abs(z), 1.0):
            check(near(y, 0.0), f"Grid edge point {point.number()} is elevated")
            edge_count += 1

    check((center_count, edge_count) == (1, 80), f"Expected 1 center and 80 edge points, got {center_count}, {edge_count}")
    report["validated_center_points"] = center_count
    report["validated_edge_points"] = edge_count
    return report


def verify_preview(path: Path, width: int, height: int) -> dict:
    image = QImage(str(path))
    check(not image.isNull(), f"Unable to decode PNG {path}")
    check((image.width(), image.height()) == (width, height),
          f"Expected PNG {width}x{height}, got {image.width()}x{image.height()}")
    center = image.pixelColor(width // 2, height // 2)
    corner = image.pixelColor(0, 0)
    check(center.alpha() > 0 and center != corner, "Preview center does not contain visible terrain")
    return {"width": width, "height": height, "center_rgba": list(center.getRgb())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hip", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--preview", type=Path, required=True)
    parser.add_argument("--width", type=positive_int, required=True)
    parser.add_argument("--height", type=positive_int, required=True)
    args = parser.parse_args()

    result = {
        "geometry": verify_geometry(args.hip, args.report),
        "preview": verify_preview(args.preview, args.width, args.height),
    }
    print(format_json(result), end="")


if __name__ == "__main__":
    run_cli(main)
