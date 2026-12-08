"""Cook a SOP in an input HIP and print its geometry statistics as JSON."""

import argparse

import hou

from houdini_common import add_scene_arguments, cook_sop, format_json, load_sop, run_cli


def geometry_report(sop: hou.SopNode) -> dict:
    geometry = cook_sop(sop)
    point_count = geometry.intrinsicValue("pointcount")
    bounds = None
    if point_count:
        box = geometry.boundingBox()
        bounds = {"min": list(box.minvec()), "max": list(box.maxvec())}

    attributes = {
        "point": geometry.pointAttribs(),
        "vertex": geometry.vertexAttribs(),
        "primitive": geometry.primAttribs(),
        "detail": geometry.globalAttribs(),
    }
    return {
        "node": sop.path(),
        "node_type": sop.type().nameWithCategory(),
        "point_count": point_count,
        "primitive_count": geometry.intrinsicValue("primitivecount"),
        "vertex_count": geometry.intrinsicValue("vertexcount"),
        "bounds": bounds,
        "attributes": {
            owner: [
                {
                    "name": attribute.name(),
                    "type": attribute.dataType().name(),
                    "size": attribute.size(),
                    "array": attribute.isArrayType(),
                }
                for attribute in sorted(items, key=lambda item: item.name())
            ]
            for owner, items in attributes.items()
        },
        "warnings": list(sop.warnings()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_scene_arguments(parser)
    args = parser.parse_args()
    print(format_json(geometry_report(load_sop(args.hip, args.node))), end="")


if __name__ == "__main__":
    run_cli(main)
