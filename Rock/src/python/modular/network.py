"""Build six fixed role streams and a coincident, unmerged Main module pair."""

from pathlib import Path

import hou

from src.python.utilities.hom import menu

VEX_DIR = Path(__file__).resolve().parents[2] / "vex" / "modular"
MODULE_ROLES = ("Main", "Corner", "Transition", "Top", "Bottom", "Filler")


def _wrangle(parent, source, name, path, owner, header):
    node = parent.createNode("attribwrangle", name, exact_type_name=True)
    node.setInput(0, source)
    node.parm("class").set(owner)
    node.parm("snippet").set(header + (VEX_DIR / path).read_text(encoding="utf-8"))
    return node


def _output(parent, name, source):
    node = parent.createNode("null", name, exact_type_name=True)
    node.setInput(0, source)
    return node


def _module(parent, source, role, variant, module_id, mirrored=False):
    label = "main_mirrored" if mirrored else role.lower()
    shape = _wrangle(parent, source, f"shape_{label}", "module_shape.vex", "point",
                     f"#define KTT_VARIANT {variant}\n#define KTT_MIRROR_X {int(mirrored)}\n")
    if mirrored:
        reverse = parent.createNode("reverse", "restore_mirror_winding", exact_type_name=True)
        reverse.setInput(0, shape)
        shape = reverse

    tagged = _wrangle(parent, shape, f"tag_{label}", "module_identity.vex", "primitive",
                      f'#define KTT_MODULE_ID {module_id}\n#define KTT_MODULE_ROLE "{role}"\n')
    normal = parent.createNode("normal", f"normals_{label}", exact_type_name=True)
    normal.setInput(0, tagged)
    menu(normal, "type", "typevertex")
    menu(normal, "method", "angle")
    normal.parm("cuspangle").set(43.0)
    return _output(parent, f"OUT_MODULE_{label.upper()}", normal)


def build_modules(parent: hou.SopNode, single: hou.SopNode) -> hou.SopNode:
    """Return the coincident +X Main pair merged without welding its closed pieces."""
    main = _module(parent, single, "Main", 0, 0)
    mirrored = _module(parent, single, "Main", 0, 1, mirrored=True)
    for variant, role in enumerate(MODULE_ROLES[1:], start=1):
        _module(parent, single, role, variant, variant + 1)

    merge = parent.createNode("merge", "assemble_reflected_main_pair", exact_type_name=True)
    merge.setInput(0, main)
    merge.setInput(1, mirrored)
    return _output(parent, "OUT_MODULAR_CLIFF", merge)
