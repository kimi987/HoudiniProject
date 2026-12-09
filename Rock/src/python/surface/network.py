"""Cook directed rock weathering, crack relief and surface classification."""

from pathlib import Path

import hou


VEX = Path(__file__).resolve().parents[2] / "vex"


def _wrangle(parent, source, name, run_over, code):
    node = parent.createNode("attribwrangle", name, exact_type_name=True)
    node.setInput(0, source)
    run_mode = node.parm("class")
    run_mode.set(run_mode.menuItems().index(run_over))
    node.parm("snippet").set(code)
    return node


def _source(path):
    return (VEX / path).read_text(encoding="utf-8")


def build_surface(parent: hou.SopNode, source: hou.SopNode) -> tuple[hou.SopNode, hou.SopNode]:
    """Return the erosion and completed surface SOPs for checkpoint outputs."""
    switches = [f'chi("../{name}")' for name in ("seamless", "output_mode") if parent.parm(name) is not None]
    protect_x = f"({' || '.join(switches)})" if switches else "0"
    erosion_code = (
        f"#define KTT_PRESERVE_X_BOUNDARY {protect_x}\n"
        + _source("erosion/exposure.vex")
        + "\n"
        + _source("erosion/erode.vex")
    )
    eroded = _wrangle(parent, source, "directional_weathering", "point", erosion_code)
    relief = _wrangle(parent, eroded, "crack_relief_and_beds", "point", _source("cracks/recess_and_beds.vex"))
    cracked = _wrangle(parent, relief, "classify_rock_surface", "primitive", _source("attributes/classify_surface.vex"))
    return eroded, cracked
