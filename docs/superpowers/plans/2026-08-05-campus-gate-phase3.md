# Campus Gate Phase 3 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add final identity, materials, entrance environment, presentation lighting, and a validated modular GLB to the approved Phase 2 campus gate without changing its locked structure.

**Architecture:** A Blender finalizer opens the Phase 2 `.blend`, records and preserves a geometry signature for every locked primary gate object, then adds separate identity and environment meshes under `Gate_Root`. Presentation lights/cameras live outside the asset collection; selected asset meshes alone are exported as GLB. A separate read-only verifier validates the source scene, rendered previews, GLB container/content, triangle budget, and locked geometry contract.

**Tech Stack:** Blender 5.2 Python (`bpy`), Blender Eevee, Python standard library, glTF/GLB exporter, Git.

## Global Constraints

- Preserve the exact Phase 2 primary gate envelope X=-5..5 m, Y=-1..1 m, Z=0..5 m and every locked primary mesh, transform, modifier, parent, object name, module range, pillar position, booth position, roof structure, sign-panel position, and 1.4 m opening.
- Open `blend/Campus_Gate_Phase2.blend`; never overwrite Phase 1 or Phase 2.
- Use metric metres at scale 1.0.
- Use `#F1DBB8` sandstone at roughness 0.75-0.85, `#5576AF` roof, `#A7D8F0` stylized transparent glass, and a blue school-name material.
- Use the exact Chinese strings `南京工业职业技术大学`, `教学楼`, `图书馆`, and `食堂`; convert them to mesh before save/export.
- Use `C:\Windows\Fonts\STXINGKA.TTF`, falling back in order to `STKAITI.TTF`, `simkai.ttf`, and `msyh.ttc`; fail if no Chinese-capable font exists.
- Keep new identity and environment categories as independent named objects under `Gate_Root`.
- Keep presentation cameras and lights outside `CampusGate_Asset`; exclude cameras, lights, animations, and font objects from the GLB.
- Generate exactly one Phase 3 `.blend`, one `Campus_Gate_Module.glb`, and two Phase 3 PNG previews.
- Keep evaluated and exported geometry between 10,000 and 18,000 triangles.
- Do not modify or stage unrelated untracked teaching-building, benchmark, or asset-library files.

---

### Task 1: Finalize and export the Phase 3 campus entrance

**Files:**

- Create: `virtual-campus-source/scripts/finalize_campus_gate_phase3.py`
- Create: `virtual-campus-source/scripts/verify_campus_gate_phase3.py`
- Create at runtime: `virtual-campus-source/blend/Campus_Gate_Phase3.blend`
- Create at runtime: `virtual-campus-source/exports/Campus_Gate_Module.glb`
- Create at runtime: `virtual-campus-source/exports/style_benchmark/campus_gate_phase3_front.png`
- Create at runtime: `virtual-campus-source/exports/style_benchmark/campus_gate_phase3_45deg.png`

**Interfaces:**

- `finalize_campus_gate_phase3.py` opens Phase 2 explicitly, records a locked-object geometry signature, creates final materials and the thirteen exact required objects, verifies the locked signature is unchanged, renders two previews, saves Phase 3, and exports selected asset meshes to the GLB.
- `verify_campus_gate_phase3.py` is read-only, accepts an already-open Phase 3 scene, validates all scene/asset requirements and the GLB, and prints JSON prefixed by `CAMPUS_GATE_PHASE3_VERIFIED`.
- Required functions in the finalizer:

```python
def open_phase2_scene() -> None: ...
def locked_gate_signature() -> dict[str, object]: ...
def create_final_materials() -> dict[str, bpy.types.Material]: ...
def create_text_mesh(name: str, text: str, center: tuple[float, float, float], max_width: float, max_height: float, material: bpy.types.Material) -> bpy.types.Object: ...
def finish_gate_identity(materials: dict[str, bpy.types.Material]) -> list[bpy.types.Object]: ...
def finish_booth(materials: dict[str, bpy.types.Material]) -> bpy.types.Object: ...
def create_entrance_environment(materials: dict[str, bpy.types.Material]) -> list[bpy.types.Object]: ...
def configure_presentation() -> None: ...
def render_previews() -> None: ...
def export_asset_glb() -> dict[str, object]: ...
```

- [ ] **Step 1: Write the failing Phase 3 verifier first**

Create `verify_campus_gate_phase3.py` before the finalizer. It must require the thirteen named Phase 3 objects, exact Chinese mesh-text metadata, locked primary object geometry signatures and X ranges, metric units, material colors/roughness/alpha, 12 m x 6.5 m environment footprint, two lamp-post components, four bollard components, organic bush/flower geometry, two current previews, Eevee presentation lights outside the asset collection, and a 10,000-18,000 triangle budget.

It must parse the GLB header/JSON and require:

```python
assert glb_json["asset"]["version"] == "2.0"
assert "cameras" not in glb_json
assert "KHR_lights_punctual" not in glb_json.get("extensionsUsed", [])
assert all(node.get("name") for node in glb_json["nodes"])
assert "Gate_School_Name_Text" in exported_node_names
assert "Gate_Direction_Text" in exported_node_names
```

It must reject any `FONT` object, animation, camera/light inside `CampusGate_Asset` or the GLB, missing material, out-of-budget mesh, or invalid/empty GLB. Presentation cameras and lights are allowed only in `CampusGate_Presentation` or the existing preview-rig collection.

- [ ] **Step 2: Establish RED against Phase 2**

Run from `virtual-campus-source`:

```powershell
& 'F:\Blender\blender.exe' --background blend/Campus_Gate_Phase2.blend --python scripts/verify_campus_gate_phase3.py --python-exit-code 1
```

Expected: non-zero exit because Phase 3 identity/environment objects, previews, and GLB do not exist.

- [ ] **Step 3: Implement the minimal finalizer**

Open Phase 2, record the locked signature, and add only the specified Phase 3 meshes. Use low-sided custom radial/lobed geometry for bushes and flowers, thin repeated strips for brick joints, and category-level combined meshes to protect the triangle budget. Convert text curves to meshes immediately, store each exact source string in a custom property such as `obj["display_text"]`, and reduce curve resolution before conversion.

Use a separate `CampusGate_Presentation` collection for warm Sun/Area lights. Configure Eevee, warm world color, soft shadows, and two cameras. Before save/export, assert the locked signature still matches and remove unused datablocks.

- [ ] **Step 4: Generate Phase 3, previews, and GLB**

```powershell
& 'F:\Blender\blender.exe' --background --python scripts/finalize_campus_gate_phase3.py --python-exit-code 1
```

Expected: Phase 3 `.blend`, two non-empty PNGs, and `Campus_Gate_Module.glb` are created. The finalizer reports locked signature equality, triangle count, GLB node/mesh/material counts, and output paths.

- [ ] **Step 5: Establish GREEN with the read-only verifier**

```powershell
& 'F:\Blender\blender.exe' --background blend/Campus_Gate_Phase3.blend --python scripts/verify_campus_gate_phase3.py --python-exit-code 1
```

Expected: `CAMPUS_GATE_PHASE3_VERIFIED` reports exact locked gate bounds/ranges, readable identity meshes, required environment components, two previews, valid GLB content, no exported cameras/lights/fonts/animations, and 10,000-18,000 triangles.

- [ ] **Step 6: Run all Python tests from the correct import root**

```powershell
Set-Location virtual-campus-source
python -m unittest discover -s tests -v
```

Expected: 85 tests pass with zero failures and zero errors.

- [ ] **Step 7: Inspect front and 45-degree previews**

Verify that the school name and circular emblem dominate the front view, booth glass reads as translucent with a soft interior shadow, the brick/road transition is clear, bushes and flowers are rounded rather than primitive spheres, lamps/bollards frame the road without blocking the sign, and the 45-degree view reads as a finished warm campus entrance. Fix only concrete visual defects, then rerun Steps 5 and 6.

- [ ] **Step 8: Commit only Phase 3 source and documentation**

```powershell
git add docs/superpowers/specs/2026-08-05-campus-gate-phase3-design.md docs/superpowers/plans/2026-08-05-campus-gate-phase3.md virtual-campus-source/scripts/finalize_campus_gate_phase3.py virtual-campus-source/scripts/verify_campus_gate_phase3.py
git commit -m "feat: finalize campus gate phase3"
```

Do not stage generated `.blend`, `.glb`, `.png`, or unrelated untracked files.
