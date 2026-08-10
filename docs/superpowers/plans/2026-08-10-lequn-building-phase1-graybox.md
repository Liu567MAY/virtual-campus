# 乐群楼 Phase 1 灰盒 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 基于已确认的二层乐群楼设计图，生成可在 Blender 中审阅的独立灰盒文件与五个构图检查图。

**Architecture:** 一个 Blender Python 生成脚本负责从空场景创建命名明确的模块化灰盒；一个独立 Blender Python 验证脚本只读检查尺寸、二层结构、正面对称、入口、屋顶和禁止项。生成器不依赖旧乐群楼文件，不生成 GLB。

**Tech Stack:** Blender 5.x、`bpy`、Python 标准库。

## Global Constraints

- 唯一外观参考是已确认的《乐群楼 3D 设计图》。
- 坐标单位为米；Z 向上；正门位于前侧 `-Y`。
- 外包尺度为 8.0m (X) × 5.0m (Y) × 5.25m (Z)，二层。
- 不创建侧翼、温室、玻璃房、附属建筑、景观、最终材质、灯光或 GLB。
- 输出仅为 `virtual-campus-source/blend/Lequn_Building_Phase1.blend` 和五张 PNG 审阅图。
- 三角面目标为 2,000–6,000；对象使用 `Lequn_` 前缀，保留独立模块。

---

### Task 1: 先建立可失败的 Blender 灰盒验收

**Files:**
- Create: `virtual-campus-source/scripts/verify_lequn_building_phase1.py`
- Test artifact: `virtual-campus-source/blend/Lequn_Building_Phase1.blend`

**Interfaces:**
- Consumes: `Lequn_Building_Phase1.blend`。
- Produces: 命令行退出码；`0` 表示灰盒满足锁定规格，`1` 表示输出清晰的首个违规项。

- [ ] **Step 1: 写出失败的验收断言**

  在验证脚本中实现 `require(condition: bool, message: str)`，并在 `bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)` 后断言以下可观察规则：

  ```python
  required = {
      "Lequn_MainBody", "Lequn_Entrance_Block", "Lequn_Roof_Main",
      "Lequn_Roof_Entrance", "Lequn_Window_Placeholder",
      "Lequn_Door_Placeholder", "Lequn_Stairs", "Lequn_Foundation",
      "Lequn_Ground_Base",
  }
  require(required.issubset(set(bpy.data.objects.keys())), "missing lequn phase1 modules")
  require(not any(token in obj.name.lower() for obj in bpy.data.objects
                  for token in ("wing", "conservatory", "greenhouse", "tree", "bush", "lamp")),
          "forbidden extra structure found")
  ```

  同一脚本还须检查：主体建筑包络 X 约为 8.0m、Y 约为 5.0m、Z 约为 5.25m（各允许 0.15m），正面窗占位为上下各四扇且 X 轴镜像，门占位中心 X=0 且位于 `-Y`，以及网格总三角面位于 2,000–6,000。

- [ ] **Step 2: 运行 RED 验证**

  运行：

  ```powershell
  & 'F:\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python virtual-campus-source/scripts/verify_lequn_building_phase1.py
  ```

  预期：退出码 `1`，原因是尚未存在 `Lequn_Building_Phase1.blend` 或缺少必须模块。

- [ ] **Step 3: 提交验收脚本**

  ```powershell
  git add virtual-campus-source/scripts/verify_lequn_building_phase1.py
  git commit -m "test: define lequn phase1 graybox acceptance"
  ```

### Task 2: 生成符合图纸的二层紧凑灰盒

**Files:**
- Create: `virtual-campus-source/scripts/create_lequn_building_phase1.py`
- Create: `virtual-campus-source/blend/Lequn_Building_Phase1.blend`（不提交）

**Interfaces:**
- Consumes: 锁定值 `WIDTH=8.0`、`DEPTH=5.0`、`HEIGHT=5.25`、`FRONT_Y=-DEPTH/2`。
- Produces: Task 1 所需九个根模块与窗、门的子对象。

- [ ] **Step 1: 写最小生成器结构**

  生成器使用以下创建边界，避免任何旧版三层、侧翼或温室结构：

  ```python
  WIDTH, DEPTH, HEIGHT = 8.0, 5.0, 5.25
  FLOOR_HEIGHT = 2.25
  FRONT_Y = -DEPTH / 2
  WINDOW_X = (-2.6, -1.2, 1.2, 2.6)
  WINDOW_Z = (1.35, 3.55)

  def add_box(name, location, dimensions, bevel=0.0):
      bpy.ops.mesh.primitive_cube_add(location=location)
      obj = bpy.context.object
      obj.name = name
      obj.dimensions = dimensions
      bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
      if bevel:
          modifier = obj.modifiers.new("soft_edges", "BEVEL")
          modifier.width, modifier.segments = bevel, 1
      return obj
  ```

  清空场景后，创建 `Lequn_MainBody`、`Lequn_Foundation`、`Lequn_Ground_Base`。主体必须是紧凑矩形，不能追加任何横向或后侧体量。

- [ ] **Step 2: 实现立面、门廊和灰盒屋顶**

  使用四个 `WINDOW_X` 和两个 `WINDOW_Z` 在前侧生成八个可读的矩形窗占位；为 `-x` 和 `+x` 按相同深度位置布置侧面窗，并在后侧布置均匀节奏的占位窗。

  门廊由居中的 `Lequn_Entrance_Block`、`Lequn_Door_Placeholder`、两个简化支撑、三角山花和 `Lequn_Stairs` 组成。创建有轻微出檐与厚度的 `Lequn_Roof_Main`，再创建尺寸更小、位于门廊上方的 `Lequn_Roof_Entrance`。仅表示屋脊、坡面与屋顶相交关系，不创建瓦片。

- [ ] **Step 3: 保存 Blend 并生成五个审阅图**

  在生成器中分别放置正视、右前 45°、左侧、后视、顶视相机；渲染到：

  ```text
  virtual-campus-source/exports/style_benchmark/lequn_phase1_front.png
  virtual-campus-source/exports/style_benchmark/lequn_phase1_45deg.png
  virtual-campus-source/exports/style_benchmark/lequn_phase1_side.png
  virtual-campus-source/exports/style_benchmark/lequn_phase1_rear.png
  virtual-campus-source/exports/style_benchmark/lequn_phase1_top.png
  ```

  然后执行 `bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)`。相机和中性预览灯只用于审阅，不属于资产模块。

- [ ] **Step 4: 运行 GREEN 验证**

  运行：

  ```powershell
  & 'F:\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python virtual-campus-source/scripts/create_lequn_building_phase1.py
  & 'F:\Blender\blender.exe' --background --python-exit-code 1 --python virtual-campus-source/scripts/verify_lequn_building_phase1.py
  ```

  预期：两条命令均退出 `0`，Blend 存在，五个 PNG 均存在，验证器输出尺寸、楼层、窗对称性、入口、禁止项和三角面统计。

- [ ] **Step 5: 视觉核对与提交**

  逐张查看五个 PNG，确认图纸中的二层紧凑轮廓、居中门廊和前后侧屋顶关系。仅提交生成器，不提交 `.blend`、PNG 或 GLB：

  ```powershell
  git add virtual-campus-source/scripts/create_lequn_building_phase1.py
  git commit -m "feat: create lequn building phase1 graybox"
  ```

### Task 3: 最终独立验收与交付

**Files:**
- Verify: `virtual-campus-source/blend/Lequn_Building_Phase1.blend`
- Verify: 五个 `virtual-campus-source/exports/style_benchmark/lequn_phase1_*.png`

**Interfaces:**
- Consumes: Task 1 验证器与 Task 2 生成器。
- Produces: 可供用户打开检查的 Blend 文件；不产生 GLB。

- [ ] **Step 1: 在新 Blender 进程复跑完整链路**

  ```powershell
  & 'F:\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python virtual-campus-source/scripts/create_lequn_building_phase1.py
  & 'F:\Blender\blender.exe' --background --python-exit-code 1 --python virtual-campus-source/scripts/verify_lequn_building_phase1.py
  ```

  预期：两个退出码均为 `0`。

- [ ] **Step 2: 检查生成物边界**

  确认输出目录不存在 `Lequn_Building_Phase1.glb`，且场景没有 `Wing`、`Conservatory`、`Greenhouse`、`Tree`、`Bush` 或 `Lamp` 名称的资产模块。

- [ ] **Step 3: 提交审阅报告（可选文档）**

  如需保留审阅记录，创建 `docs/superpowers/reports/2026-08-10-lequn-building-phase1-report.md`，只记录实际验证命令、尺寸、三角面和审阅图路径；不记录旧版设计。
