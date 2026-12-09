"""Integrate the owned SOP builders and publish named stage streams."""

import hou

from src.python.base.network import build_base
from src.python.build.settings import parameters
from src.python.utilities.hom import VEX, display, menu, wrangle

STAGES = {1: "base", 2: "primary", 3: "secondary", 4: "erosion", 5: "cracks", 6: "rock", 7: "cliff"}
STAGE_PATH = "/obj/cliff/asset/OUT"


def set_options(asset, options: dict) -> None:
    for name, value in options.items():
        asset.parm(name).set(value)


def null(parent, name: str, source):
    node = parent.createNode("null", name, exact_type_name=True)
    node.setInput(0, source)
    return node


def finish(parent, source):
    centers = wrangle(parent, source, "piece_centers", VEX / "attributes" / "piece_centers.vex", "detail")
    separated = wrangle(parent, centers, "rigid_fragment_separation", VEX / "attributes" / "separation.vex", "point")
    uv = parent.createNode("uvunwrap", "unwrap_rock", exact_type_name=True)
    uv.setInput(0, separated)
    normal = parent.createNode("normal", "rock_normals", exact_type_name=True)
    normal.setInput(0, uv)
    menu(normal, "type", "typevertex")
    normal.parm("cuspangle").set(43.0)
    return null(parent, "OUT_SINGLE_ROCK", normal)


def build_asset(container, through: int, options: dict = None):
    asset = container.createNode("subnet", "asset", exact_type_name=True)
    asset.setParmTemplateGroup(parameters())
    set_options(asset, options or {})
    stages = {1: build_base(asset)}
    if through >= 2:
        from src.python.fracture.network import build_fracture

        stages[2], stages[3] = build_fracture(asset, stages[1])
    if through >= 4:
        from src.python.surface.network import build_surface

        stages[4], stages[5] = build_surface(asset, stages[3])
    if through >= 6:
        stages[6] = finish(asset, stages[5])

    source = stages[min(through, 6)]
    if through >= 7:
        from src.python.modular.network import build_modules

        stages[7] = build_modules(asset, stages[6])
        switch = asset.createNode("switch", "output_mode", exact_type_name=True)
        switch.setInput(0, stages[6])
        switch.setInput(1, stages[7])
        switch.parm("input").setExpression('ch("../output_mode")', hou.exprLanguage.Hscript)
        source = switch

    output = null(asset, "OUT", source)
    display(output)
    terminal = asset.createNode("output", "asset_output", exact_type_name=True)
    terminal.setInput(0, output)
    asset.layoutChildren()
    display(asset)
    container.layoutChildren()
    return asset, output, stages


def build_scene(through: int, options: dict = None):
    hou.hipFile.clear(suppress_save_prompt=True)
    container = hou.node("/obj").createNode("geo", "cliff", run_init_scripts=False)
    result = build_asset(container, through, options)
    container.setCurrent(True, clear_all_selected=True)
    return result
