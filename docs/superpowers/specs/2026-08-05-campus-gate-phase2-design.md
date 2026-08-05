# Campus Gate Phase 2 Design

## Purpose

Refine the approved `Campus_Gate_Phase1.blend` into a colored, cozy stylized campus-gate asset while preserving every approved structural measurement. Phase 2 changes shape quality, modular surface treatment, and presentation color only. It does not add the Phase 3 environment dressing or export a GLB.

## Chosen refinement approach

Use a non-destructive refinement pass over the Phase 1 scene. Keep every approved primary module and its parent relationship, then add small independent detail meshes for stone courses, sign framing, roof tiles, booth glazing, and cartoon gate bars. This is preferred over rebuilding the gate because it keeps the exact 10 m layout and makes later West, South, and North barrier-length variants safe.

## Locked Phase 1 structure

- Blender units remain metric metres with X horizontal, Y depth, and Z height; the front faces -Y.
- The evaluated asset envelope remains exactly X=-5..5 m, Y=-1..1 m, and Z=0..5 m.
- The approved X ranges remain unchanged:
  - `Left_Pillar`: -5.0..-4.0 m
  - `Gate_Name_Board`: -4.0..0.6 m
  - `Gate_Folding_Barrier`: 0.6..2.0 m
  - `Right_Pillar`: 2.0..3.0 m
  - `Gate_Security_Booth` plus `Gate_Roof`: 3.0..5.0 m
- Pillar centers, security-booth position, 1.4 m gate-opening/barrier width, hierarchy, and overall proportions do not move.
- The original module names and separation remain intact: `Gate_Root`, `Gate_Main_Frame`, `Left_Pillar`, `Right_Pillar`, `Top_Beam`, `Gate_Roof`, `Gate_Name_Board`, `Gate_Security_Booth`, `Gate_Folding_Barrier`, `Flower_Bed_Left`, `Flower_Bed_Right`, and `Sign_Post`.

## Shape language

- Stone structures use 0.08 m bevels, roof elements use 0.05 m bevels, and small props/details use 0.03 m bevels.
- All visible structural edges are softened without expanding outside the locked envelope.
- Smooth shading and deliberately marked structural edges preserve clean planar faces while avoiding a CAD-like silhouette.
- Proportions stay toy-like and readable; no new architectural volume changes the approved composition.

## Pillars and monument wall

- Each pillar keeps the existing wider base, tapered body, cap, and round topper silhouette.
- Add shallow stone-course segmentation and a small amount of deterministic scale variation. Segmentation must read as handcrafted masonry, not a realistic stone texture.
- The name wall gains a thicker warm-stone frame and a shallow recessed center panel.
- Add one blank circular logo medallion placeholder. Do not create the final school badge.
- Keep the name panel blank. Reserve a clean horizontal area for `Nanjing Vocational University of Industry Technology`, but do not add any text object or lettering in Phase 2.

## Roof and guard booth

- Keep the booth roof pitched and within its existing 2 m x 2 m x 3 m combined envelope.
- Add visible blue tile bands, roof thickness, a small overhang, and rounded eaves. Tile bands are simplified repeated geometry, not texture-driven realistic tiles.
- The guard booth receives warm beige wall material, soft-blue roof material, stylized cyan glass panels, and rounded corners.
- Door and window regions remain readable and separate. No interior, furniture, or realistic transparent-glass setup is added.

## Gate and placeholder props

- Replace the gray accordion impression with rounded, simplified blue-gray cartoon metal bars while retaining the same 1.4 m module span and independent `Gate_Folding_Barrier` object.
- `Sign_Post` becomes a warm wooden directional-sign placeholder with no text.
- `Flower_Bed_Left` and `Flower_Bed_Right` remain empty rounded planter-base placeholders. They may receive warm stone/wood colors but contain no flowers or vegetation.

## Material palette

Use simple stylized Principled materials with no image textures:

- warm cream stone/wall: `#F1DBB8`, high roughness, non-metallic
- warm beige trim/frame: `#E4C985`, high roughness, non-metallic
- soft blue roof: `#5576AF`, medium-high roughness, non-metallic
- roof highlight: `#6B8CC7`, medium-high roughness, non-metallic
- stylized cyan glass: `#A7D8F0`, soft reflective color without realistic refraction
- warm wood: `#A96B35`, high roughness, non-metallic
- cartoon gate metal: muted blue-gray, low metallic response and medium-high roughness

The palette must visually match `TeachingBuilding_Module`. Phase 2 uses Blender Workbench material-color previews so no light object is required or allowed.

## Explicit exclusions

Do not add vegetation, flowers, roads, pavement, ground platforms, lamps, environment lighting, text, final logo artwork, textures, interiors, animations, gameplay elements, or GLB output. Do not modify or stage the user's existing untracked teaching-building or benchmark files.

## Output and acceptance

Create:

- `virtual-campus-source/blend/Campus_Gate_Phase2.blend`
- `virtual-campus-source/exports/style_benchmark/campus_gate_phase2_front.png`
- `virtual-campus-source/exports/style_benchmark/campus_gate_phase2_45deg.png`
- `virtual-campus-source/exports/style_benchmark/campus_gate_phase2_top.png`

Acceptance requires:

- exact locked Phase 1 envelope, module ranges, hierarchy, pillar positions, booth position, and gate-opening width
- clearly rounded cozy styling in front and 45-degree views
- visible pillar stone courses, recessed sign panel, blank logo placeholder, layered blue booth roof, stylized booth glazing, rounded barrier bars, and wooden sign placeholder
- material colors matching the teaching-building palette
- no light objects, vegetation, flowers, roads, text objects, final logo geometry, ground platform, or GLB
- three current, non-empty material-color Workbench previews
- an evaluated triangle count between 8,000 and 15,000, excluding preview cameras

