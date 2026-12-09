"""Check that the shipped assets match the successful Houdini and Unity evidence."""

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "output/reports"
ASSET = "KTT_Procedural_Fractured_Cliff"
MAPS = {"albedo", "roughness", "ambient_occlusion", "crack_mask", "fracture_mask", "material_id"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def passed(name):
    data = json.loads((REPORTS / f"{name}.json").read_text(encoding="utf-8-sig"))
    require(data.get("status") == "PASS", f"{name} did not pass")
    return data


def digest(path):
    require(path.is_file() and path.stat().st_size > 0, f"Missing or empty artifact: {path}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def same_digest(path, expected):
    require(digest(path) == expected, f"Evidence hash mismatch: {path}")


def release_geometry():
    hip = ROOT / f"hip/release/{ASSET}.hip"
    hda = ROOT / f"hda/{ASSET}.hda"
    packaged = passed("release-build")
    require(packaged["embedded"] and packaged["seams"]["status"] == "PASS", "Embedded package check failed")
    scene, library = passed("release-hip-matrix"), passed("release-hda-matrix")
    same_digest(hip, scene["sha256"])
    same_digest(hda, library["sha256"])
    same_digest(ROOT / "hip/checkpoints/phase-08-production.hip", scene["sha256"])
    for quality in ("preview", "final"):
        require(scene[quality]["signature"] == library[quality]["signature"], f"Single-rock {quality} differs")
        a, b = scene["modular"][quality], library["modular"][quality]
        require(a["geometry"]["signature"] == b["geometry"]["signature"], f"Modular {quality} differs")
        require(a["seam"]["status"] == b["seam"]["status"] == "PASS", f"Modular {quality} seam failed")
    return scene["sha256"]


def production(hip_sha):
    unity = passed("unity-import")
    scenes = {PureWindowsPath(path).name: value for path, value in unity["source_hip_sha256"].items()}
    require(unity["exit_code"] == 0 and scenes == {f"{ASSET}.hip": hip_sha}, "Wrong Unity source")
    imports = {PureWindowsPath(path).name: value for path, value in unity["release_sha256"].items()}
    artifacts = {}
    for mode in ("rock", "cliff"):
        export, uv, bake = (passed(name) for name in (f"fbx-{mode}", f"{mode}-fbx-uv", f"{mode}-textures"))
        require(export["input_sha256"] == hip_sha and len(export["assets"]) == 1, f"Wrong {mode} export")
        snapshot = ROOT / "output/geometry" / f"KTT_{mode.title()}.bgeo.sc"
        same_digest(snapshot, uv["snapshot_sha256"])
        require(bake["input_sha256"] == uv["snapshot_sha256"], f"Unrelated {mode} bake")
        require(uv["unmatched_snapshot_faces"] == uv["unmatched_fbx_faces"] == 0, f"{mode} FBX UV mismatch")
        require(bake["uv_strict_overlap_texels"] == 0 and bake["covered_texels"] > 0, f"{mode} atlas failed")
        require(set(bake["textures"]) == MAPS, f"Incomplete {mode} map set")
        for name, entry in bake["textures"].items():
            same_digest(ROOT / "output/textures" / mode / f"{name}.png", entry["sha256"])
        fbx = export["assets"][0]["fbx"]
        for part in ("LOD0", "LOD1", "Collision"):
            name = f"KTT_{mode.title()}_{part}.fbx"
            sha = fbx[part]["sha256"]
            same_digest(ROOT / "output/fbx" / name, sha)
            require(imports.get(name) == sha, f"Unity tested another {name}")
        require(fbx["LOD0"]["sha256"] == uv["fbx_sha256"], f"{mode} UV tested another LOD0")
        artifacts[mode] = {"seed": export["assets"][0]["seed"], "atlas": bake["resolution"],
                           "texture_count": len(MAPS), "fbx_count": len(fbx)}
    return artifacts, unity["unity_version"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    hip_sha = release_geometry()
    assets, unity_version = production(hip_sha)
    for name in ("integration-matrix", "rock-ao-fixture", "performance"):
        require(passed(name)["houdini"] == "20.5.487", f"Wrong Houdini runtime in {name}")
    for mode in ("rock", "cliff"):
        preview = passed(f"final-{mode}-preview")
        require(preview["input_sha256"] == hip_sha and preview["engine"] == "karma", f"Unrelated {mode} preview")
        digest(ROOT / "output/previews" / f"final-{mode}" / "perspective.png")
        technical = passed(f"final-{mode}-technical")
        require(technical["input_sha256"] == hip_sha and technical["final"], f"Unrelated {mode} technical views")
        for view in ("front", "side", "top", "perspective", "wireframe", "close-up"):
            digest(ROOT / "output/previews" / f"final-{mode}-technical" / f"{view}.png")
    result = {"status": "PASS", "houdini": "20.5.487", "unity": unity_version,
              "date_time": datetime.now().astimezone().isoformat(timespec="seconds"),
              "hip_sha256": hip_sha, "assets": assets, "visual_status": "NEEDS_ARTIST_REVIEW"}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
