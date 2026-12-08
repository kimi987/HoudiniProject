"""Build the native SOP network and editable parameters for a procedural rock."""

from dataclasses import dataclass
from pathlib import Path

import hou

from create_sop_network import add_wrangle
from houdini_common import set_menu_choice

VEX_DIR = Path(__file__).resolve().parent.parent / "vex" / "rock"
ROCK_OBJECT = "/obj/procedural_rock"
ROCK_OUTPUT = f"{ROCK_OBJECT}/OUT_ROCK"

SEED_RANGE = (0, 65535)
SIZE_RANGE = (0.05, 100.0)
PROPORTION_RANGE = (0.3, 1.8)
PLANE_RANGE = (10, 40)
WEATHER_RANGE = (0.0, 1.0)
RESOLUTION_RANGE = (8, 64)


@dataclass(frozen=True)
class RockSettings:
    seed: int = 206
    size: float = 2.4
    proportions: tuple[float, float, float] = (1.18, 0.75, 0.92)
    planes: int = 16
    weathering: float = 0.42
    resolution: int = 40

    def __post_init__(self) -> None:
        limits = (
            ("seed", self.seed, SEED_RANGE),
            ("size", self.size, SIZE_RANGE),
            ("planes", self.planes, PLANE_RANGE),
            ("weathering", self.weathering, WEATHER_RANGE),
            ("resolution", self.resolution, RESOLUTION_RANGE),
        )
        for name, value, (minimum, maximum) in limits:
            if not minimum <= value <= maximum:
                raise ValueError(f"{name} must be between {minimum} and {maximum}")
        minimum, maximum = PROPORTION_RANGE
        if len(self.proportions) != 3 or not all(minimum <= value <= maximum for value in self.proportions):
            raise ValueError(f"proportions must contain three values between {minimum} and {maximum}")


def add_rock_parameters(container: hou.ObjNode, settings: RockSettings) -> None:
    controls = (
        hou.IntParmTemplate("rock_seed", "Seed", 1, (settings.seed,), *SEED_RANGE,
                            min_is_strict=True, max_is_strict=True),
        hou.FloatParmTemplate("rock_size", "Size", 1, (settings.size,), *SIZE_RANGE,
                              min_is_strict=True, max_is_strict=True, help="Longest horizontal dimension in Houdini units."),
        hou.FloatParmTemplate("rock_proportions", "Axis Ratios", 3, settings.proportions, *PROPORTION_RANGE,
                              min_is_strict=True, max_is_strict=True, naming_scheme=hou.parmNamingScheme.XYZW),
        hou.IntParmTemplate("rock_planes", "Fracture Planes", 1, (settings.planes,), *PLANE_RANGE,
                            min_is_strict=True, max_is_strict=True, help="Number of candidate support planes."),
        hou.FloatParmTemplate("rock_weathering", "Weathering", 1, (settings.weathering,), *WEATHER_RANGE,
                              min_is_strict=True, max_is_strict=True),
        hou.IntParmTemplate("rock_resolution", "Resolution", 1, (settings.resolution,), *RESOLUTION_RANGE,
                            min_is_strict=True, max_is_strict=True, help="Frequency of the underlying polygon sphere."),
    )
    group = container.parmTemplateGroup()
    group.append(hou.FolderParmTemplate("rock_controls", "Rock Generator", controls))
    container.setParmTemplateGroup(group)


def build_rock_geometry(container: hou.ObjNode, settings: RockSettings) -> hou.SopNode:
    add_rock_parameters(container, settings)

    sphere = container.createNode("sphere", "triangular_shell", exact_type_name=True)
    set_menu_choice(sphere, "type", "poly")
    sphere.parm("freq").setExpression('ch("../rock_resolution")', hou.exprLanguage.Hscript)
    planes = add_wrangle(sphere, "support_planes", VEX_DIR / "support_planes.vex", "detail")
    fracture = add_wrangle(planes, "fracture_and_erode", VEX_DIR / "fracture.vex", "point")

    clip = container.createNode("clip::2.0", "seal_base", exact_type_name=True)
    clip.setInput(0, fracture)
    set_menu_choice(clip, "clipop", "above")
    set_menu_choice(clip, "dirtype", "direction")
    clip.parmTuple("dir").set((0.0, 1.0, 0.0))
    clip.parm("dist").setExpression(
        'bbox(opinputpath(".", 0), D_YMIN) + 0.12 * bbox(opinputpath(".", 0), D_YSIZE)', hou.exprLanguage.Hscript
    )
    clip.parm("dofill").set(1)
    clip.parm("outgroups").set(1)
    clip.parm("fillpolygons").set("base_cap")

    fitted = add_wrangle(clip, "fit_size_and_ground", VEX_DIR / "fit_bounds.vex", "point")
    normal = container.createNode("normal", "surface_normals", exact_type_name=True)
    normal.setInput(0, fitted)
    set_menu_choice(normal, "type", "typevertex")
    set_menu_choice(normal, "method", "angle")
    normal.parm("cuspangle").set(48.0)
    return normal
