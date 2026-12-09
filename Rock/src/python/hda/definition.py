"""Store a self-contained operator definition in both HIP and HDA."""

from pathlib import Path

import hou

TYPE_NAME = "KTT_Procedural_Fractured_Cliff"


def embed(asset):
    interface = asset.parmTemplateGroup()
    asset = asset.createDigitalAsset(name=TYPE_NAME, description="KTT Procedural Fractured Cliff",
                                    save_as_embedded=True, min_num_inputs=0, max_num_inputs=0,
                                    compress_contents=True, create_backup=False)
    definition = asset.type().definition()
    definition.setParmTemplateGroup(interface)
    if definition.libraryFilePath() != "Embedded" or not all(asset.parm(p) is not None for p in ("size_x", "seed", "output_mode")):
        raise RuntimeError("The asset definition must be embedded in its HIP")
    return asset


def write_library(asset, path: Path):
    asset.type().definition().copyToHDAFile(path.as_posix())
    names = {item.nodeTypeName() for item in hou.hda.definitionsInFile(path.as_posix())}
    if names != {TYPE_NAME}:
        raise RuntimeError(f"Unexpected definitions in HDA: {names}")
