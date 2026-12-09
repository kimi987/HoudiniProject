"""Build the native two-stage, closed-cell fracture network."""

from pathlib import Path

import hou

VEX_DIR = Path(__file__).resolve().parents[2] / "vex" / "fracture"


def _wrangle(parent, name, source, snippet, run_over, reference=None):
    node = parent.createNode("attribwrangle", name, exact_type_name=True)
    node.setInput(0, source)
    if reference is not None:
        node.setInput(1, reference)
    node.parm("class").set(run_over)
    node.parm("snippet").set((VEX_DIR / f"{snippet}.vex").read_text(encoding="utf-8"))
    return node


def _voronoi(parent, name, source, sites, stage):
    node = parent.createNode("voronoifracture::2.0", name, exact_type_name=True)
    node.setInput(0, source)
    node.setInput(1, sites)
    node.parm("outputcellptattrib").set(1)
    node.parm("cellptattrib").set("fracture_site")
    node.parm("interiorgroup").set(f"{stage}_interior")
    node.parm("exteriorgroup").set(f"{stage}_exterior")
    return node


def _blast(parent, name, source, keep_selected):
    node = parent.createNode("blast", name, exact_type_name=True)
    node.setInput(0, source)
    node.parm("group").set("secondary_parent")
    node.parm("negate").set(keep_selected)
    return node


def build_fracture(parent: hou.SopNode, source: hou.SopNode) -> tuple[hou.SopNode, hou.SopNode]:
    """Return the primary and optional secondary streams inside the given SOP subnet."""
    empty = parent.createNode("add", "empty_fracture_sites", exact_type_name=True)
    primary_sites = _wrangle(parent, "primary_sites", empty, "primary_sites", "detail", source)
    primary_cells = _voronoi(parent, "primary_voronoi", source, primary_sites, "primary")
    primary_info = _wrangle(parent, "primary_piece_attributes", primary_cells, "primary_piece", "primitive")
    primary = _wrangle(parent, "primary_boundary_masks", primary_info, "boundary_masks", "point", source)

    selected = _wrangle(parent, "select_secondary_parent", primary, "select_parent", "primitive", primary_sites)
    refine = _blast(parent, "secondary_parent_piece", selected, True)
    retained = _blast(parent, "unrefined_primary_pieces", selected, False)
    secondary_sites = _wrangle(parent, "secondary_sites", empty, "secondary_sites", "detail", refine)
    secondary_cells = _voronoi(parent, "secondary_voronoi", refine, secondary_sites, "secondary")
    secondary_info = _wrangle(parent, "secondary_piece_attributes", secondary_cells, "secondary_piece", "primitive")

    merged = parent.createNode("merge", "merge_refined_cells", exact_type_name=True)
    merged.setInput(0, retained)
    merged.setInput(1, secondary_info)
    masked = _wrangle(parent, "secondary_boundary_masks", merged, "boundary_masks", "point", source)

    secondary = parent.createNode("switch", "secondary_fracture_switch", exact_type_name=True)
    secondary.setInput(0, primary)
    secondary.setInput(1, masked)
    secondary.parm("input").setExpression('ch("../secondary_enable")', hou.exprLanguage.Hscript)
    return primary, secondary
