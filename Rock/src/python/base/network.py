"""Create the native, undeformed KTT cliff base inside a SOP subnet."""

from pathlib import Path

import hou

BASE_VEX = Path(__file__).resolve().parents[2] / "vex" / "base" / "block.vex"


def _add_base_controls(parent: hou.SopNode) -> None:
    controls = (
        hou.FloatParmTemplate("size_x", "Width X", 1, (4.0,), min=0.01, max=100.0, min_is_strict=True),
        hou.FloatParmTemplate("size_y", "Depth Y", 1, (2.0,), min=0.01, max=100.0, min_is_strict=True),
        hou.FloatParmTemplate("size_z", "Height Z", 1, (5.0,), min=0.01, max=100.0, min_is_strict=True),
        hou.IntParmTemplate("seed", "Seed", 1, (1234,), min=0, max=65535, min_is_strict=True),
        hou.MenuParmTemplate("quality", "Quality", ("0", "1"), ("Preview", "Final")),
        hou.IntParmTemplate("preview_divisions", "Preview Divisions", 1, (8,), min=1, max=64,
                            min_is_strict=True, max_is_strict=True),
        hou.IntParmTemplate("final_divisions", "Final Divisions", 1, (18,), min=1, max=64,
                            min_is_strict=True, max_is_strict=True),
    )
    templates = parent.parmTemplateGroup()
    for control in controls:
        if templates.find(control.name()) is None:
            templates.append(control)
    parent.setParmTemplateGroup(templates)


def build_base(parent: hou.SopNode) -> hou.SopNode:
    """Build and return OUT_BASE. Controls live on the containing SOP subnet."""
    _add_base_controls(parent)
    block = parent.createNode("attribwrangle", "base_block", exact_type_name=True)
    run_over = block.parm("class")
    run_over.set(run_over.menuItems().index("detail"))
    block.parm("snippet").set(BASE_VEX.read_text(encoding="utf-8"))
    block.setComment("Closed subdivision lattice. X/Y centered, Z begins at ground.")

    output = parent.createNode("null", "OUT_BASE", exact_type_name=True)
    output.setInput(0, block)
    output.setDisplayFlag(True)
    output.setRenderFlag(True)
    output.moveToGoodPosition()
    return output
