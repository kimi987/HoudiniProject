"""Shared runtime, scene I/O and HOM helpers for the CLI tools."""

import argparse
import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import hou

HOUDINI_VERSION = (20, 5, 487)
HIP_SUFFIXES = (".hip", ".hiplc", ".hipnc")


def require_version() -> None:
    if hou.applicationVersion() != HOUDINI_VERSION:
        raise RuntimeError(f"Requires Houdini 20.5.487, got {hou.applicationVersionString()}")


def run_cli(main: Callable[[], None]) -> None:
    require_version()
    main()


def positive_int(value: str) -> int:
    integer = int(value)
    if integer < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return integer


def add_scene_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--hip", type=Path, required=True, help="HIP to open as input")
    parser.add_argument("--node", required=True, help="Absolute path to the SOP to cook")


def load_sop(path: Path, node_path: str) -> hou.SopNode:
    if not node_path.startswith("/"):
        raise ValueError(f"Expected an absolute SOP path: {node_path}")
    if path.suffix.lower() not in HIP_SUFFIXES:
        raise ValueError(f"Expected a HIP input file: {path}")
    if not path.is_file():
        raise FileNotFoundError(f"HIP input file does not exist: {path.resolve()}")
    hou.hipFile.load(path.resolve().as_posix(), suppress_save_prompt=True)
    sop = hou.node(node_path)
    if not isinstance(sop, hou.SopNode):
        raise ValueError(f"No SOP node at {node_path} in {path.resolve()}")
    return sop


def cook_sop(sop: hou.SopNode) -> hou.Geometry:
    geometry = None
    try:
        sop.cook(force=True)
        geometry = sop.geometry()
    except hou.Error as error:
        messages = "\n".join(sop.errors() + sop.warnings())
        raise RuntimeError(f"Cook failed at {sop.path()}\n{messages}") from error
    if sop.errors() or geometry is None:
        messages = "\n".join(sop.errors() + sop.warnings())
        raise RuntimeError(f"Cook did not produce valid geometry at {sop.path()}\n{messages}")
    return geometry


def set_menu_choice(node: hou.Node, parameter_name: str, token: str) -> None:
    parm = node.parm(parameter_name)
    parm.set(parm.menuItems().index(token))


def set_sop_output(sop: hou.SopNode) -> None:
    sop.setDisplayFlag(True)
    sop.setRenderFlag(True)


def new_output(path: Path, suffixes: tuple[str, ...]) -> Path:
    if path.suffix.lower() not in suffixes:
        raise ValueError(f"Expected output extension {', '.join(suffixes)}: {path}")
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Output already exists: {path.absolute()}")
    output = path.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    return output


@contextmanager
def staged_output(output: Path) -> Iterator[Path]:
    """Publish a completed file on Windows, where rename rejects an existing destination."""
    with TemporaryDirectory(prefix=".houdini-", dir=output.parent) as staging_directory:
        staged_path = Path(staging_directory) / output.name
        yield staged_path
        if not staged_path.is_file() or staged_path.stat().st_size == 0:
            raise RuntimeError(f"No complete output was generated for {output}")
        staged_path.rename(output)


def save_hip(path: Path) -> Path:
    output = new_output(path, HIP_SUFFIXES)
    with staged_output(output) as staged_path:
        hou.hipFile.save(staged_path.as_posix(), save_to_recent_files=False)
    return output


def format_json(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
