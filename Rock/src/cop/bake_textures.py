"""Bake a non-overlapping rock UV atlas and publish it through Houdini 20.5 COP2."""

import argparse
import hashlib
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import hou
import numpy as np
from PySide2.QtGui import QImage

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.python.utilities.hom import cook, finish_report, load_hip, menu, new_output, run_cli

AO_VEX = Path(__file__).with_name("ambient_occlusion.vex")


def triangulate(source):
    container = hou.node("/obj").createNode("geo", "texture_bake_mesh", run_init_scripts=False)
    stash = container.createNode("stash", "source", exact_type_name=True)
    stash.parm("stash").set(cook(source).freeze())
    triangles = container.createNode("divide", "triangulate_uv_mesh", exact_type_name=True)
    triangles.setInput(0, stash)
    triangles.parm("numsides").set(3)
    return triangles, cook(triangles).freeze()


def validate_channels(geometry):
    uv = np.asarray(geometry.vertexFloatAttribValues("uv"), dtype=np.float64).reshape(-1, 3)[:, :2]
    normals = np.asarray(geometry.vertexFloatAttribValues("N"), dtype=np.float64).reshape(-1, 3)
    xyz = np.asarray(geometry.pointFloatAttribValues("P"), dtype=np.float64).reshape(-1, 3)
    albedo = np.asarray(geometry.pointFloatAttribValues("Cd"), dtype=np.float64).reshape(-1, 3)
    crack = np.asarray(geometry.pointFloatAttribValues("crack_mask"), dtype=np.float64)
    strata = np.asarray(geometry.pointFloatAttribValues("strata_mask"), dtype=np.float64)
    fracture = np.asarray(geometry.primFloatAttribValues("fracture_mask"), dtype=np.float64)
    material = np.asarray(geometry.primIntAttribValues("material_id"), dtype=np.int32)
    if not len(uv) or not all(np.all(np.isfinite(channel)) for channel in (uv, normals, xyz, albedo, crack, strata, fracture)):
        raise ValueError("UV bake requires finite, nonempty mesh channels")
    if np.any(uv < -1e-6) or np.any(uv > 1.0 + 1e-6):
        raise ValueError("UV bake requires a single atlas inside [0, 1]")
    if not set(np.unique(material)).issubset({0, 1}):
        raise ValueError("Expected Material ID 0 for exterior and 1 for fracture")
    return uv, normals, np.column_stack((xyz, albedo, crack, strata)), fracture, material


def triangle_samples(triangle, resolution, signed_area):
    u, v = triangle.T
    left, right = max(0, int(np.floor(u.min() * resolution))), min(resolution, int(np.ceil(u.max() * resolution)))
    top = max(0, int(np.floor((1.0 - v.max()) * resolution)))
    bottom = min(resolution, int(np.ceil((1.0 - v.min()) * resolution)))
    y, x = np.mgrid[top:bottom, left:right]
    sample_u = (x + 0.5) / resolution
    sample_v = 1.0 - (y + 0.5) / resolution
    a, b, c = triangle
    edge_a, edge_b = b - a, c - a
    dx, dy = sample_u - a[0], sample_v - a[1]
    t = (dx * edge_b[1] - dy * edge_b[0]) / signed_area
    s = (edge_a[0] * dy - edge_a[1] * dx) / signed_area
    weights = np.stack((1.0 - t - s, t, s), axis=-1)
    inside = np.all(weights >= -1e-8, axis=-1)
    return y[inside], x[inside], weights[inside]


def rasterize(geometry, resolution):
    uv, normals, point_data, fracture, material = validate_channels(geometry)
    packed = np.zeros((resolution, resolution, 13), np.float32)
    covered = np.zeros((resolution, resolution), bool)
    interior = covered.copy()
    overlap = covered.copy()
    sliver_count = 0
    sliver_area = 0.0
    area_tolerance = 1e-8 * geometry.boundingBox().sizevec().length() ** 2
    for primitive in geometry.prims():
        vertices = primitive.vertices()
        if len(vertices) != 3:
            raise RuntimeError("Texture triangulation did not return triangles")
        vertex_ids = [vertex.linearNumber() for vertex in vertices]
        point_ids = [vertex.point().number() for vertex in vertices]
        coords = uv[vertex_ids]
        a, b = coords[1:] - coords[0]
        area = a[0] * b[1] - a[1] * b[0]
        if abs(area) < 1e-13:
            positions = point_data[point_ids, :3]
            model_area = float(np.linalg.norm(np.cross(*(positions[1:] - positions[0]))) * 0.5)
            if model_area > area_tolerance:
                raise ValueError(f"Nontrivial polygon {primitive.number()} collapses in UV: 3D area {model_area}")
            sliver_count += 1
            sliver_area += model_area
            continue
        py, px, weights = triangle_samples(coords, resolution, area)
        strict = np.all(weights > 1e-8, axis=-1)
        overlap[py, px] |= strict & interior[py, px]
        choose = ~covered[py, px] | (strict & ~interior[py, px])
        y, x = py[choose], px[choose]
        packed[y, x, :8] = weights[choose] @ point_data[point_ids]
        packed[y, x, 8:11] = weights[choose] @ normals[vertex_ids]
        packed[y, x, 11] = fracture[primitive.number()]
        packed[y, x, 12] = material[primitive.number()]
        covered[y, x] = True
        interior[py, px] |= strict
    if np.any(overlap):
        raise ValueError(f"UV atlas has {np.count_nonzero(overlap)} strictly overlapping texel centers")
    if not np.any(covered):
        raise ValueError("No texel centers were covered by the UV triangles")
    stats = {"uv_zero_area_numerical_slivers": sliver_count, "uv_sliver_total_3d_area": sliver_area,
             "uv_sliver_3d_area_threshold": area_tolerance}
    return packed, covered, stats


def ray_bake(triangles, packed, covered, samples, distance):
    texels = packed[covered]
    geometry = hou.Geometry()
    geometry.createPoints(tuple(map(tuple, texels[:, :3].tolist())))
    geometry.addAttrib(hou.attribType.Point, "N", (0.0, 0.0, 0.0))
    geometry.setPointFloatAttribValues("N", texels[:, 8:11].flatten().tolist())
    sample_node = triangles.parent().createNode("stash", "uv_sample_points", exact_type_name=True)
    sample_node.parm("stash").set(geometry)
    ao = triangles.parent().createNode("attribwrangle", "ray_baked_ambient_occlusion", exact_type_name=True)
    ao.setInput(0, sample_node)
    ao.setInput(1, triangles)
    menu(ao, "class", "point")
    ao.parm("snippet").set(f"#define KTT_AO_SAMPLES {samples}\n#define KTT_AO_DISTANCE {distance}\n"
                           + AO_VEX.read_text(encoding="utf-8"))
    values = np.asarray(cook(ao).pointFloatAttribValues("visibility"), dtype=np.float32)
    if len(values) != len(texels) or not np.all((values >= 0) & (values <= 1)):
        raise RuntimeError("AO ray bake returned invalid visibility")
    output = np.ones(covered.shape, np.float32)
    output[covered] = values
    return output


def pad_atlas(values, coverage, padding):
    filled = coverage.copy()
    for _ in range(padding):
        previous = filled.copy()
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            shifted = np.roll(previous, step, axis=axis)
            border = [slice(None), slice(None)]
            border[axis] = 0 if step > 0 else -1
            shifted[tuple(border)] = False
            add = shifted & ~filled
            values[add] = np.roll(values, step, axis=axis)[add]
            filled[add] = True
    return values


def srgb(linear):
    rgb = np.clip(linear, 0.0, 1.0)
    return np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1.0 / 2.4) - 0.055)


def write_cop_png(network, raw, path):
    byte_rgb = np.ascontiguousarray(np.rint(np.clip(raw, 0.0, 1.0) * 255.0), dtype=np.uint8)
    height, width, _ = byte_rgb.shape
    source = path.parent / (path.stem + "_input.png")
    image = QImage(byte_rgb.data, width, height, byte_rgb.strides[0], QImage.Format_RGB888)
    if not image.save(str(source), "PNG"):
        raise RuntimeError(f"Cannot write raster staging image {source}")
    file_node = network.createNode("file", path.stem + "_atlas", exact_type_name=True)
    file_node.parm("filename1").set(source.as_posix())
    file_node.parm("linearize").set(0)
    menu(file_node, "colorspace", "linear")
    render = network.createNode("rop_comp", path.stem + "_png", exact_type_name=True)
    render.parm("coppath").set(file_node.path())
    render.parm("copoutput").set(path.as_posix())
    render.parm("scopeplanes").set("C")
    menu(render, "convertcolorspace", "off")
    render.parm("gamma").set(1.0)
    menu(render, "trange", "off")
    render.render(frame_range=(1, 1))
    if render.errors() or file_node.errors():
        raise RuntimeError((render.path(), render.errors(), file_node.errors()))
    reopened = QImage(str(path)).convertToFormat(QImage.Format_RGB888)
    if reopened.isNull() or (reopened.width(), reopened.height()) != (width, height):
        raise RuntimeError(f"COP did not publish a readable PNG: {path}")
    pixels = np.frombuffer(reopened.constBits(), dtype=np.uint8).reshape(height, reopened.bytesPerLine())
    if not np.array_equal(pixels[:, :width * 3].reshape(height, width, 3), byte_rgb):
        raise RuntimeError(f"COP changed channel bytes or orientation for {path.name}")
    source.unlink()


def bake_textures(source, output_dir: Path, resolution: int, padding: int = 2, ao_samples: int = 16,
                  ao_distance: float = 0.22):
    """Bake six PNG assets from the final rock SOP into an exclusive directory."""
    if not 64 <= resolution <= 2048 or not 0 <= padding <= 16 or not 4 <= ao_samples <= 128 or not 0 < ao_distance <= 2:
        raise ValueError("Resolution 64..2048, padding 0..16, AO samples 4..128 and distance fraction (0,2] required")
    begin = perf_counter()
    output_dir = new_output(output_dir)
    triangles, geometry = triangulate(source)
    packed, covered, uv_stats = rasterize(geometry, resolution)
    ao = ray_bake(triangles, packed, covered, ao_samples, ao_distance)
    roughness = (0.84 - 0.12 * packed[:, :, 12] + 0.12 * packed[:, :, 6] - 0.18 * packed[:, :, 7]) * covered
    maps = {
        "albedo": (srgb(packed[:, :, 3:6]), "sRGB"),
        "roughness": (roughness, "linear"),
        "ambient_occlusion": (ao, "linear"),
        "crack_mask": (packed[:, :, 6], "linear"),
        "fracture_mask": (packed[:, :, 11], "linear"),
        "material_id": (packed[:, :, 12], "linear"),
    }
    network = hou.node("/img").createNode("img", "ktt_texture_atlas", exact_type_name=True)
    result = {"status": "PASS", "input_node": source.path(), "resolution": [resolution, resolution],
              "triangles": len(geometry.prims()), "covered_texels": int(np.count_nonzero(covered)),
              "uv_strict_overlap_texels": 0, "padding_texels": padding,
              "ao_samples_per_texel": ao_samples, "ao_distance_bounds_diagonal_fraction": ao_distance,
              "cop_publish": "COP2 File to Composite ROP, gamma 1, verified byte-equivalent PNGs",
              "material_ids": {"0": "exterior", "255": "fracture"}, "textures": {}, **uv_stats}
    with TemporaryDirectory(prefix=".texture-bake-", dir=output_dir.parent) as temp:
        staging = Path(temp) / output_dir.name
        staging.mkdir()
        for name, (values, encoding) in maps.items():
            ranged = values[covered]
            image = pad_atlas(values.copy(), covered, padding)
            if image.ndim == 2:
                image = np.repeat(image[:, :, None], 3, axis=2)
            path = staging / f"{name}.png"
            write_cop_png(network, image, path)
            result["textures"][name] = {"path": str(output_dir / path.name), "encoding": encoding,
                                         "min": float(ranged.min()), "max": float(ranged.max()),
                                         "bytes": path.stat().st_size,
                                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        staging.rename(output_dir)
    result["seconds"] = perf_counter() - begin
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--hip", type=Path)
    inputs.add_argument("--geometry", type=Path, help="Exact exported Houdini geometry snapshot")
    parser.add_argument("--node", default="/obj/cliff/asset/OUT")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resolution", type=int, default=256)
    parser.add_argument("--padding", type=int, default=2)
    parser.add_argument("--ao-samples", type=int, default=16)
    parser.add_argument("--ao-distance", type=float, default=0.22)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    input_path = args.hip if args.hip is not None else args.geometry
    input_hash = hashlib.sha256(input_path.read_bytes()).hexdigest()
    if args.hip:
        load_hip(args.hip)
        source = hou.node(args.node)
        if source is None:
            raise ValueError(f"Missing rock SOP {args.node}")
    else:
        mesh = hou.Geometry()
        mesh.loadFromFile(args.geometry.resolve().as_posix())
        container = hou.node("/obj").createNode("geo", "exact_export_snapshot", run_init_scripts=False)
        source = container.createNode("stash", "snapshot", exact_type_name=True)
        source.parm("stash").set(mesh)
    report = bake_textures(source, args.out, args.resolution, args.padding, args.ao_samples, args.ao_distance)
    if hashlib.sha256(input_path.read_bytes()).hexdigest() != input_hash:
        raise RuntimeError(f"Texture bake input changed: {input_path}")
    report.update(input_file=str(input_path), input_sha256=input_hash,
                  input_kind="hip_sop" if args.hip else "geometry_snapshot")
    finish_report(report, args.report or args.out / "texture-report.json")


if __name__ == "__main__":
    run_cli(main)
