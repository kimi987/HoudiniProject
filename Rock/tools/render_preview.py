"""Render a standalone PNG preview of SOP-local geometry with Karma CPU."""

import argparse
from pathlib import Path

import hou

from houdini_common import (
    add_scene_arguments,
    cook_sop,
    load_sop,
    new_output,
    positive_int,
    run_cli,
    set_menu_choice,
    set_sop_output,
    staged_output,
)


def build_preview_scene(geometry: hou.Geometry, width: int, height: int) -> hou.RopNode:
    bounds = geometry.boundingBox()
    center = bounds.center()
    span = bounds.sizevec().length() or 1.0

    hou.hipFile.clear(suppress_save_prompt=True)
    objects = hou.node("/obj")
    preview = objects.createNode("geo", "preview", run_init_scripts=False)
    stash = preview.createNode("stash", "source_geometry", exact_type_name=True)
    stash.parm("stash").set(geometry)
    set_sop_output(stash)

    material = hou.node("/mat").createNode("principledshader::2.0", "preview_material", exact_type_name=True)
    material.parmTuple("basecolor").set((0.7, 0.7, 0.7))
    material.parm("basecolor_usePointColor").set(1)
    preview.parm("shop_materialpath").set(material.path())

    target = objects.createNode("null", "target", exact_type_name=True)
    target.parmTuple("t").set(center)
    camera = objects.createNode("cam", "preview_camera", exact_type_name=True)
    camera.parmTuple("t").set(center + hou.Vector3(1.4, 1.15, 1.6) * span)
    camera.parm("lookatpath").set(target.path())
    set_menu_choice(camera, "projection", "ortho")
    camera.parm("orthowidth").set(span * 1.15 * max(1.0, width / height))
    camera.parmTuple("res").set((width, height))

    light = objects.createNode("hlight", "key_light", exact_type_name=True)
    light.parmTuple("t").set(center + hou.Vector3(-1.0, 1.5, 0.8) * span)
    light.parm("light_intensity").set(0.75 * span * span)

    render = hou.node("/out").createNode("karma", "preview_render", exact_type_name=True)
    render.parm("camera").set(camera.path())
    render.parm("candobjects").set(preview.path())
    render.parm("candlights").set(light.path())
    render.parm("engine").set("cpu")
    render.parm("override_camerares").set(1)
    render.parm("resolutionx").set(width)
    render.parm("resolutiony").set(height)
    render.parm("pathtracedsamples").set(16)
    return render


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_scene_arguments(parser)
    parser.add_argument("--output", type=Path, required=True, help="New PNG output path")
    parser.add_argument("--width", type=positive_int, default=640)
    parser.add_argument("--height", type=positive_int, default=480)
    args = parser.parse_args()
    output = new_output(args.output, (".png",))

    source = load_sop(args.hip, args.node)
    geometry = cook_sop(source).freeze()
    if not geometry.intrinsicValue("primitivecount"):
        raise ValueError(f"Preview requires renderable primitives at {source.path()}")
    render = build_preview_scene(geometry, args.width, args.height)
    with staged_output(output) as staged_path:
        render.parm("picture").set(staged_path.as_posix())
        try:
            render.render(frame_range=(1, 1), verbose=True)
        except hou.Error as error:
            diagnostics = "\n".join(render.errors() + render.warnings())
            raise RuntimeError(f"Karma CPU render failed at {render.path()}\n{diagnostics}") from error
        if render.errors():
            raise RuntimeError("\n".join(render.errors()))
    print(f"Saved {args.width}x{args.height} preview to {output}")


if __name__ == "__main__":
    run_cli(main)
