# Lequn Building Phase 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an approved-structure-preserving, stylized Lequn Building Phase 2 Blender asset and five review renders.

**Architecture:** A dedicated Blender Python generator creates a new Phase 2 blend with separate building, roof, window, door and conservatory modules. A separate read-only Blender verifier makes spatial-lock, material, object-structure, preview and triangle-budget checks repeatable.

**Tech Stack:** Blender 5.2 LTS, `bpy`, Python standard library.

## Global Constraints

- Keep 26m × 12m × 15m, three floors, front -Y and a centred rear conservatory.
- Preserve mirrored left/right wings and independent wing roof objects.
- Do not export a Lequn GLB or add Phase 3 environment dressing.
- Use warm stylized PBR values only; no external textures or photorealistic materials.
- Keep the asset modular and 8,000–15,000 evaluated triangles.

---

### Task 1: Generate and verify the Phase 2 building

**Files:**
- Create: `virtual-campus-source/scripts/create_lequn_building_phase2.py`
- Create: `virtual-campus-source/scripts/verify_lequn_building_phase2.py`
- Create at run time: `virtual-campus-source/blend/Lequn_Building_Phase2.blend`
- Create at run time: five `virtual-campus-source/exports/style_benchmark/lequn_phase2_*.png` previews

**Interfaces:**
- Consumes: dimensions, orientation and Phase 1 spatial rules from `create_lequn_building_phase1.py`.
- Produces: `Lequn_Building_Asset` containing separate main body, entrance, wings, independent roofs, window modules, door modules, conservatory body/frame and ground base.

- [ ] **Step 1: Write a failing verifier**

Create `verify_lequn_building_phase2.py` with checks for a missing Phase 2 asset collection. Run it against a blank Blender file and confirm exit code 1.

- [ ] **Step 2: Create the minimum Phase 2 generator**

Create `create_lequn_building_phase2.py`. Generate the locked Phase 1 volumes with named objects, then replace opening placeholders with modular framed window/door meshes and split the conservatory into body, frame and glass panels. Save the Phase 2 blend and five named previews.

- [ ] **Step 3: Apply the bounded art pass**

Apply specified warm wall, foundation, blue roof, blue-cyan glass and beige frame materials; bevel dimensions must remain within the approved ranges. Add roof ridge/tile rhythm with low-density geometry. Keep only the permitted ground and scale-reference shrubs.

- [ ] **Step 4: Complete verifier coverage**

Verify all locked dimensions/orientation, roof hierarchy, actual X-mirror geometry, three-floor window levels/spacing, material colours/roughness, required independent modules, absence of Lequn GLB, five 800×600-or-larger previews and 8,000–15,000 evaluated triangles.

- [ ] **Step 5: Run red/green verification and commit**

Run the verifier on a blank scene (expected failure), run `F:\Blender\blender.exe --background --python create_lequn_building_phase2.py`, then run `F:\Blender\blender.exe --background blend\Lequn_Building_Phase2.blend --python-exit-code 1 --python scripts\verify_lequn_building_phase2.py` (expected success). Commit only the two scripts.

### Task 2: Independent visual and constraint review

**Files:**
- Review: Task 1 commit and five Phase 2 previews.

- [ ] **Step 1: Re-run the Blender verifier**

Confirm the locked spatial constraints, material direction and triangle range from fresh output.

- [ ] **Step 2: Inspect five views**

Confirm the asset reads as an Animal-Crossing-inspired building rather than a graybox, while retaining the exact approved silhouette and no Phase 3 dressing.

- [ ] **Step 3: Resolve all Critical or Important findings**

Use a follow-up implementation task for each required correction, re-run the verifier, then commit each correction separately.

- [ ] **Step 4: Stop for user approval**

Share the five local previews and the Phase 2 blend link. Do not begin Phase 3 or GLB export until the user approves.
