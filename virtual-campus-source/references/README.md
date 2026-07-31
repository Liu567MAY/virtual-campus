# 仙林校区灰盒布局配置

`xianlin_greybox.json` 是仙林校区灰盒布局的唯一数据来源。当前文件是空模板：不得从模板、示意图或记忆中猜测坐标；只有完成卫星地图人工标定后，才能填写位置、尺寸、旋转和颜色等数据。

## 坐标与单位

- 本地坐标系中，X 轴向东为正，Y 轴向上为正，Z 轴向北为负。
- 一个 Three.js 单位等于一米。
- 坐标数组格式为 `[x, y, z]`。
- 尺寸数组格式为 `[width, height, length]`，依次对应 X、Y、Z。
- `rotation` 表示绕 Y 轴的角度，单位为度；未人工标定前必须保持 `null`。
- 资产对象名只能使用小写 `snake_case`。

## 人工标定约定

- 稳定原点定义为南门车行/人行入口线与校园边界的交点中心；人工标定时将它记录为 `[0, 0, 0]`。这是坐标约定，不是空模板中的实测校园位置。
- 基准地面为 `Y=0`。在未来未明确引入坡度规则前，地形顶面、建筑底部、道路表面和校门底部都使用该高度。水体仅在后续生成器确有渲染需要时才可使用很小的正向偏移；空模板不得添加水体数值坐标。
- 使用正北朝上的卫星地图，并先完成一条经核验的地图距离测量（单位为米）。在人工标定记录中保存该距离的像素长度和米长度，计算 `pixels_per_metre`；在写入任何位置前必须记录地图来源与该比例。相对原点换算图像增量时，`x = east_pixel_delta / pixels_per_metre`，`z = -north_pixel_delta / pixels_per_metre`。
- `size` 始终是旋转前的局部 `[width, height, length]`：宽度沿局部 X，长度沿局部 Z。它不是世界坐标轴对齐的包围盒。
- `rotation` 是物体中心绕 Y 轴的角度，`0` 表示局部宽度沿东西向（全局 X）、局部长度沿南北向（全局 Z）。正角遵循 Three.js 右手定则；在正北朝上的俯视图中，局部 `+X` 从东向逆时针转向北（`-Z`）。未人工标定前该字段保持 `null`。它只描述轮廓朝向，灰盒 schema 不建模入口朝向。

## 顶层区段与录入字段

配置顶层固定包含六个区段：

- `campus_boundary`：校园边界。录入 `name` 和 `points`；`points` 是按边界顺序排列的坐标数组，每一项均为 `[x, y, z]`。
- `terrain`：校园基础地形。录入 `name`、`position`、`size` 和 `color`；其中位置为 `[x, y, z]`，尺寸为 `[width, height, length]`，颜色为 RGBA 数组。
- `water`：水体集合。每个水体录入 `name`、`points` 和 `color`；`points` 为水面轮廓的 `[x, y, z]` 坐标数组，`color` 为 RGBA 数组。
- `roads`：道路网络，包含 `nodes` 与 `segments`。每个节点录入 `name`、`position`；每个路段录入 `name`、`from`、`to`、`width` 和 `road_type`。`from` 与 `to` 引用节点名称，`road_type` 使用 `vehicle_road` 或 `pedestrian_path`。
- `buildings`：建筑集合。每个建筑录入 `name`、`type`、`position`、`size`、`rotation` 和 `importance`。
- `gates`：校门集合。每个校门录入 `name`、`position`、`rotation` 和 `type`；首版 `type` 使用 `campus_gate_marker`。

未知的单个数值、数组值或颜色应使用 `null`；尚未录入的对象集合使用空数组。不要用 `TODO` 或注释代替位置数据，文件必须保持严格 JSON。

## 灰盒优先级

`importance` 字段仅属于建筑记录，分为：

- `p0`：首版最优先落位的地标建筑，包括图书馆、敬业楼、乐群楼、食堂和宿舍。
- `p1`：首版需要按卫星图完成相对位置、轮廓和走向标定的其余教学楼、主路和步行路。
- `p2`：行政楼、创新中心、体育配套等后续按需补齐的非教学建筑。

在项目计划中，`p0`、`p1`、`p2` 也可以用作校门和水体的排期语言（例如北门、南门、西门和松山湖优先完成），但不得为水体或校门条目添加未定义的 `importance` 字段。

卫星图片仅用于人工标定参考；不得嵌入 GLB 或前端资产。该模板不包含生成资产、Blender 依赖、GLB 输出或任何虚构的位置数据。
