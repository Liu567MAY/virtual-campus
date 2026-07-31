# Task 6 report: verify GLB loading in Three.js

## 范围与中断现场

Task 6 从 `f51b36b232bd99622303cb5545d3637eb1e22d3c` 开始。本次接手时，
工作树中已有上一位实现者留下的未提交 Task 6 代码；审计后保留了符合 brief
的实现，没有重置、删除或覆盖既有任务改动，也没有修改进度 ledger。

本任务的跟踪文件为：

- `.gitignore`
- `frontend/package.json`
- `frontend/public/models/.gitkeep`
- `frontend/scripts/sync-generated-model.mjs`
- `frontend/src/three/models/index.ts`
- `frontend/src/three/models/loadCampusModel.ts`
- `frontend/src/three/scene/createScene.ts`
- `frontend/src/App.vue`
- `frontend/tests/generatedAsset.test.ts`
- `virtual-campus-source/README.md`
- `.superpowers/sdd/task-6-report.md`

没有修改路由或无关组件，没有增加或升级依赖。

## TDD RED / GREEN 证据

接手的是中断现场，原实现者的初始 RED 控制台输出没有保留。本次通过基线对象
审计确认，基线提交中既不存在
`frontend/tests/generatedAsset.test.ts`，也不存在
`frontend/src/three/models/loadCampusModel.ts`：

```text
git cat-file -e f51b36b...:frontend/src/three/models/loadCampusModel.ts
module_at_baseline_exit=128
git cat-file -e f51b36b...:frontend/tests/generatedAsset.test.ts
test_at_baseline_exit=128
```

当前测试以生产模块为直接导入目标，并使用实际忽略的 GLB 与
`GLTFLoader.parse`。因此，在测试已创建而生产模块尚不存在的 RED 阶段，直接
导入会以模块不存在失败；由于本次必须保留中断现场，未删除正确实现来人为重演
该历史状态。

当前 GREEN 命令与原始摘要：

```powershell
Push-Location frontend
npm.cmd test
Pop-Location
```

```text
✔ 源 GLB 完整且可由实际 GLTFLoader 解析并通过校园模型验收
✔ 同步后的浏览器 GLB 与源文件逐字节一致
tests 2
pass 2
fail 0
```

测试覆盖源文件存在且非空、GLB magic/version/声明长度、实际
`GLTFLoader` 解析、精确节点/网格名称集合、材质槽与唯一材质、Y-up、非倒置
关系、世界包围盒尺寸，以及 public 模型逐字节同步。

## Python 与 Blender 5.2 验证

普通 Python 完整测试：

```powershell
Push-Location virtual-campus-source
python -m unittest discover -s tests -v
Pop-Location
```

原始摘要：

```text
Ran 46 tests in 0.067s
OK
```

Blender 版本：

```text
Blender 5.2.0 LTS
hash fbe6228777e7
```

重新生成场景：

```powershell
& 'F:\Blender\blender.exe' --background --python 'virtual-campus-source\scripts\create_test_scene.py'
```

原始摘要：

```text
Info: Saved as "test_scene.blend"
BLENDER_TEST_SCENE_OK
Blender quit
```

重新导出四个 GLB：

```powershell
& 'F:\Blender\blender.exe' --background 'virtual-campus-source\blend\test_scene.blend' --python 'virtual-campus-source\scripts\export_test_scene.py'
```

原始摘要：

```text
GLB_TEST_EXPORT_OK
Blender quit
```

生成物：

| 文件 | 字节数 |
| --- | ---: |
| `virtual-campus-source/blend/test_scene.blend` | 99467 |
| `virtual-campus-source/exports/test_scene.glb` | 8248 |
| `virtual-campus-source/exports/terrain.glb` | 4440 |
| `virtual-campus-source/exports/teaching_building.glb` | 2748 |
| `virtual-campus-source/exports/road.glb` | 1732 |

## 前端同步、Three.js 验收与构建

严格按 brief 顺序运行：

```powershell
Push-Location frontend
npm.cmd run assets:sync
npm.cmd test
npm.cmd run build
Pop-Location
```

`assets:sync` 原始摘要：

```text
MODEL_SYNC_OK
源文件：E:\project\virtual-campus\.worktrees\codex-blender-asset-pipeline\virtual-campus-source\exports\test_scene.glb
浏览器文件：E:\project\virtual-campus\.worktrees\codex-blender-asset-pipeline\frontend\public\models\test_scene.glb
```

Node 测试原始摘要：

```text
tests 2
pass 2
fail 0
duration_ms 403.0744
```

生产构建原始摘要：

```text
vite v5.4.21 building for production...
✓ 38 modules transformed.
dist/index.html                     0.42 kB
dist/assets/index-BLAVGjS-.css      0.51 kB
dist/assets/UserPanel-Ds0mSTU_.js   0.24 kB
dist/assets/index-BclqVoYZ.js     644.00 kB
✓ built in 2.99s
```

构建成功；Vite 同时给出现有主包超过 500 kB 的非阻塞 chunk 大小提示。本任务
未引入代码分割或其他架构改造。

生产解析得到的模型指标：

```json
{
  "nodeCount": 6,
  "meshCount": 6,
  "materialCount": 5,
  "materialSlotCount": 6,
  "meshNames": [
    "geo_campus_base",
    "geo_campus_base_grass",
    "geo_campus_base_water",
    "geo_teaching_building_body",
    "geo_west_to_library",
    "roof_teaching_building"
  ],
  "size": [120, 25.80000000447035, 100],
  "center": [0, 12.699999999254942, 0],
  "bounds": {
    "min": [-60, -0.20000000298023224, -50],
    "max": [60, 25.600000001490116, 50]
  }
}
```

`frontend/dist/models/test_scene.glb` 存在，容器检查为：

```text
source: bytes=8248, version=2, declared=8248
dist: bytes=8248, version=2, declared=8248
DIST_MODEL_INTEGRITY_OK byte_equal=true
```

源、public、dist 三份 GLB 的 SHA-256 均为：

```text
F017FD651C290BD91E6DCAB2D291E7460E523020431FB9ADC4ED9498F998EAA6
```

## 浏览器状态

开发服务器按指定命令启动成功：

```powershell
npm.cmd run dev -- --host 127.0.0.1 --port 4173
```

Vite 输出：

```text
VITE v5.4.21 ready in 445 ms
Local: http://127.0.0.1:4173/
```

根代理已在 `http://127.0.0.1:4173/` 完成独立浏览器验收，记录的真实证据为：

- `#model-status[data-state="loaded"]`；
- 节点数 `6`、网格数 `6`；
- 尺寸 `120 × 25.8 × 100`；
- `/models/test_scene.glb` 返回 HTTP `200`、`Content-Type:
  model/gltf-binary`，道路面序修复前的响应大小为 `8248` 字节；
- 浏览器控制台 warnings/errors：无；
- 截图：
  `E:/project/virtual-campus/.worktrees/codex-blender-asset-pipeline/.superpowers/sdd/task6-browser.png`。

道路面序修复后已重新生成和同步 GLB；新的 `test_scene.glb` 仍为 `8248`
字节，SHA-256 已更新为上文记录的
`F017FD651C290BD91E6DCAB2D291E7460E523020431FB9ADC4ED9498F998EAA6`。
按最终审查分工，本修复波次未再次运行 Browser，新 GLB 由根代理复验。

本次启动的 Vite 服务已通过精确监听 PID `29472` 识别并终止，未广泛终止
其他 Node 进程；4173 端口随后不再监听。

## 自审与版本控制

逐条自审结果：

- 同步脚本检查非空、`glTF` magic、版本 2、声明长度，创建目标目录，逐字节
  复制并复核；缺少源文件时给出先运行 Blender 生成/导出的中文错误。
- `loadCampusModel.ts` 使用 Three.js `0.160.1` 已有依赖和
  `GLTFLoader.js`，没有归一化或缩放模型；实现了 brief 的全部接口。
- 验证语义覆盖 6 个后代节点、6 个网格、精确名称、所有材质、6 个材质槽、
  5 个唯一材质、Y-up、有限非空包围盒、尺寸容差和地基/屋顶非倒置关系。
- `createScene.ts` 保留原渲染器、背景、灯光、循环、resize 和清理所有权；
  成功前保留占位世界，成功后替换、构图并回调，失败时保留占位世界；提前清理
  时会处置迟到模型；清理会处置模型几何与材质。
- `App.vue` 保持全屏 canvas，只增加紧凑中文状态元素和 brief 指定的
  `data-*` 运行时证据。
- README 为中文，记录 Python/Blender/GLB/Three.js 完整操作链、实际 Blender
  路径、坐标尺度、参数化流程、忽略政策、故障排查和明确排除范围。
- 未增加 NPC、玩家、碰撞、AI、动画、多人、压缩或复杂材质等范围外功能。

`git diff --check` 没有输出。以下生成物均由 `git check-ignore -v` 确认忽略：

```text
virtual-campus-source/blend/test_scene.blend
virtual-campus-source/exports/test_scene.glb
virtual-campus-source/exports/terrain.glb
virtual-campus-source/exports/teaching_building.glb
virtual-campus-source/exports/road.glb
frontend/public/models/test_scene.glb
frontend/node_modules
frontend/dist
```

提交信息按 brief 使用：

```text
test: verify GLB loading in Three.js
```

Git 提交 SHA 无法自包含于决定该 SHA 的同一报告文件；最终 SHA 在提交完成后
由执行结果和任务返回值记录。

## 已知关注点

1. 根代理已完成道路面序修复前导出的独立浏览器验收；面序修复后的新 GLB
   已重新生成并同步，按最终审查分工由根代理复验。
2. 中断现场未保留原实现者的初始 RED 控制台输出；基线缺失生产模块的 Git
   证据与当前 GREEN 结果均已记录，但未通过删除正确实现来重演历史 RED。

## 独立审查修复：语义校验失败时释放资源

独立审查发现，`GLTFLoader` 已成功创建 root 后，如果
`validateTestCampusModel(root)` 抛出语义校验错误，原来的
`parseTestCampusGlb()` 和 `loadTestCampusModel()` 会直接拒绝，已创建的几何体
和材质没有被释放。

### TDD RED

先修改 `frontend/tests/generatedAsset.test.ts`，使用真实
`test_scene.glb`，只把 GLB JSON 中的 `geo_campus_base` 等长替换为
`bad_campus_mesh`。该文件仍能被实际 `GLTFLoader` 完整解析并创建 6 个几何体
和 5 个唯一材质，但会在精确网格名称语义校验处失败。测试临时记录真实
`BufferGeometry.dispose()` 与 `Material.dispose()` 调用，并在 `finally` 中恢复
原型方法。

首次 RED 运行中，`parse` 路径按预期以 `0 !== 6` 失败；`loadAsync` 路径先暴露
Node 环境没有浏览器 `ProgressEvent`。只在测试中加入最小
`ProgressEvent` 适配后，重新运行：

```powershell
Push-Location frontend
npm.cmd test
Pop-Location
```

得到目标 RED：

```text
✔ 源 GLB 完整且可由实际 GLTFLoader 解析并通过校园模型验收
✖ parse 语义校验失败时释放已创建的几何体和材质
✖ load 语义校验失败时释放已创建的几何体和材质
✔ 同步后的浏览器 GLB 与源文件逐字节一致
tests 4
pass 2
fail 2

parse: AssertionError: 0 !== 6
load:  AssertionError: 0 !== 6
```

两条失败均发生在语义校验错误已经被正确重新抛出之后，唯一失败原因是几何体
释放次数为 0，证明测试命中了 reviewer 指出的资源泄漏。

### 最小修复与 GREEN

`loadCampusModel.ts` 增加内部 `createCampusModelResult(root)`：它构造并验证
报告；若验证抛错，则先调用已有 `disposeCampusModel(root)`，再原样重新抛出。
`parseTestCampusGlb()` 与 `loadTestCampusModel()` 共用该路径，没有增加新的
公共 API。

GREEN 命令仍为：

```powershell
Push-Location frontend
npm.cmd test
Pop-Location
```

原始摘要：

```text
✔ 源 GLB 完整且可由实际 GLTFLoader 解析并通过校园模型验收
✔ parse 语义校验失败时释放已创建的几何体和材质
✔ load 语义校验失败时释放已创建的几何体和材质
✔ 同步后的浏览器 GLB 与源文件逐字节一致
tests 4
pass 4
fail 0
duration_ms 191.9999
```

两个新增聚焦测试分别证明 `parse` 与 `loadAsync` 在语义校验失败时释放 6 个
几何体和 5 个唯一材质，并继续向调用方抛出原语义错误。

### Promise 分支与生命周期自审

`createScene.ts` 原来使用 `.then(...).catch(...)`，所以
`frameCampus()` 或 `onModelLoaded()` 的异常也会落入加载失败分支并调用
`onModelError()`。现改为 `.then(success, rejection)`：只有
`loadTestCampusModel()` 的拒绝会调用 `onModelError()`；成功分支中的编程错误
不再被错误标记为模型加载失败。

新增的真实 GLB 聚焦测试覆盖 reviewer 要求的资源生命周期失败路径。为测试
`createScene()` 的 renderer、RAF、canvas resize 与 WebGL 清理，需要构造完整
DOM/WebGL renderer 模拟，复杂度明显超过本次 Promise 分支修复，因此没有引入
该类模拟框架或测试专用生产接口。

### 修复后构建与自审

```powershell
Push-Location frontend
npm.cmd run build
Pop-Location
```

原始摘要：

```text
vite v5.4.21 building for production...
✓ 38 modules transformed.
dist/assets/index-Bu_Jk2IQ.js  644.05 kB
✓ built in 2.06s
```

`vue-tsc --noEmit` 与 Vite 构建成功；仍只有既有的 500 kB chunk 非阻塞提示。
同步脚本未修改，因此本修复没有重复运行 `assets:sync`。按要求没有修改进度
ledger，也没有再次运行 Browser。
