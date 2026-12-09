"""Pinned HOM runtime and exclusive output publication."""

import json
import sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import hou

ROOT = Path(__file__).resolve().parents[3]
VERSION = (20, 5, 487)
VEX = ROOT / "src" / "vex"


def run_cli(main) -> None:
    if hou.applicationVersion() != VERSION:
        raise RuntimeError(f"Required Houdini {VERSION}, got {hou.applicationVersion()}")
    try:
        main()
    except Exception:
        print(f"Houdini {hou.applicationVersionString()} | command: {sys.argv}", file=sys.stderr)
        raise


def menu(node, name: str, token: str) -> None:
    parm = node.parm(name)
    parm.set(parm.menuItems().index(token))


def cook(node):
    try:
        node.cook(force=True)
        geometry = node.geometry()
    except hou.Error as error:
        raise RuntimeError(f"Cook failed at {node.path()}: {node.errors()} {node.warnings()}") from error
    if node.errors() or geometry is None:
        raise RuntimeError(f"Invalid SOP output at {node.path()}: {node.errors()}")
    return geometry


def display(node) -> None:
    node.setDisplayFlag(True)
    node.setRenderFlag(True)


def wrangle(parent, source, name: str, path: Path, owner: str):
    node = parent.createNode("attribwrangle", name, exact_type_name=True)
    if source is not None:
        node.setInput(0, source)
    menu(node, "class", owner)
    node.parm("snippet").set(path.read_text(encoding="utf-8-sig"))
    return node


def new_output(path: Path) -> Path:
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Output already exists: {path.absolute()}")
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def publish(path: Path):
    path = new_output(path)
    with TemporaryDirectory(prefix=".publish-", dir=path.parent) as directory:
        staging = Path(directory) / path.name
        yield staging
        if not staging.is_file() or not staging.stat().st_size:
            raise RuntimeError(f"No complete output for {path}")
        staging.rename(path)


def save_hip(path: Path) -> None:
    with publish(path) as staging:
        hou.hipFile.save(staging.as_posix(), save_to_recent_files=False)


def load_hip(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(path)
    hou.hipFile.load(path.resolve().as_posix(), suppress_save_prompt=True)


def finish_report(data: dict, path: Path | None) -> None:
    data["houdini"] = hou.applicationVersionString()
    data["date_time"] = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    data["command"] = sys.argv
    report = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if path is not None:
        with publish(path) as staging:
            staging.write_text(report, encoding="utf-8", newline="\n")
    print(report, end="")
