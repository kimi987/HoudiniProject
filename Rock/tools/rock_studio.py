"""Add a native, size-responsive Karma CPU studio to the rock scene."""

import math

import hou

from houdini_common import set_menu_choice, set_sop_output
from rock_geometry import ROCK_OBJECT, ROCK_OUTPUT

ROCK_CAMERA = "/obj/rock_camera"
ROCK_RENDER = "/out/rock_preview"
PREVIEW_WIDTH = 960
PREVIEW_HEIGHT = 720
PREVIEW_SAMPLES = 48
CAMERA_OFFSET = (1.07, 0.70, 1.41)
TARGET_HEIGHT = 0.46


def set_expression(node: hou.Node, name: str, expression: str) -> None:
    node.parm(name).setExpression(expression, hou.exprLanguage.Hscript)


def set_studio_position(
    node: hou.ObjNode, center_y: str, span: str, factors: tuple[float, float, float]
) -> None:
    x, y, z = factors
    set_expression(node, "tx", f"{x} * ({span})")
    set_expression(node, "ty", f"({center_y}) + {y} * ({span})")
    set_expression(node, "tz", f"{z} * ({span})")


def fit_orthographic_frame(camera: hou.ObjNode, width: str, height: str, depth: str, span: str) -> None:
    x, y, z = CAMERA_OFFSET
    horizontal = math.hypot(x, z)
    distance = math.hypot(x, y, z)
    # Project the enclosing box into the fixed camera basis. The vertical
    # bound includes the camera target's offset below the box center.
    horizontal_bound = f"{z / horizontal} * {width} + {x / horizontal} * {depth}"
    height_factor = (horizontal / distance) * (1.0 + 2.0 * abs(TARGET_HEIGHT - 0.5))
    vertical_bound = (f"{height_factor} * {height} + {y / distance} * "
                      f"({x / horizontal} * {width} + {z / horizontal} * {depth})")
    set_expression(camera, "orthowidth", f'1.17 * max({horizontal_bound}, ch("resx") / ch("resy") * ({vertical_bound}))')
    set_expression(camera, "near", f"0.01 * ({span})")
    set_expression(camera, "far", f"90.0 * ({span})")


def add_area_light(
    objects: hou.Node,
    name: str,
    target: hou.ObjNode,
    span: str,
    position: tuple[float, float, float],
    size: tuple[float, float],
    color: tuple[float, float, float],
    intensity: float,
) -> hou.ObjNode:
    light = objects.createNode("hlight::2.0", name, exact_type_name=True)
    set_menu_choice(light, "light_type", "grid")
    set_studio_position(light, f'ch("{target.path()}/ty")', span, position)
    light.parm("lookatpath").set(target.path())
    light.parmTuple("light_color").set(color)
    light.parm("normalizearea").set(1)
    for dimension, relative_size in zip(light.parmTuple("areasize"), size, strict=True):
        dimension.setExpression(f"{relative_size} * ({span})", hou.exprLanguage.Hscript)
    set_expression(light, "light_intensity", f"{intensity} * ({span}) * ({span})")
    return light


def add_studio_floor(objects: hou.Node, span: str) -> hou.ObjNode:
    floor = objects.createNode("geo", "studio_floor", run_init_scripts=False)
    grid = floor.createNode("grid", "ground", exact_type_name=True)
    set_menu_choice(grid, "orient", "zx")
    set_menu_choice(grid, "type", "poly")
    for dimension in grid.parmTuple("size"):
        dimension.setExpression(f"10.0 * ({span})", hou.exprLanguage.Hscript)
    grid.parm("rows").set(2)
    grid.parm("cols").set(2)
    set_studio_position(floor, "0.0", span, (0.0, -0.0015, 0.0))
    set_sop_output(grid)

    material = hou.node("/mat").createNode("principledshader::2.0", "matte_slate", exact_type_name=True)
    material.parmTuple("basecolor").set((0.105, 0.132, 0.163))
    material.parm("basecolor_usePointColor").set(0)
    material.parm("rough").set(0.89)
    floor.parm("shop_materialpath").set(material.path())
    return floor


def add_rock_studio() -> hou.RopNode:
    objects = hou.node("/obj")
    width, height, depth = tuple(f'bbox("{ROCK_OUTPUT}", D_{axis}SIZE)' for axis in ("X", "Y", "Z"))
    span = f"sqrt({width} * {width} + {height} * {height} + {depth} * {depth})"
    floor = add_studio_floor(objects, span)

    target = objects.createNode("null", "rock_camera_target", exact_type_name=True)
    set_expression(target, "ty", f"{TARGET_HEIGHT} * {height}")
    camera = objects.createNode("cam", "rock_camera", exact_type_name=True)
    set_studio_position(camera, f'ch("{target.path()}/ty")', span, CAMERA_OFFSET)
    camera.parm("lookatpath").set(target.path())
    set_menu_choice(camera, "projection", "ortho")
    camera.parmTuple("res").set((PREVIEW_WIDTH, PREVIEW_HEIGHT))
    fit_orthographic_frame(camera, width, height, depth, span)

    key = add_area_light(objects, "warm_key", target, span, (-0.59, 1.04, 0.74), (0.71, 0.48), (1.0, 0.83, 0.67), 2.85)
    fill = add_area_light(objects, "cool_fill", target, span, (1.03, 0.52, 0.59), (1.02, 0.75), (0.66, 0.81, 1.0), 1.60)
    ambient = objects.createNode("envlight", "studio_ambient", exact_type_name=True)
    ambient.parmTuple("light_color").set((0.74, 0.82, 1.0))
    ambient.parm("light_intensity").set(0.32)

    render = hou.node("/out").createNode("karma", "rock_preview", exact_type_name=True)
    render.parm("camera").set(camera.path())
    render.parm("candobjects").set(f"{ROCK_OBJECT} {floor.path()}")
    render.parm("candlights").set(" ".join(light.path() for light in (key, fill, ambient)))
    render.parm("engine").set("cpu")
    render.parm("override_camerares").set(1)
    set_expression(render, "resolutionx", f'ch("{ROCK_CAMERA}/resx")')
    set_expression(render, "resolutiony", f'ch("{ROCK_CAMERA}/resy")')
    render.parm("pathtracedsamples").set(PREVIEW_SAMPLES)
    render.parm("picture").set("$HIP/render/${HIPNAME}_preview.$F4.png")
    return render
