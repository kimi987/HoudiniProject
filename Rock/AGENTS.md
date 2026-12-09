# AGENTS.md — KTT Procedural Fractured Cliff

## Project
Houdini 20.5.487 procedural fractured cliff and block-rock generator.

## Compatibility
- Target exactly Houdini 20.5.487 unless a compatibility change is explicitly approved.
- Validate HOM node types, parameter names, input indices and VEX behavior in the installed Houdini environment.
- Do not assume newer Houdini APIs exist.
- Use `hython` for repeatable headless execution where possible.

## Coordinate Convention
- X: width
- Y: depth
- Z: vertical
- Default test block: 4 x 2 x 5 Houdini units.

## Engineering Rules
1. Keep VEX algorithms in separate source files.
2. Use Python HOM for node construction, parameter configuration, HDA creation and orchestration.
3. Avoid Python per-point loops for large geometry; prefer VEX/native SOPs.
4. Preserve source geometry and user files; never overwrite original HIP files.
5. Use deterministic seeds for reproducibility.
6. Keep Preview and Final quality paths separate.
7. Log all failures with traceback and Houdini version.
8. Do not claim success without executing the relevant test.
9. Distinguish Exterior and Interior Fracture surfaces.
10. Preserve original face classification through deformation/fracture using explicit attributes or a documented transfer strategy.
11. Do not modify shared HIP/HDA binaries concurrently.
12. Keep module interfaces documented in docs/DATA_CONTRACT.md.

## Attribute Contract
See `docs/DATA_CONTRACT.md`. Any change requires Main Agent approval and an update to the contract.

## Agent Ownership
- Agent 1: src/vex/base/, src/python/base/
- Agent 2: src/vex/fracture/, src/python/fracture/
- Agent 3: src/vex/erosion/, src/vex/cracks/, src/vex/attributes/
- Agent 4: src/vex/modular/, src/python/modular/
- Agent 5: src/python/build/, src/python/hda/, tools/
- Agent 6: tests/, src/python/export/, docs/TEST_STRATEGY.md
- Agent 7: review reports only; no direct edits to owned implementation files.
- Main Agent: integration, public contracts, release HIP/HDA, project status.

## Validation
Record command, version, inputs, output path, PASS/FAIL/NOT RUN and logs.
Use `NEEDS_ARTIST_REVIEW` when visual quality cannot be judged automatically.
