# 南京工业职业技术大学仙林校区校园灰盒生成计划

## 目标与边界

本计划用于生成南京工业职业技术大学仙林校区的第一版低模灰盒校园，验证玩家能否依照真实校园布局进行探索。该阶段只验证空间关系、尺度、道路连通性和主要区域可识别性，不追求最终美术效果。

场景使用本地米制坐标系，`1` 个 Three.js 单位等于 `1` 米：

- `X` 轴向东为正。
- `Y` 轴向上为正。
- `Z` 轴向北为负。

卫星图和用户提供的手绘地图仅用于人工标定；它们不会进入 `.blend`、`campus.glb` 或前端发布资源。

## 1. 数据流设计

```text
卫星地图、手绘地图与建筑标注
        ↓  人工辨识边界、道路、湖泊和建筑轮廓
xianlin_greybox.json
        ↓  纯 Python 配置解析与资产图元生成
Python 生成器
        ↓  bpy 适配层转换为 Blender 对象
Blender 场景（campus_greybox.blend）
        ↓  GLB 导出器
campus.glb
        ↓  GLTFLoader
Three.js 灰盒预览
```

各步骤职责如下：

| 步骤 | 职责 | 产物 |
| --- | --- | --- |
| 地图参考 | 作为人工校准底图，识别校园边界、松山湖、道路与建筑相对位置 | 标定依据，不进入发布资源 |
| 人工标定 | 将图像上的轮廓映射为米制坐标、尺寸和旋转角度 | 可审核的配置数据 |
| `xianlin_greybox.json` | 保存唯一的校园布局事实来源，避免在 Blender 中手工调整布局 | JSON 配置文件 |
| Python 生成器 | 验证配置并生成地形、道路、湖泊和建筑图元 | 资产描述数据 |
| Blender 适配层 | 将图元转换为 Z-up Blender 场景对象、简单纯色材质和对象元数据 | `campus_greybox.blend` |
| GLB 导出器 | 以米制与 glTF Y-up 导出场景或指定资产 | `campus.glb` |
| Three.js | 通过 `GLTFLoader` 加载、检查节点/网格/边界盒并显示灰盒场景 | 浏览器验收页面 |

## 2. JSON 数据规范

布局配置文件固定为：

```text
virtual-campus-source/references/xianlin_greybox.json
```

顶层结构由以下六类数据组成：

```json
{
  "campus_boundary": {
    "name": "xianlin_campus_boundary",
    "points": [[0, 0, 0]]
  },
  "terrain": {
    "name": "campus_base",
    "position": [0, 0, 0],
    "size": [1000, 1, 800],
    "color": [0.34, 0.62, 0.31, 1.0]
  },
  "water": [{
    "name": "songshan_lake",
    "points": [[0, 0.02, 0]],
    "color": [0.22, 0.53, 0.78, 1.0]
  }],
  "roads": {
    "nodes": [],
    "segments": []
  },
  "buildings": [],
  "gates": []
}
```

示例中的数值仅说明数据形状，不代表最终测量值。所有名称均采用小写 `snake_case`；位置和尺寸的单位均为米。

### `campus_boundary`

- `name`：校区边界名称。
- `points`：按边界顺序记录的地面多边形顶点，格式为 `[x, y, z]`。

### `terrain`

- `name`：地形对象名称，首版固定为 `campus_base`。
- `position`：地形中心位置。
- `size`：`[width, height, length]`，对应 `X/Y/Z`。
- `color`：RGBA 浮点颜色。

### `water`

- `name`：水体名称，首版松山湖使用 `songshan_lake`。
- `points`：水面外轮廓；所有点位于同一近地高度。
- `color`：RGBA 浮点颜色。

### `roads`

- `nodes`：道路节点，包含 `name` 与 `position`，用于保证路网连接关系可验证。
- `segments`：道路段，包含 `name`、`from`、`to`、`width` 和 `road_type`。
- `road_type`：首版限定 `vehicle_road`、`pedestrian_path` 两类；两类均依据卫星图中可见的校内道路完整标定。

### `buildings`

每个建筑使用统一字段：

| 字段 | 格式 | 说明 |
| --- | --- | --- |
| `name` | string | 唯一的小写 `snake_case` 建筑名称 |
| `type` | string | 功能类别：`library`、`teaching_building`、`dormitory`、`canteen`、`sports_field` 或 `generic_building` |
| `archetype` | string | 可复用灰盒形体：`jingye_building`、`lequn_building`、`dormitory_block`、`canteen_block`、`sports_field` 或 `teacher_canteen_marker` |
| `floors` | non-negative integer | 已确认层数；体育场可为 `0`，贴地教师食堂标记可为 `0` 或 `1` |
| `position` | `[x, y, z]` | 建筑底部中心点，`y` 必须为 `0` |
| `size` | `[width, height, length]` | 建筑的 `X/Y/Z` 米制尺寸 |
| `rotation` | number | 绕 `Y` 轴的朝向角度，单位为度 |
| `importance` | string | `p0`、`p1` 或 `p2` |
| `color` | `[red, green, blue, alpha]` | RGBA 浮点颜色 |

`type` 始终表达功能而不是形体：图书馆使用 `library`，并使用 `jingye_building` archetype；`jingye_building` 不是功能类型。敬业楼和其余教学楼使用 `teaching_building` 类型及 `jingye_building` archetype，乐群楼使用 `teaching_building` 类型及 `lequn_building` archetype。全部教学楼确认 5 层、20 m；宿舍确认 6 层、19.8 m；北食堂确认 3 层、12 m；中央食堂确认 2 层、8 m。食堂与宿舍仍是可替换灰盒占位，后续可以在不改变功能类别的前提下单独设计。

### `gates`

- `name`：`north_gate`、`south_gate` 或 `west_gate`。
- `position`：校门中心点。
- `rotation`：入口朝向角度。
- `type`：首版使用 `campus_gate_marker`，只表达入口位置和通行方向。

### 建筑优先级

| 优先级 | 资产 | 首版处理方式 |
| --- | --- | --- |
| P0 | 图书馆、敬业楼、乐群楼、食堂、宿舍、北/南/西校门、松山湖 | 必须落位；图书馆、敬业楼、乐群楼使用命名灰盒，食堂和宿舍使用可替换占位灰盒 |
| P1 | 其余全部教学楼、全部可见校内主路与步行路 | 必须按卫星图的相对位置、道路走向与轮廓落位；教学楼复用敬业楼母体变体 |
| P1 | 旧体育场、新体育场 | Alpha 导航地标，必须保持可辨识的位置和轮廓 |
| P2 | 行政楼、创新中心及其他非教学建筑 | 预留配置位置，后续按需要补齐 |

## 3. 第一版生成范围

Alpha 灰盒只生成：

- 校园整体地形与校区边界内的基础地面。
- 卫星图中可见的全部校内主路和步行路。
- 松山湖水面及其可辨识的外轮廓。
- 北门、南门、西门的入口标记与连接道路。
- P0 主要建筑灰盒，以及按真实相对位置布置的 P1 教学楼灰盒。

首版明确不生成：

- 室内空间、可进入房间与门窗细节。
- 高精度建筑结构、屋顶细节和真实招牌。
- 贴图、复杂材质、植被、雕塑、路灯和其他装饰物。
- NPC、动画、玩家控制器、碰撞、AI 与多人同步。

## 4. 生成流程

1. 依据卫星图、手绘地图和已标注的图书馆/敬业楼/乐群楼位置，填写或修订 `xianlin_greybox.json`。
2. 配置加载器验证名称、米制尺寸、道路节点引用、建筑类型和优先级。
3. 地形生成器读取 `terrain`、`campus_boundary`、`water` 与 `roads`，生成适合 Blender 适配层的地形、湖泊和道路图元。
4. 建筑生成器将每个 `buildings` 条目转换为参数化 `BuildingPrimitive`：

   ```text
   building 配置
           ↓
   generate_building(name, width, length, height, position, color, roof_type)
           ↓
   BuildingPrimitive（主体、屋顶、材质、变换）
           ↓
   Blender object
           ↓
   campus.glb
   ```

5. Blender 适配层将 Three.js Y-up 图元转换为 Blender Z-up 对象，统一设置米制单位和简单纯色材质，保存 `campus_greybox.blend`。
6. 导出器以 GLB 格式导出 `campus.glb`，保留对象名称，并在导出时完成 Blender Z-up 至 glTF/Three.js Y-up 的转换。
7. 前端加载 `campus.glb`，输出节点数量、网格数量和整体 `BoundingBox`，用于验收布局、方向与尺度。

## 5. 验收标准

### 地图正确性

- 玩家出生点可以选择北门、南门或西门之一，并沿道路进入校园。
- 车辆主路和步行路组成连通路网；从任一校门可到达教学区、操场与松山湖周边。
- 松山湖位于真实校园布局的中心区域，岸线轮廓与卫星图的主要形态一致。
- 图书馆、敬业楼、乐群楼位于已确认的湖东侧对应区域；全部教学楼与卫星图中的相对位置、方向和大致占地一致。

### 技术正确性

- `xianlin_greybox.json` 可由纯 Python 校验与解析，不依赖 `bpy`。
- Blender 可从配置生成 `campus_greybox.blend`，无丢失对象、无无效网格、无反向法线警告。
- `campus.glb` 存在、非空、容器头有效，并可被 Three.js `GLTFLoader` 正常加载。
- 前端读取到对象名称与简单材质，模型没有倒置；导出后的地面仍接近 `Y=0`。
- 全场景保持 `1 单位 = 1 米`，且前端不对模型根节点做额外缩放。

### 体验目标

- 玩家可以在浏览器中漫游校园灰盒，感知三个校门、主道路、松山湖、操场和教学区之间的空间关系。
- 玩家可以识别图书馆、敬业楼、乐群楼及主要教学区域。
- 道路、建筑空地和校门入口为后续玩家移动、NPC、交互点、装饰物和精细资产预留稳定的位置与名称。

## 后续实施前提

实现开始前，应先完成一次人工标定复核：确认卫星图比例、校区边界转折点、湖泊轮廓、全部道路中心线和每栋教学楼的平面轮廓。对于当前卫星图中不清晰的建筑高度，首版可采用合理的教学楼默认高度，并将其保留为配置参数，待实景照片或补充资料到位后再更新。
