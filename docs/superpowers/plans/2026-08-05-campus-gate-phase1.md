# Campus Gate Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (- [ ]) syntax for tracking.

**Goal:** Generate and validate the approved 10 m modular campus-gate Phase 1 blockout as a Blender .blend and three Workbench previews.

**Architecture:** A dedicated Blender Python generator creates an isolated CampusGate_Asset collection and a separate preview-camera collection. A read-only Blender verifier checks the metric scene, exact modular object set and hierarchy, dimensions, lack of final-production artefacts, triangle budget, and previews.

**Tech Stack:** Blender 5.2 Python (bpy), Python standard library, Blender Workbench renderer.

## Global Constraints

- Use metres: METRIC, scale 1.0, and METERS.
- Preserve the approved 10 m x approximately 2 m x 5 m blockout composition from docs/superpowers/specs/2026-08-05-campus-gate-phase1-design.md.
- Use the exact PascalCase modular object names in the approved design; each visible module is an independent object.
- Use 0.05 m bevels and smooth shading only for soft blockout silhouettes.
- Do not create final materials, textures, text, badge, vegetation, lights, GLB files, or detailed guard-booth interiors.
- Generate only blend/Campus_Gate_Phase1.blend and three PNG previews under exports/style_benchmark/.
- Keep the asset between 3,000 and 8,000 evaluated triangles, excluding cameras and preview-only objects.

---

### Task 1: Create and validate the modular gate blockout

**Files:**

- Create: virtual-campus-source/scripts/create_campus_gate_phase1.py
- Create: virtual-campus-source/scripts/verify_campus_gate_phase1.py
- Create at runtime: virtual-campus-source/blend/Campus_Gate_Phase1.blend
- Create at runtime: virtual-campus-source/exports/style_benchmark/campus_gate_phase1_front.png
- Create at runtime: virtual-campus-source/exports/style_benchmark/campus_gate_phase1_45deg.png
- Create at runtime: virtual-campus-source/exports/style_benchmark/campus_gate_phase1_top.png

**Interfaces:**

- Produces CampusGate_Asset, CampusGate_Preview_Rig, and the exact asset objects: Gate_Root, Gate_Main_Frame, Left_Pillar, Right_Pillar, Top_Beam, Gate_Roof, Gate_Name_Board, Gate_Security_Booth, Gate_Folding_Barrier, Flower_Bed_Left, Flower_Bed_Right, and Sign_Post.
- create_campus_gate_phase1.py must save Campus_Gate_Phase1.blend and render the three named PNG files without adding a light object.
- verify_campus_gate_phase1.py must load the generated scene and print a JSON result prefixed with CAMPUS_GATE_PHASE1_VERIFIED.

- [ ] **Step 1: Write the failing Blender verifier first**

Create verify_campus_gate_phase1.py as a read-only validation script. It must require CampusGate_Asset, the exact object set above, METRIC/METERS, Gate_Root/Gate_Main_Frame parent relationships, independent pillar/barrier/booth modules, a 10 m-wide overall envelope, 5 m maximum height, 2 m x 2 m x 3 m booth dimensions, a 3,000-8,000 triangle budget, no camera/light in the asset collection, and the three non-empty preview PNG files.

- [ ] **Step 2: Run the verifier to establish RED**

Run:

~~~powershell
& 'F:\Blender\blender.exe' --background --python scripts/verify_campus_gate_phase1.py
~~~

Expected: it fails because CampusGate_Asset does not yet exist.

- [ ] **Step 3: Implement the minimal blockout generator**

Create create_campus_gate_phase1.py with a scene-clear helper, mesh builders for boxes, tapered pillar segments, simple roof prism, and barrier lattice, plus an object helper that parents every module as specified. Apply 0.05 m bevel modifiers and smooth shading to geometry. Set Workbench rendering and create only three cameras in CampusGate_Preview_Rig; render front, 45-degree, and top images. Do not instantiate bpy.data.materials or bpy.data.lights.

- [ ] **Step 4: Run the Blender generator**

Run:

~~~powershell
& 'F:\Blender\blender.exe' --background --python scripts/create_campus_gate_phase1.py
~~~

Expected: a .blend and all three non-empty preview PNGs are produced; no GLB is written.

- [ ] **Step 5: Run the verifier to establish GREEN**

Run:

~~~powershell
& 'F:\Blender\blender.exe' --background blend/Campus_Gate_Phase1.blend --python scripts/verify_campus_gate_phase1.py
~~~

Expected: CAMPUS_GATE_PHASE1_VERIFIED reports all required objects, dimensions, preview paths, no asset lights/cameras, and a triangle count in range.

- [ ] **Step 6: Inspect the three rendered previews**

Confirm that front view reads as pillar + name wall + barrier + pillar + booth; the 45-degree view shows the booth roof and 2 m depth; top view proves the compact 10 m layout. Correct only silhouette, proportion, or modular separation defects, then rerun Step 5.

- [ ] **Step 7: Commit only source and documentation**

~~~powershell
git add docs/superpowers/specs/2026-08-05-campus-gate-phase1-design.md docs/superpowers/plans/2026-08-05-campus-gate-phase1.md virtual-campus-source/scripts/create_campus_gate_phase1.py virtual-campus-source/scripts/verify_campus_gate_phase1.py
git commit -m "feat: add modular campus gate phase1 blockout"
~~~

Do not stage generated .blend or .png files.

