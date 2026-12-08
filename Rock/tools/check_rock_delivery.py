"""Audit procedural-rock phase records and their committed deliverables."""

import hashlib
import json
import re

from check_phase import ROOT, check_commit_scope, checkpoint_hashes, git_bytes, git_output, read_json, require, sha256

ROCK = ROOT / "checkpoints" / "rock"
EVIDENCE = ROCK / "evidence"
STATUS = ROOT / "PROJECT_STATUS.md"
DELIVERABLES = {"procedural_rock.hip", "geometry.json", "preview.png", "preview_seed_37.png", "preview_seed_81.png"}


def audit_rock_delivery() -> dict:
    rows = re.findall(r"^\| R(\d) \| [^|]+ \| ([A-Z_]+) \|", STATUS.read_text(encoding="utf-8"), re.M)
    statuses = {int(number): state for number, state in rows}
    require(len(rows) == 10 and set(statuses) == set(range(10)), "Expected one status row per rock phase")
    commits = {}
    for line in git_output("log", "--format=%H%x09%s", "--", STATUS.name).splitlines():
        match = re.fullmatch(r"([0-9a-f]+)\tRock phase ([0-9]): .+", line)
        if match:
            commits.setdefault(int(match[2]), match[1])
    prefix = git_output("rev-parse", "--show-prefix")
    require(prefix == "Rock/", f"Unexpected project scope {prefix!r}")

    completed = {}
    next_phase = None
    for phase in range(10):
        if statuses[phase] != "COMPLETED" or phase not in commits:
            next_phase = phase
            break
        record = f"phase-{phase:02}.json"
        working = read_json(EVIDENCE / record)
        committed = git_bytes("cat-file", "blob", f"{commits[phase]}:{prefix}checkpoints/rock/evidence/{record}")
        require(working["status"] == "passed" and working == json.loads(committed.decode("utf-8-sig")),
                f"Rock phase {phase} evidence is incomplete or differs from its commit")
        check_commit_scope(commits[phase], prefix)
        completed[phase] = commits[phase]

    result = {"commit_scope": prefix, "completed_commits": completed, "next_phase": next_phase}
    if 8 in completed:
        manifest = read_json(ROCK / "sha256.json")
        require(set(manifest) == DELIVERABLES, "Rock checksum manifest is incomplete")
        delivery = read_json(EVIDENCE / "phase-08.json")
        require(delivery["manifest"] == manifest and delivery["artist_review"] == "NEEDS_ARTIST_REVIEW",
                "Rock release evidence differs from its manifest or review status")
        for name, expected in manifest.items():
            committed = git_bytes("cat-file", "blob", f"{commits[8]}:{prefix}checkpoints/rock/{name}")
            require(sha256(ROCK / name) == expected and hashlib.sha256(committed).hexdigest() == expected,
                    f"Rock deliverable differs from its working or Git checksum: {name}")
        baseline = read_json(EVIDENCE / "phase-00.json")
        require(checkpoint_hashes() == baseline["terrain_manifest"], "Earlier terrain checkpoint has changed")
        git_output("diff", "--check", baseline["prior_head"], "--", ".")
        result["artifact_sha256"] = manifest
    return result


if __name__ == "__main__":
    result = audit_rock_delivery()
    pending = result["next_phase"]
    if pending is None:
        print("Rock phases 0-9 complete; committed evidence and deliverables verified")
    else:
        print(f"Resume rock phase R{pending}; preceding phase commits and evidence verified")
