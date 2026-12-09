# Data Contract

## Coordinate Convention
X = width, Y = depth, Z = vertical. Default block dimensions: 4 x 2 x 5.
The canonical bounds are `[-X/2, X/2] × [-Y/2, Y/2] × [0, Z]`. `rest` stores point positions in this frame before any deformation. Fracture may insert points, which receive coordinates in the same frame.

## Attribute Schema
| Attribute | Class | Type | Meaning |
|---|---|---|---|
| P | Point | vector3 | Position |
| N | Vertex | vector3 | Normal after deformation |
| rest | Point | vector3 | Undeformed local position |
| uv | Vertex | float3 | Houdini UV convention, only first two components encode UV |
| Cd | Point | vector3 | Debug/display color |
| face_id | Primitive | int | PX=0, NX=1, PY=2, NY=3, PZ=4, NZ=5. Generated interior faces use -1 |
| surface_type | Primitive | int | 0 exterior, 1 interior fracture, 2 crack, 3 strata |
| rock_id | Primitive | int | Rock identifier, 0 on a standalone rock |
| piece_id | Primitive | int | Fracture piece identifier |
| name | Primitive | string | Houdini piece name when needed |
| fmask_px...fmask_nz | Point | float | Six original face masks |
| edge_mask | Point | float | Edge proximity |
| corner_mask | Point | float | Corner proximity |
| boundary_mask | Point | float | Modular boundary protection |
| erosion_mask | Point | float | Erosion influence |
| fracture_mask | Primitive | float | 1 on generated fracture surfaces |
| crack_mask | Point | float | Recessed crack influence |
| strata_mask | Point | float | Stratification influence |

All mask values should be clamped to [0,1] unless the algorithm explicitly documents another range.
Never assume an attribute survives a fracture or remesh operation. Test and document propagation.

## Module Interface

- `build_base(parent)` returns a closed, subdivided block with original face identity stored before downstream deformation.
- `build_fracture(parent, source)` returns primary and secondary stage SOPs. Original faces are classified while `P` still coincides with `rest`, with native fracture groups providing the authoritative interior/exterior distinction.
- `build_surface(parent, source)` returns erosion and crack/strata stage SOPs. Displacement uses a shared `rest` field so duplicate interface points make matching decisions. Exterior selection uses six independent toggles. Original face identity persists.
- Builders add SOPs under one subnet. Local channels read the subnet parameters. The integrator owns publishing, HDA definition, and scene checkpoints.

The source block has a closed shell. Fragments are closed independent pieces and may share coincident interface locations while assembled. The geometry checker scopes edge counts by piece so coincident interfaces are not merged during validation.
