# 乐群楼 Phase 1 灰盒 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 从已确认的二维设计图生成一座比例、屋顶、后侧温室和对称门窗均可审批的乐群楼三层灰盒，并保存四视图预览。

**Architecture:** 复用现有教学楼 Phase 1 的 Blender Python 组织方式，但只创建 `Lequn_Building_Asset` 中的可交付几何。建筑前方固定为 `-Y`（朝松山湖），后方为 `+Y`；温室居中连接在后侧。相机、灯光和预览地面放入独立的 `Lequn_Building_Preview_Rig`，不属于资产集合。

**Tech Stack:** Blender 5.2 LTS、`bpy`、Python 标准库、现有 Blender Python 几何辅助模式。

## Global Constraints

- 锁定整体尺寸约 26m × 12m × 15m，三层。
- 建筑前方为 `-Y`，正门朝松山湖；温室位于 `+Y` 后侧居中。
- 左右侧翼、屋顶、门窗节奏均对称；左右翼楼屋顶分别命名。
- 只做 Phase 1 灰盒：不做最终材质、蓝瓦细节、最终玻璃、植被装饰、文字、灯光资产或 GLB。
- 对象使用 `Lequn_` PascalCase 名称；单位使用米制；Phase 1 模型控制在 3,000–8,000 三角面。
- 最终只保存 `.blend` 与四张审批预览；预览相机/灯光不能放入资产集合。

---

## File structure

- Create: `virtual-campus-source/scripts/create_lequn_building_phase1.py` — 生成、保存和渲染乐群楼灰盒。
- Create: `virtual-campus-source/scripts/verify_lequn_building_phase1.py` — 只读验证对象、尺寸、方向、对称关系、温室位置和复杂度。
- Create: `virtual-campus-source/blend/Lequn_Building_Phase1.blend` — 忽略 Git 的 Blender 交付物。
- Create: `virtual-campus-source/exports/style_benchmark/lequn_phase1_front.png`
- Create: `virtual-campus-source/exports/style_benchmark/lequn_phase1_45deg.png`
- Create: `virtual-campus-source/exports/style_benchmark/lequn_phase1_left.png`
- Create: `virtual-campus-source/exports/style_benchmark/lequn_phase1_top.png`

### Task 1: 建立乐群楼可验证灰盒生成器

**Files:**

- Create: `virtual-campus-source/scripts/create_lequn_building_phase1.py`
- Create: `virtual-campus-source/scripts/verify_lequn_building_phase1.py`

**Interfaces:**

- Consumes: Blender `bpy`、`mathutils.Vector`，无外部资源。
- Produces: `build_phase_one() -> dict[str, bpy.types.Object]`；对象集合 `Lequn_Building_Asset` 和根对象 `Lequn_Root`。
- Required objects: `Lequn_MainBody`, `Lequn_Entrance_Block`, `Lequn_LeftWing`, `Lequn_RightWing`, `Lequn_Roof_Main`, `Lequn_Roof_LeftWing`, `Lequn_Roof_RightWing`, `Lequn_Window_Placeholder`, `Lequn_Door_Placeholder`, `Lequn_Conservatory_Block`, `Lequn_Ground_Base`, `Lequn_Shrub_Placeholder`。

- [ ] **Step 1: 写入会失败的 Blender 验收器**

在 `verify_lequn_building_phase1.py` 定义对象集合、对象名、单位、尺寸和关系约束：

```python
required = {
    "Lequn_Root", "Lequn_MainBody", "Lequn_Entrance_Block",
    "Lequn_LeftWing", "Lequn_RightWing", "Lequn_Roof_Main",
    "Lequn_Roof_LeftWing", "Lequn_Roof_RightWing",
    "Lequn_Window_Placeholder", "Lequn_Door_Placeholder",
    "Lequn_Conservatory_Block", "Lequn_Ground_Base",
    "Lequn_Shrub_Placeholder",
}
```

验收器必须拒绝：非米制单位、对象缺失、主楼不为三层比例、入口不在 `-Y`、温室不在 `+Y`、两翼与两翼屋顶不对称、窗门占位未成对、资产集合含相机或灯光、三角面不在 3,000–8,000。

- [ ] **Step 2: 验证 RED**

运行：

```powershell
& 'F:\Blender\blender.exe' --background --python-exit-code 1 --python scripts/verify_lequn_building_phase1.py
```

预期：因 `Lequn_Building_Asset` 尚不存在而以非零状态失败。

- [ ] **Step 3: 生成最小完整灰盒**

在 `create_lequn_building_phase1.py` 实现以下几何规则：

```python
FRONT_Y = -6.0
MAIN_REAR_Y = 3.0
MAIN_SIZE = (16.0, 8.0, 11.2)
WING_SIZE = (5.0, 8.0, 7.4)
CONSERVATORY_SIZE = (6.0, 3.0, 8.0)
CONSERVATORY_CENTER_Y = 4.5
TOTAL_BOUNDS = (-13.0, -6.0, 0.0, 13.0, 6.0, 15.0)
```

- 主楼居中；左右翼楼分别置于 X 负/正侧、同尺寸；入口块居中并外挑至 `Y < FRONT_Y`。
- 主屋顶在主楼上方达到约 15m；两个侧翼屋顶分别置于对应翼楼上方，低于主屋顶。
- 温室以简单坡顶体量连接到主楼后方；主楼中心位于 `Y = -1.0`，其后边界为 `Y = 3.0`，温室中心位于 `Y = 4.5`，整体仍保持在 12m 总深度内。
- 用合并的矩形窗、门几何占位形成三层对称节奏；正面保留中心大门，左右翼保持相同侧门/窗数。
- 为每个资产对象增加 0.02–0.05m 倒角和轻度平滑；所有对象直接父级为 `Lequn_Root`。
- 创建仅供比例的地台、低灌木条；它们不添加花朵、瓦片、真实玻璃或装饰道具。

- [ ] **Step 4: 保存、渲染四个审批视图**

在 `Lequn_Building_Preview_Rig` 创建四个正交相机和预览灯光，并依次渲染：

```python
PREVIEWS = {
    "front": "lequn_phase1_front.png",
    "45deg": "lequn_phase1_45deg.png",
    "left": "lequn_phase1_left.png",
    "top": "lequn_phase1_top.png",
}
```

将 `.blend` 保存为 `blend/Lequn_Building_Phase1.blend`。只保存 Blend，不调用 GLB 导出器。

- [ ] **Step 5: 验证 GREEN**

运行：

```powershell
& 'F:\Blender\blender.exe' --background --python-exit-code 1 --python scripts/create_lequn_building_phase1.py
& 'F:\Blender\blender.exe' --background blend/Lequn_Building_Phase1.blend --python-exit-code 1 --python scripts/verify_lequn_building_phase1.py
```

预期：生成器输出 `LEQUN_BUILDING_PHASE1_CREATED`；验证器输出尺寸、三层关系、温室后置、对称关系、三角面数和四张存在的预览图。

- [ ] **Step 6: 视觉验收与提交**

顺序检查四张预览图：正视确认入口和对称、45 度确认左右翼和后温室、左视确认高度层级、顶视确认温室位于后侧。通过后只提交两个 Python 脚本：

```powershell
git add virtual-campus-source/scripts/create_lequn_building_phase1.py virtual-campus-source/scripts/verify_lequn_building_phase1.py
git commit -m "feat: create lequn building phase1 graybox"
```

### Task 2: 进行独立复审与用户审批交付

**Files:**

- Verify: `virtual-campus-source/blend/Lequn_Building_Phase1.blend`
- Verify: 四张 `virtual-campus-source/exports/style_benchmark/lequn_phase1_*.png`

**Interfaces:**

- Consumes: Task 1 生成的 Blend 和验证器。
- Produces: 用户可审批的四视图以及明确的 Phase 2 等待点。

- [ ] **Step 1: 独立代码与结构审查**

检查脚本是否严格不调用 `bpy.ops.export_scene.gltf`，并确认预览相机与灯光仅属于 `Lequn_Building_Preview_Rig`。检查资产集合中不存在最终材质命名、植物细节、文字或 GLB 输出逻辑。

- [ ] **Step 2: 再次运行验收器**

运行：

```powershell
& 'F:\Blender\blender.exe' --background blend/Lequn_Building_Phase1.blend --python-exit-code 1 --python scripts/verify_lequn_building_phase1.py
```

预期：进程退出码为 0，且输出中明确报告 `front_direction=-Y`、`conservatory=rear_centered`、`floors=3` 和 `triangles`。

- [ ] **Step 3: 用户审批暂停点**

展示四张预览图与 Blend 文件路径，只报告 Phase 1 已验证的灰盒信息；明确等待用户批准后，才可进入蓝色屋顶、米色墙面、窗框、温室玻璃和环境装饰等 Phase 2 工作。
