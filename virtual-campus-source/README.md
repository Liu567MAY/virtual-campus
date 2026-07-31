# 虚拟校园参数化资产流水线

本目录用于用普通 Python 参数描述校园地形、道路和建筑，再由 Blender 5.2 生成场景并导出 GLB，最后交给前端 Three.js 加载。当前测试场景是流水线验收资产，不包含游戏运行时系统。

## 目录结构

```text
virtual-campus-source/
├─ scripts/
│  ├─ asset_types.py            # 不依赖 Blender 的资产数据类型
│  ├─ terrain_generator.py      # 地形、水面和草地参数
│  ├─ road_generator.py         # 道路网络参数
│  ├─ building_generator.py     # 建筑参数
│  ├─ blender_helpers.py        # 参数化几何到 Blender 场景的转换
│  ├─ create_test_scene.py      # 生成测试场景和 .blend
│  ├─ export_glb.py             # GLB 导出与容器校验
│  └─ export_test_scene.py      # 导出测试场景及三个分类 GLB
├─ tests/                       # 46 个普通 Python 单元测试
├─ blend/                       # Blender 生成物，仅保留 .gitkeep
└─ exports/                     # GLB 生成物，仅保留 .gitkeep
```

## 环境要求

- Python 3.10 或更高版本。普通单元测试不需要 `bpy`。
- Blender 5.2 LTS，本文命令使用实际路径 `F:\Blender\blender.exe`。
- 前端需要与 `frontend/package-lock.json` 兼容的 Node.js 和 npm。

以下命令均在仓库根目录的 PowerShell 中运行。

## 测试、生成与导出

先运行不依赖 Blender 的 46 个 Python 测试：

```powershell
Push-Location virtual-campus-source
python -m unittest discover -s tests -v
Pop-Location
```

通过 Blender 生成测试场景：

```powershell
& 'F:\Blender\blender.exe' --background --python 'virtual-campus-source\scripts\create_test_scene.py'
```

成功时会输出 `BLENDER_TEST_SCENE_OK`，并生成：

```text
virtual-campus-source/blend/test_scene.blend
```

打开该场景并导出 GLB：

```powershell
& 'F:\Blender\blender.exe' --background 'virtual-campus-source\blend\test_scene.blend' --python 'virtual-campus-source\scripts\export_test_scene.py'
```

成功时会输出 `GLB_TEST_EXPORT_OK`，并生成四个文件：

```text
virtual-campus-source/exports/test_scene.glb
virtual-campus-source/exports/terrain.glb
virtual-campus-source/exports/teaching_building.glb
virtual-campus-source/exports/road.glb
```

## 接入 Three.js

安装锁定的前端依赖，然后同步模型、运行实际 `GLTFLoader` 验收并构建：

```powershell
Push-Location frontend
npm.cmd ci
npm.cmd run assets:sync
npm.cmd test
npm.cmd run build
Pop-Location
```

`assets:sync` 会校验源 GLB 的 magic、容器版本和声明长度，将其逐字节复制到 `frontend/public/models/test_scene.glb`，并输出 `MODEL_SYNC_OK`。构建后同一模型位于 `frontend/dist/models/test_scene.glb`。

本地查看：

```powershell
Push-Location frontend
npm.cmd run dev -- --host 127.0.0.1 --port 4173
Pop-Location
```

浏览器打开 `http://127.0.0.1:4173/`。页面状态应从“正在加载校园测试场景…”变为“校园测试场景已加载”，并显示约 `120 × 25.8 × 100 m`、6 个节点和 6 个网格。

## 坐标、尺度与参数化工作流

参数代码使用便于校园设计的 Y-up 坐标：X/Z 表示地面平面，Y 表示高度；Blender 场景内部使用 Z-up，导出器以 `export_yup=True` 转换为 Web 端 Y-up。场景采用公制，`1` 个单位约等于 `1` 米。前端保留原始尺度，不会自动归一化或缩放。

修改资产时，应调整 `TerrainConfig`、`RoadNetwork`/`RoadNode`/`RoadSegment` 或 `generate_building()` 的参数，而不是手工修改生成的二进制文件。推荐顺序为：

1. 修改参数化 Python 定义。
2. 运行 46 个普通 Python 测试。
3. 用 Blender 重新生成 `test_scene.blend`。
4. 用 Blender 重新导出四个 GLB。
5. 运行 `assets:sync`、Three.js 测试和生产构建。
6. 在浏览器核对加载状态、尺度、方向和画面。

## 生成物与版本控制

`blend/*.blend`、`exports/*.glb`、`frontend/public/models/*.glb`、`frontend/dist/` 和 `frontend/node_modules/` 都是可重建生成物，已被 Git 忽略，不应提交。目录中的 `.gitkeep` 用于保留空目录。应提交参数、生成/导出脚本、测试和文档，让任意开发者可以从源参数复现二进制资产。

## 故障排查

- **找不到 Blender 路径**：确认 `F:\Blender\blender.exe` 存在；若本机安装位置不同，替换命令中的可执行文件绝对路径，并确认版本为 Blender 5.2。
- **普通 Python 报缺少 `bpy`**：不要直接用系统 Python 运行 `create_test_scene.py` 或 `export_test_scene.py`；`bpy` 由 Blender 自带 Python 提供，应使用上面的 Blender 命令。普通 `tests/` 不需要 `bpy`。
- **缺少源 GLB**：先依次运行 Blender 场景生成和 GLB 导出。`assets:sync` 会给出中文提示，不会复制空文件。
- **模型请求返回 404**：先在 `frontend` 目录运行 `npm.cmd run assets:sync`，确认 `public/models/test_scene.glb` 存在，再重启 Vite；请求路径应为 `/models/test_scene.glb`。
- **Three.js 解析失败**：重新运行 Blender 导出和 `npm.cmd test`。检查 GLB 是否非空、magic 是否为 `glTF`、容器版本是否为 2、声明长度是否等于文件长度。
- **尺度或方向错误**：确认 Blender 场景为公制且 `scale_length=1.0`，导出仍使用 `export_yup=True`，前端没有对模型根节点缩放。测试场景应约为 `120 × 25.8 × 100 m`，校园地基上表面接近 `Y=0`，教学楼屋顶位于其上方。

NPC、玩家系统、碰撞、AI、动画和多人同步明确不属于本资产流水线范围。
