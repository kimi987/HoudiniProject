"""Native FBX export, LOD branches, and a conservative collision proxy."""

import math
from pathlib import Path
from tempfile import TemporaryDirectory

import hou


def _set_menu(node: hou.Node, name: str, item: str) -> None:
    parm = node.parm(name)
    parm.set(parm.menuItems().index(item))


def _cook(source: hou.SopNode) -> hou.Geometry:
    try:
        source.cook(force=True)
        geometry = source.geometry()
    except hou.Error as error:
        raise RuntimeError(f"Cook failed at {source.path()}: {source.errors()}") from error
    if source.errors() or not geometry.intrinsicValue("primitivecount"):
        raise RuntimeError(f"No exportable polygons from {source.path()}: {source.errors()}")
    return geometry


def build_lod(source: hou.SopNode, percentage: float) -> hou.SopNode:
    """Build a native percentage-of-polygons LOD branch alongside an unlocked SOP."""
    if not 0.0 < percentage <= 100.0:
        raise ValueError("LOD percentage must be greater than 0 and at most 100")
    lod = source.parent().createNode("polyreduce::2.0", "export_lod", exact_type_name=True)
    lod.setInput(0, source)
    _set_menu(lod, "target", "poly_percent")
    lod.parm("percentage").set(percentage)
    lod.moveToGoodPosition()
    return lod


def build_collision(source: hou.SopNode) -> hou.SopNode:
    """Create one axis-aligned box enclosing the source mesh in its SOP coordinates."""
    bounds = _cook(source).boundingBox().sizevec()
    if any(not math.isfinite(length) or length <= 0.0 for length in bounds):
        raise ValueError("Collision proxy requires a finite mesh with three positive extents")
    proxy = source.parent().createNode("bound", "export_collision", exact_type_name=True)
    proxy.setInput(0, source)
    _set_menu(proxy, "boundtype", "off")
    proxy.parm("orientedbbox").set(False)
    proxy.parm("createempty").set(False)
    proxy.moveToGoodPosition()
    return proxy


def _assign_material_slots(source: hou.SopNode, materials: list[hou.Node]) -> hou.SopNode:
    geometry = source.geometry()
    if (geometry.findPrimAttrib("material_id") is None or
            (geometry.findPrimAttrib("shop_materialpath") is not None and
             any(geometry.primStringAttribValues("shop_materialpath")))):
        return source

    assignments = source.parent().createNode("material", "export_surface_materials", exact_type_name=True)
    assignments.setInput(0, source)
    assignments.parm("num_materials").set(2)
    styles = (("KTT_Exterior", (0.31, 0.29, 0.27)), ("KTT_Interior", (0.46, 0.38, 0.32)))
    for index, (name, color) in enumerate(styles, start=1):
        material = hou.node("/mat").createNode("principledshader::2.0", name, exact_type_name=True)
        materials.append(material)
        material.parmTuple("basecolor").set(color)
        material.parm("basecolor_usePointColor").set(0)
        material.parm("rough").set(0.85)
        assignments.parm(f"group{index}").set(f"@material_id={index - 1}")
        assignments.parm(f"shop_materialpath{index}").set(material.path())
    return assignments


def export_fbx(hip_node: hou.SopNode, output_path: Path | str) -> Path:
    """Export a SOP-local static mesh to a new native FBX; the source scene stays in memory."""
    destination = Path(output_path)
    if destination.suffix.lower() != ".fbx":
        raise ValueError(f"Expected a .fbx output path: {destination}")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    output = destination.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    geometry = _cook(hip_node)
    transfer = hou.node("/obj").createNode("geo", "KTT_FBX_mesh", run_init_scripts=False)
    materials = []
    try:
        stash = transfer.createNode("stash", "local_mesh", exact_type_name=True)
        stash.parm("stash").set(geometry)
        rotate = transfer.createNode("xform", "KTT_Z_up_to_Y_up", exact_type_name=True)
        rotate.setInput(0, stash)
        rotate.parmTuple("r").set((-90.0, 0.0, 0.0))
        final = rotate
        if geometry.findVertexAttrib("N") is None and geometry.findPointAttrib("N") is None:
            final = transfer.createNode("normal", "export_normals", exact_type_name=True)
            final.setInput(0, rotate)
            _set_menu(final, "type", "typevertex")
        final = _assign_material_slots(final, materials)
        final.setDisplayFlag(True)
        final.setRenderFlag(True)

        with TemporaryDirectory(prefix=".ktt-fbx-", dir=output.parent) as staging:
            file = Path(staging) / output.name
            rop = hou.node("/out").createNode("filmboxfbx", "KTT_FBX", exact_type_name=True)
            try:
                rop.parm("startnode").set(transfer.path())
                rop.parm("sopoutput").set(file.as_posix())
                rop.parm("exportkind").set(False)
                rop.parm("axissystem").set(0)
                rop.parm("convertaxis").set(False)
                rop.parm("convertunits").set(True)
                rop.render(verbose=True)
                if rop.errors():
                    raise RuntimeError(f"FBX export failed at {rop.path()}: {rop.errors()}")
            except hou.Error as error:
                raise RuntimeError(f"FBX export failed at {rop.path()}: {rop.errors()} {rop.warnings()}") from error
            finally:
                rop.destroy()
            if not file.is_file() or not file.stat().st_size:
                raise RuntimeError(f"FBX output is missing or empty: {output}")
            # On Windows rename fails if another producer already published this path.
            file.rename(output)
    finally:
        transfer.destroy()
        for material in materials:
            material.destroy()
    return output


def inspect_fbx(file: Path | str) -> dict:
    """Read the FBX's combined geometry in Houdini with scene unit conversion."""
    path = Path(file).resolve(strict=True)
    holder = hou.node("/obj").createNode("geo", "KTT_FBX_inspect", run_init_scripts=False)
    try:
        source = holder.createNode("file", "read_fbx", exact_type_name=True)
        _set_menu(source, "filemode", "read")
        source.parm("file").set(f"{path.as_posix()}#,convertunits")
        geometry = _cook(source)
        bounds = geometry.boundingBox()
        return {
            "point_count": geometry.intrinsicValue("pointcount"),
            "primitive_count": geometry.intrinsicValue("primitivecount"),
            "bounds": [list(bounds.minvec()), list(bounds.maxvec())],
            "point_attributes": sorted(attr.name() for attr in geometry.pointAttribs()),
            "vertex_attributes": sorted(attr.name() for attr in geometry.vertexAttribs()),
            "primitive_attributes": sorted(attr.name() for attr in geometry.primAttribs()),
        }
    finally:
        holder.destroy()
