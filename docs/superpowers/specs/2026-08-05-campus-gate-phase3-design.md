# Campus Gate Phase 3 Design

## Purpose

Finish the approved Phase 2 campus gate as a complete Animal Crossing-inspired entrance diorama and export it as a modular WebGL asset. Phase 3 adds final material treatment, identity text, entrance ground, lightweight landscaping, presentation lighting, and a production GLB. It does not rebuild or reposition the approved gate.

## Chosen approach

Open `Campus_Gate_Phase2.blend` and add a non-destructive Phase 3 layer. Locked gate modules retain their exact mesh geometry, modifiers, transforms, hierarchy, and bounds. New identity, environment, and presentation elements are separate named objects or collections. This keeps the gate reusable and allows West, South, and North gate variants to replace only their barrier module later.

## Locked gate contract

- Preserve the exact primary gate envelope X=-5..5 m, Y=-1..1 m, Z=0..5 m.
- Preserve the Phase 2 hierarchy, pillar positions, booth position, sign-panel position, roof structure, and 1.4 m barrier opening.
- Preserve the approved primary X ranges:
  - `Left_Pillar`: -5.0..-4.0 m
  - `Gate_Name_Board`: -4.0..0.6 m
  - `Gate_Folding_Barrier`: 0.6..2.0 m
  - `Right_Pillar`: 2.0..3.0 m
  - `Gate_Security_Booth`: 3.0..5.0 m
- New environment geometry may extend outside that envelope but must not alter any locked object.

## Final material treatment

- Main sandstone remains `#F1DBB8` with roughness 0.75-0.85.
- Add restrained warm-light and warm-shadow stone variants to selected blocks. Variation is color/material assignment only; no dirty or photoreal texture is used.
- Roof remains `#5576AF`, with the existing raised tile bands and a subtle lighter-blue roughness variation.
- Use simple Principled materials without image textures. All materials remain non-metallic except a restrained response on cartoon metal hardware.
- Booth glazing stays `#A7D8F0`, gains alpha/transparency, and receives a dark, shallow interior-shadow panel behind the glass. No modeled interior is created.

## Entrance identity

- Add the exact school name `南京工业职业技术大学` in blue on the approved sign panel.
- Use `C:\Windows\Fonts\STXINGKA.TTF` for a handwritten campus character. If unavailable, check `STKAITI.TTF`, `simkai.ttf`, then `msyh.ttc`; fail clearly if none exists.
- Convert all text to mesh before saving/exporting so the GLB has no system-font dependency.
- Keep the existing blue circular emblem placeholder and add only a simple cream inner ring. Do not reproduce the final official logo artwork.
- The school name and emblem must be the front-view visual focus without extending beyond the sign frame.

## Guard booth

- Keep the approved booth and roof geometry unchanged.
- Retain warm beige walls and blue roof.
- Use stylized semi-transparent cyan windows and a separate dark interior-shadow mesh.
- Do not add furniture, a person, or a navigable interior.

## Entrance environment

- Add a softly beveled 12 m x 6.5 m ground base centered around the existing gate, spanning X=-6..6 m and Y=-4..2.5 m. Its top stays at Z=0 and its thickness extends downward only.
- Add a warm brick-pavement field and a front road-connection strip. Brick lines are lightweight repeated mesh strips, not individual high-poly bricks or textures.
- Populate the existing planter area along the monument wall with organic low-poly rounded bushes and small stylized flowers. Do not use realistic plants or plain sphere bushes.
- Add two classic campus lamp-post meshes and four short bollards near the front road edge.
- Keep environment categories as separate modular objects under `Gate_Root`.

## Direction sign

- Build three small rounded wooden arrow boards around the existing `Sign_Post`.
- Add the exact labels `教学楼`, `图书馆`, and `食堂` in a light cream color.
- Convert direction text to mesh before export and keep each board readable from the front/45-degree cameras.

## Presentation

- Use Blender Eevee for the final preview.
- Add one warm afternoon key light, one soft fill, a warm world background, soft shadows, and ambient/contact shading.
- Keep presentation cameras and lights outside `CampusGate_Asset` in a presentation-only collection.
- Render only front and 45-degree PNG previews. Presentation cameras and lights are excluded from the GLB.

## WebGL output

- Export `virtual-campus-source/exports/Campus_Gate_Module.glb` with Y-up glTF conversion, materials, normals, and modular mesh names.
- Exclude cameras, lights, animations, and unused datablocks.
- The GLB must contain the Chinese sign text and direction text as meshes, no font curves, no camera nodes, and no light extension.
- Evaluated scene geometry and exported GLB geometry must stay between 10,000 and 18,000 triangles.

## Required objects

Add these independent asset objects:

- `Gate_School_Name_Text`
- `Gate_Logo_Ring`
- `Gate_Booth_Interior_Shadow`
- `Gate_Direction_Boards`
- `Gate_Direction_Text`
- `Gate_Environment_Base`
- `Gate_Brick_Pavement`
- `Gate_Brick_Lines`
- `Gate_Entrance_Road`
- `Gate_Environment_Bushes`
- `Gate_Environment_Flowers`
- `Gate_Environment_Lamp_Posts`
- `Gate_Environment_Bollards`

## Outputs and acceptance

Create:

- `virtual-campus-source/blend/Campus_Gate_Phase3.blend`
- `virtual-campus-source/exports/Campus_Gate_Module.glb`
- `virtual-campus-source/exports/style_benchmark/campus_gate_phase3_front.png`
- `virtual-campus-source/exports/style_benchmark/campus_gate_phase3_45deg.png`

Acceptance requires:

- all locked Phase 2 gate geometry, positions, hierarchy, and module ranges remain unchanged
- exact school and direction-sign text is readable and exported as mesh
- warm sandstone/blue-roof material language matches `TeachingBuilding_Module`
- transparent stylized booth glass with a simple interior-shadow panel
- brick pavement, road connection, organic rounded bushes, flowers, two lamp posts, and four bollards
- warm Eevee front and 45-degree previews with soft shadows
- a valid non-empty GLB with modular object names, Y-up conversion, materials, no cameras/lights/animations/font objects, and 10,000-18,000 triangles

