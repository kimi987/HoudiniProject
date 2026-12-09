"""Render verified Z-up technical views or a lit Karma beauty of a checkpoint."""

import argparse
import hashlib
import sys
from pathlib import Path

import hou

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.python.utilities.hom import VEX, cook, display, finish_report, load_hip, menu, publish, run_cli, wrangle

VIEWS = {
    "front": (0.0, 1.0, 0.0), "side": (1.0, 0.0, 0.0), "top": (0.0, 0.0, 1.0),
    "perspective": (1.27, 2.5, 0.92), "wireframe": (1.27, 2.5, 0.92),
    "close-up": (1.22, 2.6, 0.82),
}


def aim(node, eye, center, up) -> tuple:
    backward = (eye - center).normalized()
    right = up.cross(backward).normalized()
    vertical = backward.cross(right)
    node.setWorldTransform(hou.Matrix4((tuple(right) + (0,), tuple(vertical) + (0,),
                                        tuple(backward) + (0,), tuple(eye) + (1,))))
    return right, vertical


def create_scene(geometry, width: int, height: int, engine: str, samples: int, explode: float):
    hou.hipFile.clear(suppress_save_prompt=True)
    objects = hou.node("/obj")
    model = objects.createNode("geo", "cliff_preview", run_init_scripts=False)
    mesh = model.createNode("stash", "geometric_checkpoint", exact_type_name=True)
    mesh.parm("stash").set(geometry)
    if explode:
        dimensions = geometry.boundingBox().sizevec()
        for name, value in (("size_x", dimensions[0]), ("size_y", dimensions[1]), ("separation", explode)):
            model.addSpareParmTuple(hou.FloatParmTemplate(name, name, 1, (value,)))
        model.addSpareParmTuple(hou.ToggleParmTemplate("output_mode", "Output Mode", default_value=False))
        centers = wrangle(model, mesh, "piece_centers", VEX / "attributes" / "piece_centers.vex", "detail")
        mesh = wrangle(model, centers, "diagnostic_separation", VEX / "attributes" / "separation.vex", "point")
        geometry = cook(mesh).freeze()
    display(mesh)
    material = hou.node("/mat").createNode("principledshader::2.0", "rock", exact_type_name=True)
    use_color = geometry.findPointAttrib("Cd") is not None
    material.parm("basecolor_usePointColor").set(int(use_color))
    material.parmTuple("basecolor").set((1.0, 1.0, 1.0) if use_color else (0.36, 0.29, 0.24))
    material.parm("rough").set(0.86)
    model.parm("shop_materialpath").set(material.path())

    camera = objects.createNode("cam", "z_up_camera", exact_type_name=True)
    menu(camera, "projection", "ortho")
    camera.parmTuple("res").set((width, height))
    render = hou.node("/out").createNode(engine, "preview", exact_type_name=True)
    render.parm("camera").set(camera.path())
    if engine == "opengl":
        render.parm("vobjects").set(model.path())
        render.parm("shadows").set(0)
    else:
        render.parm("engine").set("cpu")
        render.parm("override_camerares").set(1)
        render.parm("resolutionx").set(width)
        render.parm("resolutiony").set(height)
        render.parm("pathtracedsamples").set(samples)
        render.parm("outputcheckpoint").set(0)
        bounds = geometry.boundingBox()
        center, span = bounds.center(), bounds.sizevec().length()
        floor = objects.createNode("geo", "floor", run_init_scripts=False)
        grid = floor.createNode("grid", exact_type_name=True)
        menu(grid, "orient", "xy")
        grid.parmTuple("size").set((12.0 * span, 12.0 * span))
        floor.parmTuple("t").set((center[0], center[1], bounds.minvec()[2] - 0.002 * span))
        matte = hou.node("/mat").createNode("principledshader::2.0", "ground", exact_type_name=True)
        matte.parmTuple("basecolor").set((0.10, 0.12, 0.15))
        matte.parm("rough").set(0.90)
        floor.parm("shop_materialpath").set(matte.path())
        for name, offset, color, energy in (
            ("key", (-0.65, 1.1, 1.4), (1.0, 0.85, 0.69), 3.2),
            ("fill", (1.3, 0.3, 0.75), (0.68, 0.83, 1.0), 2.1),
        ):
            light = objects.createNode("hlight::2.0", name, exact_type_name=True)
            menu(light, "light_type", "grid")
            aim(light, center + hou.Vector3(offset) * span, center, hou.Vector3(0, 0, 1))
            light.parmTuple("areasize").set((0.7 * span, 0.5 * span))
            light.parmTuple("light_color").set(color)
            light.parm("light_intensity").set(energy * span * span)
        ambient = objects.createNode("envlight", "dome", exact_type_name=True)
        ambient.parm("light_intensity").set(0.25)
        render.parm("candobjects").set(f"{model.path()} {floor.path()}")
    return camera, render, geometry


def frame_camera(camera, geometry, view: str, aspect: float):
    bounds = geometry.boundingBox()
    center, size = bounds.center(), bounds.sizevec()
    span = size.length()
    direction = hou.Vector3(VIEWS[view])
    up = hou.Vector3(0, 1, 0) if view == "top" else hou.Vector3(0, 0, 1)
    look_at = center + hou.Vector3(0, 0, size[2] * 0.17) if view == "close-up" else center
    right, vertical = aim(camera, look_at + direction * span, look_at, up)
    projected = [sum(abs(vector[index]) * size[index] for index in range(3)) for vector in (right, vertical)]
    factor = 0.70 if view == "close-up" else 1.15
    camera.parm("orthowidth").set(factor * max(projected[0], aspect * projected[1]))
    camera.parm("far").set(30.0 * span)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hip", type=Path, required=True)
    parser.add_argument("--node", default="/obj/cliff/asset/OUT")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=tuple(VIEWS))
    parser.add_argument("--engine", choices=("opengl", "karma"), default="opengl")
    parser.add_argument("--width", type=int, default=480)
    parser.add_argument("--height", type=int, default=360)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--explode", type=float, default=0.0, help="Diagnostic fragment separation in Houdini units")
    parser.add_argument("--final", action="store_true", help="Cook Final quality in memory")
    parser.add_argument("--modular", action="store_true", help="Render the modular output in memory")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if min(args.width, args.height, args.samples) <= 0 or (args.engine == "karma" and "wireframe" in args.views):
        parser.error("Use positive dimensions/samples and OpenGL for wireframe")
    input_sha = hashlib.sha256(args.hip.read_bytes()).hexdigest()
    load_hip(args.hip)
    node = hou.node(args.node)
    if args.final:
        node.parent().parm("quality").set(1)
    if args.modular:
        node.parent().parm("output_mode").set(1)
    geometry = cook(node).freeze()
    camera, render, geometry = create_scene(geometry, args.width, args.height, args.engine, args.samples, args.explode)
    images = []
    for view in args.views:
        frame_camera(camera, geometry, view, args.width / args.height)
        if args.engine == "opengl":
            menu(render, "shadingmode", "smoothwire" if view == "wireframe" else "smooth")
        path = args.out / (view + ".png")
        with publish(path) as staging:
            render.parm("picture").set(staging.as_posix())
            render.render(frame_range=(1, 1), verbose=True)
            if render.errors():
                raise RuntimeError(render.errors())
        images.append(str(path))
    if hashlib.sha256(args.hip.read_bytes()).hexdigest() != input_sha:
        raise RuntimeError(f"Preview input HIP changed: {args.hip}")
    finish_report({"status": "PASS", "input": str(args.hip), "engine": args.engine, "input_sha256": input_sha,
                   "diagnostic_explode": args.explode, "final": args.final,
                   "resolution": [args.width, args.height], "images": images}, args.report)


if __name__ == "__main__":
    run_cli(main)
