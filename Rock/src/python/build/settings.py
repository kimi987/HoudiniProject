"""Central Houdini parameter schema for the Z-up generator."""

import hou

SIZE = (4.0, 2.0, 5.0)
FACE_KEYS = ("px", "nx", "py", "ny", "pz", "nz")
DEFAULTS = {
    "size_x": 4.0, "size_y": 2.0, "size_z": 5.0, "seed": 1234, "shape_irregularity": 0.12,
    **{f"face_{key}": index % 2 == 0 for index, key in enumerate(FACE_KEYS)},
    "fracture_count": 16, "fracture_jitter": 0.6, "secondary_enable": 1, "secondary_count": 5,
    "erosion_macro": 0.16, "erosion_medium": 0.045, "erosion_micro": 0.008, "edge_damage": 0.18,
    "corner_damage": 0.25, "crack_width": 0.08, "crack_depth": 0.10, "crack_branch": 0.65,
    "crack_direction": 0.26, "strata_strength": 0.12, "quality": 0, "preview_divisions": 8,
    "final_divisions": 18, "seamless": 0, "output_mode": 0, "separation": 0.13,
}


def integer(name, label, minimum, maximum):
    return hou.IntParmTemplate(name, label, 1, (DEFAULTS[name],), minimum, maximum,
                               min_is_strict=True, max_is_strict=True)


def scalar(name, label, minimum, maximum):
    return hou.FloatParmTemplate(name, label, 1, (DEFAULTS[name],), minimum, maximum,
                                 min_is_strict=True, max_is_strict=True)


def toggle(name, label):
    return hou.ToggleParmTemplate(name, label, default_value=bool(DEFAULTS[name]))


def parameters() -> hou.ParmTemplateGroup:
    groups = (
        ("base", "Base Shape", (*[scalar(f"size_{axis}", f"Size {axis.upper()}", 0.25, 50.0) for axis in "xyz"],
                                integer("seed", "Seed", 0, 65535), scalar("shape_irregularity", "Shape Irregularity", 0, 0.35))),
        ("faces", "Face Selection", (*[toggle(f"face_{key}", key.upper()) for key in FACE_KEYS],
                                     toggle("seamless", "Protect X Boundary"))),
        ("primary", "Primary Fracture", (integer("fracture_count", "Primary Sites", 4, 32),
                                          scalar("fracture_jitter", "Site Jitter", 0, 1))),
        ("secondary", "Secondary Fracture", (toggle("secondary_enable", "Enable"), integer("secondary_count", "Local Sites", 3, 12))),
        ("erosion", "Erosion", (scalar("erosion_macro", "Macro", 0, 0.35), scalar("erosion_medium", "Medium", 0, 0.12),
                                scalar("erosion_micro", "Micro", 0, 0.025), scalar("edge_damage", "Edge Damage", 0, 0.3),
                                scalar("corner_damage", "Corner Damage", 0, 0.4))),
        ("cracks", "Cracks", (scalar("crack_width", "Width", 0.005, 0.25), scalar("crack_depth", "Depth", 0, 0.2),
                              scalar("crack_branch", "Branch Influence", 0, 1), scalar("crack_direction", "Direction (rad)", -3.142, 3.142))),
        ("strata", "Stratification", (scalar("strata_strength", "Layer Influence", 0, 1),)),
        ("detail", "Surface Detail", (scalar("separation", "Fragment Separation", 0, 0.8),)),
        ("resolution", "Resolution", (hou.MenuParmTemplate("quality", "Quality", ("preview", "final"), ("Preview", "Final")),
                                      integer("preview_divisions", "Preview Divisions", 4, 28), integer("final_divisions", "Final Divisions", 8, 48))),
        ("output_controls", "Output", (hou.MenuParmTemplate("output_mode", "Output", ("rock", "cliff"), ("Single Rock", "Modular Cliff")),)),
    )
    group = hou.ParmTemplateGroup()
    for name, label, controls in groups:
        group.append(hou.FolderParmTemplate(name, label, controls))
    return group
