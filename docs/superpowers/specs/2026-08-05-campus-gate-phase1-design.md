# Campus Gate Phase 1 Design

## Purpose

Create one reusable, stylized-campus entrance gate blockout from the supplied 2D sheet. This is an approval asset for silhouette, scale, modular separation, and the later West/South/North gate variants; it is not a finished art asset.

## Approved composition

- Meter units; Blender authoring axes are X horizontal, Y depth, Z height. The front faces -Y.
- The Phase 1 envelope is 10 m wide, about 2 m deep, and 5 m high.
- The rightward composition is: 1.0 m left pillar, 4.6 m blank school-name wall, 1.4 m folding-barrier placeholder, 1.0 m right pillar, and 2.0 m security booth.
- The folding barrier is deliberately a short reference-sheet placeholder. West, South, and North gate instances will replace only that module with their verified real-world lengths later.
- The security booth is 2 m x 2 m x 3 m, including a simple readable pitched roof.

## Required modular hierarchy

Gate_Root is the asset root. Gate_Main_Frame is a child empty; Left_Pillar, Right_Pillar, and Top_Beam are its children. The following independent mesh modules are children of Gate_Root:

- Gate_Roof
- Gate_Name_Board
- Gate_Security_Booth
- Gate_Folding_Barrier
- Flower_Bed_Left
- Flower_Bed_Right
- Sign_Post

The user-specified PascalCase object names take precedence over the usual snake_case convention for this named asset contract. The asset collection is CampusGate_Asset; cameras and preview-only objects stay outside it.

## Phase 1 geometry

- Pillars read as softly beveled stone-column blockouts: broad base, subtly tapered central body, cap, and a plain round topper silhouette. No masonry joints or surface detail.
- Gate_Name_Board is a plain, rounded blank sign slab with no school emblem or text.
- Top_Beam is a low, simple connecting beam behind the sign silhouette.
- Gate_Roof is a thin, overhanging pavilion-style pitched roof above the booth, with no tiles.
- The booth contains only the room volume, doorway opening/readable front, and window-region volume; it has no glass material or interior.
- The barrier reads as an accordion/lattice silhouette only, with no wheels, locks, or metal treatment.
- Flower beds and sign post are rounded blank placeholders only. There are no flowers, shrubs, trees, pavement, exterior ground, or other environment assets.
- Mesh edges use a 0.05 m bevel and smooth shading where it improves the silhouette.

## Explicit exclusions

Do not create final materials, textures, school name text, school badge, tile patterns, real glass, lighting objects, environment assets, GLB output, or gameplay logic.

## Preview and acceptance

Use Blender Workbench rendering so no lights or final materials are created. Produce one front, one 45-degree, and one top-view PNG. The deliverable is virtual-campus-source/blend/Campus_Gate_Phase1.blend plus those previews. It passes when the approved composition is readable in all three views, all modules remain separate, no camera/light belongs to the asset collection, and the asset stays within 3,000-8,000 triangles.

