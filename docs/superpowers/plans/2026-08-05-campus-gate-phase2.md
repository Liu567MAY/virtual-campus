# Campus Gate Phase 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert the approved Phase 1 campus-gate blockout into a colored, rounded, modular cozy-campus Phase 2 asset without changing any approved dimensions or placements.

**Architecture:** A dedicated Blender refinement script opens the Phase 1 `.blend`, preserves the original named modules and hierarchy, adjusts bevel/material settings, adds small independently named detail meshes, renders three Workbench material-color previews, and saves a new Phase 2 `.blend`. A separate read-only Blender verifier compares locked layout values and validates materials, details, exclusions, previews, and triangle budget.

**Tech Stack:** Blender 5.2 Python (`bpy`), Python standard library, Blender Workbench renderer, Git.

## Global Constraints

- Preserve the exact Phase 1 evaluated envelope X=-5..5 m, Y=-1..1 m, Z=0..5 m.
- Preserve the exact Phase 1 hierarchy, primary object names, pillar positions, booth position, gate-opening width, and primary X ranges documented in `docs/superpowers/specs/2026-08-05-campus-gate-phase2-design.md`.
- Use metric metres at scale 1.0.
- Use 0.08 m bevels for stone structures, 0.05 m for roof elements, and 0.03 m for small props/details.
- Use the exact palette values `#F1DBB8`, `#E4C985`, `#5576AF`, `#6B8CC7`, `#A7D8F0`, and `#A96B35`; create no image textures.
- Keep all primary modules independent and add details as independently named mesh objects under `Gate_Root` or the appropriate primary module.
- Create no vegetation, flowers, roads, pavement, ground platform, lights, text objects, final logo artwork, interior, animation, or GLB.
- Generate only `blend/Campus_Gate_Phase2.blend` and three Phase 2 PNG previews under `exports/style_benchmark/`.
- Keep the evaluated asset between 8,000 and 15,000 triangles, excluding preview cameras.
- Do not modify or stage unrelated untracked teaching-building, benchmark, or asset-library files.

---

### Task 1: Refine, color, validate, and preview the Phase 2 campus gate

**Files:**

- Create: `virtual-campus-source/scripts/refine_campus_gate_phase2.py`
- Create: `virtual-campus-source/scripts/verify_campus_gate_phase2.py`
- Create at runtime: `virtual-campus-source/blend/Campus_Gate_Phase2.blend`
- Create at runtime: `virtual-campus-source/exports/style_benchmark/campus_gate_phase2_front.png`
- Create at runtime: `virtual-campus-source/exports/style_benchmark/campus_gate_phase2_45deg.png`
- Create at runtime: `virtual-campus-source/exports/style_benchmark/campus_gate_phase2_top.png`

**Interfaces:**

- `refine_campus_gate_phase2.py` consumes `blend/Campus_Gate_Phase1.blend`, opens it explicitly, refines it deterministically, saves `blend/Campus_Gate_Phase2.blend`, and renders the three exact preview paths.
- Preserve all Phase 1 primary objects. Add exact detail-object names: `Gate_Pillar_Stone_Courses`, `Gate_Sign_Frame`, `Gate_Sign_Panel`, `Gate_Logo_Placeholder`, `Gate_Roof_Tile_Layers`, `Gate_Booth_Glass`, `Gate_Metal_Details`, and `Gate_Wood_Sign_Details`.
- `verify_campus_gate_phase2.py` is read-only, accepts the already-open Phase 2 scene, and prints a JSON result prefixed with `CAMPUS_GATE_PHASE2_VERIFIED`.

- [ ] **Step 1: Write the failing Blender verifier first**

Create `verify_campus_gate_phase2.py` before the refinement script. It must require:

```python
REQUIRED_PHASE2_DETAILS = {
    "Gate_Pillar_Stone_Courses",
    "Gate_Sign_Frame",
    "Gate_Sign_Panel",
    "Gate_Logo_Placeholder",
    "Gate_Roof_Tile_Layers",
    "Gate_Booth_Glass",
    "Gate_Metal_Details",
    "Gate_Wood_Sign_Details",
}

EXPECTED_X_RANGES = {
    "Left_Pillar": (-5.0, -4.0),
    "Gate_Name_Board": (-4.0, 0.6),
    "Gate_Folding_Barrier": (0.6, 2.0),
    "Right_Pillar": (2.0, 3.0),
    "Gate_Security_Booth": (3.0, 5.0),
}
```

The verifier must check the original hierarchy and independent primary mesh data; exact overall bounds; exact primary X ranges; combined booth/roof bounds of 2 m x 2 m x 3 m; material hex colors and roughness; required detail objects; designated bevel widths; material-color Workbench rendering; three current non-empty previews; no light, text, vegetation, flower, road, ground, or GLB output; and 8,000-15,000 evaluated triangles.

- [ ] **Step 2: Run the verifier against Phase 1 to establish RED**

Run from `virtual-campus-source`:

```powershell
& 'F:\Blender\blender.exe' --background blend/Campus_Gate_Phase1.blend --python scripts/verify_campus_gate_phase2.py --python-exit-code 1
```

Expected: non-zero exit because Phase 2 materials and required detail objects do not exist.

- [ ] **Step 3: Implement the minimal deterministic refinement script**

Implement these focused helpers and keep their responsibilities separate:

```python
def open_phase1_scene() -> None: ...
def create_stylized_material(name: str, hex_color: str, roughness: float) -> bpy.types.Material: ...
def set_bevel_width(obj: bpy.types.Object, width: float) -> None: ...
def create_detail_object(name: str, vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]], parent: bpy.types.Object, material: bpy.types.Material, bevel_width: float) -> bpy.types.Object: ...
def refine_pillars_and_sign() -> None: ...
def refine_booth_and_roof() -> None: ...
def refine_barrier_and_props() -> None: ...
def configure_material_preview() -> None: ...
def render_previews() -> None: ...
def save_phase2() -> None: ...
```

Use repeated shallow bands for the stone courses and roof tiles. Use a recessed slab plus frame for the sign, a blank round medallion for the logo placeholder, separate cyan inset panes for booth glass, rounded cylinders or low-sided capsules for cartoon gate bars, and simple beveled wooden boards for the sign placeholder. Clamp all new geometry inside the locked Phase 1 envelope.

- [ ] **Step 4: Generate the Phase 2 blend and previews**

Run from `virtual-campus-source`:

```powershell
& 'F:\Blender\blender.exe' --background --python scripts/refine_campus_gate_phase2.py --python-exit-code 1
```

Expected: `Campus_Gate_Phase2.blend` plus front, 45-degree, and top PNG files exist and are non-empty; no GLB is created.

- [ ] **Step 5: Run the verifier to establish GREEN**

```powershell
& 'F:\Blender\blender.exe' --background blend/Campus_Gate_Phase2.blend --python scripts/verify_campus_gate_phase2.py --python-exit-code 1
```

Expected: output begins with `CAMPUS_GATE_PHASE2_VERIFIED` and reports exact locked dimensions, required materials/details, no excluded content, three preview paths, and a triangle count within budget.

- [ ] **Step 6: Run the full Python test suite from the correct import root**

```powershell
Set-Location virtual-campus-source
python -m unittest discover -s tests -v
```

Expected: 85 tests pass with zero failures and zero errors.

- [ ] **Step 7: Inspect all three previews and refine only Phase 2 styling defects**

Confirm that the front view clearly reads as a warm stone monument wall, blank recessed sign, blue-gray rounded barrier, and cute beige/blue booth; the 45-degree view clearly shows roof tile layers, glazing depth, and rounded bevels; the top view confirms the original linear footprint. Correct only color, softness, layering, or readability defects, then repeat Steps 5 and 6.

- [ ] **Step 8: Commit only source and documentation**

```powershell
git add docs/superpowers/specs/2026-08-05-campus-gate-phase2-design.md docs/superpowers/plans/2026-08-05-campus-gate-phase2.md virtual-campus-source/scripts/refine_campus_gate_phase2.py virtual-campus-source/scripts/verify_campus_gate_phase2.py
git commit -m "feat: stylize campus gate phase2"
```

Do not stage generated `.blend` or `.png` files, or any unrelated untracked file.

