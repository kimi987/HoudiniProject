"""Measure repeatable in-process Houdini cook and working-set samples."""

import argparse
import ctypes
import sys
from pathlib import Path
from time import perf_counter

import hou

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.python.utilities.hom import cook, finish_report, load_hip, run_cli


class MemoryCounters(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("faults", ctypes.c_ulong), *[(field, ctypes.c_size_t) for field in (
        "peak_working_set", "working_set", "peak_paged", "paged", "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile"
    )]]


def memory() -> dict:
    counters = MemoryCounters()
    counters.size = ctypes.sizeof(counters)
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    info = ctypes.windll.psapi.GetProcessMemoryInfo
    info.argtypes = (ctypes.c_void_p, ctypes.POINTER(MemoryCounters), ctypes.c_ulong)
    if not info(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.size):
        raise ctypes.WinError()
    return {"working_set_bytes": counters.working_set, "peak_working_set_bytes": counters.peak_working_set}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hip", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    load_hip(args.hip)
    asset = hou.node("/obj/cliff/asset")
    rows = []
    for mode in (0, 1):
        for quality in (0, 1):
            asset.parm("output_mode").set(mode)
            asset.parm("quality").set(quality)
            started = perf_counter()
            geometry = cook(asset.node("OUT"))
            elapsed = perf_counter() - started
            rows.append({"output_mode": mode, "quality": quality, "seconds": elapsed,
                         "points": geometry.intrinsicValue("pointcount"), "polygons": geometry.intrinsicValue("primitivecount"),
                         **memory()})
    finish_report({"status": "PASS", "input": str(args.hip), "samples": rows,
                   "memory_scope": "entire hython process; cumulative peak; sequential mode switches"}, args.report)


if __name__ == "__main__":
    run_cli(main)
