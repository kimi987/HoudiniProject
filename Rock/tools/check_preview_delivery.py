"""Check measurable content of the saved terrain preview with Houdini's PySide2."""

import argparse
import hashlib
import sys
import traceback
from pathlib import Path
from tempfile import mkdtemp

from PySide2.QtGui import QImage

from houdini_common import format_json, run_cli
from run_smoke_test import digest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT = PROJECT_ROOT / "checkpoints"
DEFAULT_OUTPUT_ROOT = PROJECT_ROOT / "artifacts" / "phase-08"
WIDTH, HEIGHT = 640, 480
MIN_FOREGROUND_ALPHA = 128
FOREGROUND_FRACTION_RANGE = (0.05, 0.80)
MIN_CHANNEL_DIFFERENCE = 8
MIN_COLOR_FRACTION = 0.01


def count_pixels(image: QImage) -> tuple[int, int, int]:
    foreground = warm = cool = 0
    for y in range(image.height()):
        for x in range(image.width()):
            red, _, blue, alpha = image.pixelColor(x, y).getRgb()
            if alpha >= MIN_FOREGROUND_ALPHA:
                foreground += 1
                warm += red - blue >= MIN_CHANNEL_DIFFERENCE
                cool += blue - red >= MIN_CHANNEL_DIFFERENCE
    return foreground, warm, cool


def verify_preview(result: dict) -> None:
    payload = (CHECKPOINT / "preview.png").read_bytes()
    result["preview_sha256"] = hashlib.sha256(payload).hexdigest()
    result["checkpoint_sha256"] = digest(CHECKPOINT / "terrain.hip")
    checks = result["checks"]

    image = QImage.fromData(payload)
    if not payload.startswith(b"\x89PNG\r\n\x1a\n") or image.isNull():
        raise ValueError("Checkpoint preview is not a decodable PNG")
    checks["png_decodes"] = True

    width, height = image.width(), image.height()
    metrics = {"width": width, "height": height, "total_pixels": width * height}
    result["metrics"] = metrics
    if (width, height) != (WIDTH, HEIGHT):
        raise ValueError(f"Expected {WIDTH}x{HEIGHT}, got {width}x{height}")
    checks["resolution"] = True

    foreground, warm, cool = count_pixels(image)
    foreground_fraction = foreground / metrics["total_pixels"]
    metrics.update(foreground_pixels=foreground, foreground_fraction=foreground_fraction,
                   warm_pixels=warm, cool_pixels=cool)
    low, high = FOREGROUND_FRACTION_RANGE
    if not image.hasAlphaChannel() or not low <= foreground_fraction <= high:
        raise ValueError(f"Expected a transparent background and foreground fraction in [{low}, {high}], "
                         f"got {foreground_fraction:.4f}")
    checks["foreground_coverage"] = True

    warm_fraction = warm / foreground
    cool_fraction = cool / foreground
    metrics.update(warm_fraction_of_foreground=warm_fraction, cool_fraction_of_foreground=cool_fraction)
    if min(warm_fraction, cool_fraction) < MIN_COLOR_FRACTION:
        raise ValueError(f"Expected both cool and warm pixels to cover at least {MIN_COLOR_FRACTION:.1%} "
                         f"of the foreground, got {cool_fraction:.2%} cool and {warm_fraction:.2%} warm")
    checks["foreground_colors"] = True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    args = parser.parse_args()
    output_root = args.output_root.resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    directory = Path(mkdtemp(prefix="preview-", dir=output_root))
    result_path = directory / "result.json"
    result = {
        "status": "failed",
        "checks": {name: False for name in ("png_decodes", "resolution", "foreground_coverage", "foreground_colors")},
        "artist_review": "NEEDS_ARTIST_REVIEW",
        "run_directory": str(directory),
        "thresholds": {
            "min_foreground_alpha": MIN_FOREGROUND_ALPHA,
            "foreground_fraction_range": FOREGROUND_FRACTION_RANGE,
            "min_red_blue_difference": MIN_CHANNEL_DIFFERENCE,
            "min_warm_and_cool_fraction_of_foreground": MIN_COLOR_FRACTION,
        },
    }
    try:
        verify_preview(result)
        result["status"] = "passed"
    except Exception:
        result["traceback"] = traceback.format_exc()
        print(f"Preview delivery checks failed: {result_path}", file=sys.stderr)
        raise
    finally:
        result_path.write_text(format_json(result), encoding="utf-8", newline="\n")
    print(f"Preview delivery checks passed: {result_path}")


if __name__ == "__main__":
    run_cli(main)
