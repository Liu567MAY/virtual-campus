# 校园建筑目录与体验反馈接口契约

- 日期：2026-10-19；用户授权继续开发并由后端会话决定实现细节，不运行测试。
- 接续工程：主项目 `backend/virtualCampus`，Java 17 / Spring Boot / MyBatis-Plus，包根 `com.virtualcampus`。
- 基础契约：[账号与认证](backend-user-auth.md)。本阶段沿用 MySQL、HttpSession、HttpOnly Cookie 和 CSRF。
- 状态：四个接口及反馈迁移已实现，Maven 跳过测试的编译打包成功；未进行 HTTP / 数据库联调或执行数据库迁移。历史日期 spec 保留。

## 1. 范围与代码分层

本阶段增加建筑目录查询、单个建筑查询、体验反馈提交和本人反馈记录查询。建筑 ID 与实际校园前端一致，反馈真实保存到已有业务数据库。

建筑采用随应用发布的只读 JSON 目录，控制器调用 `BuildingCatalogService`；服务启动时读取并校验目录，返回不可变 DTO。当前不需要建筑管理后台或另一套建筑数据库。反馈按 Controller → 输入校验 → Service → MyBatis Mapper → MySQL 分层，响应 DTO 不暴露数据库实体或所属用户 ID。

原始体验反馈需求包含评分、最喜欢的功能、希望增加的功能和使用建议。本轮将这些信息保留为独立字段，确定评分为 1–5 分、文字选填、允许只评分。支持用户多次提交；没有编辑、删除、公开反馈列表或管理接口。

## 2. 共用请求规则

四个接口均要求已登录会话，沿用 `JSESSIONID`。GET 不需要 CSRF；POST 必须携带与当前会话匹配的 CSRF 请求头，且使用 `Content-Type: application/json`。首次登录或会话变化后重新调用 `GET /api/auth/csrf`，细节见账号契约。

响应格式统一为 `{ "code": "OK", "message": "...", "data": ... }`。前端按 `code` 和 HTTP 状态处理，不依赖提示文案。数据库 BIGINT ID 一律输出字符串，时间为 UTC ISO 8601。

| 方法与路径 | 成功状态 | data |
| --- | --- | --- |
| `GET /api/buildings` | 200 | `{layoutVersion, items: Building[]}` |
| `GET /api/buildings/{id}` | 200 | `{layoutVersion, building: Building}` |
| `POST /api/feedback` | 201 | `Feedback` |
| `GET /api/feedback/me?limit=20&beforeId=123` | 200 | `{items: Feedback[], hasMore, nextBeforeId}` |

## 3. 建筑目录

### 数据来源与边界

唯一场景来源为实际整合前端的 `frontend/src/three/layout/campusLayout.ts`，完整位置为 `E:/project/virtual-campus/.worktrees/codex-campus-alpha-integration/frontend/src/three/layout/campusLayout.ts`。目录快照版本为 `macro-2026-10-12-canteen-1918`，对应 `BUILDINGS` 中的 26 个实例；体育场、球场、广场等独立场地暂不混入 buildings。

后端资源为 `backend/virtualCampus/src/main/resources/catalog/buildings.json`。保留场景原有 ID、名称、分区和根坐标。`scenePosition` 是 Three.js 场景米，+X 朝东、−Z 朝北，**不是实地经纬度，也不是门口或导航落点**。前端继续使用自身道路图和入口数据导航；不要直接传送到建筑根坐标。

`category` 是为界面检索整理的产品分类，根据场景名称归类，不代表院校官方用途认定。当前没有可核实的官方建筑简介和配图，`description` 返回 `null`，`images` 返回 `[]`；前端应处理无简介、无图片状态，不显示虚构内容。模型仍由前端现有资源管理，本 API 不提供猜测的模型 URL。

### 字段

| 字段 | 类型 | 约定 |
| --- | --- | --- |
| `id` | string | 与场景实例 ID 完全相同，大小写敏感 |
| `name` | string | 当前场景显示名 |
| `category` | string | `academic/library/administration/residence/sports/dining/service` |
| `region` | string | `south/east/west/north`，即南/东/西/北区 |
| `scenePosition` | `{x: number, z: number}` | 场景实例根坐标 |
| `description` | string 或 null | 当前全部为 null |
| `images` | string[] | 当前全部为 []，将来仅放有来源的图片地址 |

分类中文标签依次为“教学与学术、图书馆、行政、住宿、体育、餐饮、服务与活动”。列表无分页、无过滤参数，固定按场景源文件顺序返回全部 26 条。前端可在内存按名称、分类和分区筛选。

详情示例：

```http
GET /api/buildings/JingYeBuilding
Cookie: JSESSIONID=...
```

```json
{
  "code": "OK",
  "message": "成功",
  "data": {
    "layoutVersion": "macro-2026-10-12-canteen-1918",
    "building": {
      "id": "JingYeBuilding",
      "name": "敬业楼",
      "category": "academic",
      "region": "east",
      "scenePosition": {"x": 190, "z": -313},
      "description": null,
      "images": []
    }
  }
}
```

建筑 ID 不存在返回 404 `BUILDING_NOT_FOUND`。目录文件缺失、重复 ID 或必要字段无效时应用启动失败，不返回部分坏数据。未来场景调整时同步更新目录及 `layoutVersion`；前端发现版本不同仍可按共同 ID 显示名称，但应使用自身场景的位置与导航。

## 4. 体验反馈

### 提交

```http
POST /api/feedback
Content-Type: application/json
Cookie: JSESSIONID=...
X-CSRF-TOKEN: ...

{
  "score": 4,
  "favoriteFeature": "校园漫游",
  "desiredFeature": "增加新生报到路线",
  "suggestion": "希望建筑介绍更详细"
}
```

| 字段 | 规则 |
| --- | --- |
| `score` | 必填 JSON 整数 1–5；字符串、浮点数和 null 均不接受 |
| `favoriteFeature` | 选填字符串或 null，去首尾 Unicode 空白后最多 200 个码点 |
| `desiredFeature` | 选填字符串或 null，去首尾 Unicode 空白后最多 1000 个码点 |
| `suggestion` | 选填字符串或 null，去首尾 Unicode 空白后最多 2000 个码点 |

文字缺失、null 或全空白均规范为数据库 NULL；拒绝不配对的 Unicode 代理项。请求体必须是 JSON 对象，拒绝未知字段、重复 JSON 键和尾随 JSON。不接收客户端 `userId`、`id` 或 `createdAt`。文字按普通文本保存和展示，前端不得直接作为 HTML 渲染。

201 响应示例：

```json
{
  "code": "OK",
  "message": "反馈已提交",
  "data": {
    "id": "123",
    "score": 4,
    "favoriteFeature": "校园漫游",
    "desiredFeature": "增加新生报到路线",
    "suggestion": "希望建筑介绍更详细",
    "createdAt": "2026-10-19T15:00:00Z"
  }
}
```

提交从服务端会话获取 user ID，在事务中写入并读取实际保存的记录。没有幂等请求键；同一 POST 重复发送会产生新的记录。前端提交期间禁用重复操作，网络结果未知时先刷新本人记录，不自动无条件重放 POST。

### 本人记录与游标

首次调用 `GET /api/feedback/me`，默认最多 20 条。`limit` 可设 1–50；`beforeId` 可省略，存在时须为不超过 Java signed long 上限的正十进制整数，无符号和前导零。`limit` 采用同样的严格整数文本规则。空字符串、重复查询参数、未知参数或越界值返回 400。

查询条件始终包括服务端当前用户 ID，按 ID 降序，使用 `id < beforeId` 获取更早的记录。新提交不会推动已有页的游标；ID 只作为翻页位置，不能用于跨用户查询。分页不计算总数。

```json
{
  "code": "OK",
  "message": "成功",
  "data": {
    "items": [
      {"id":"123","score":4,"favoriteFeature":null,"desiredFeature":null,"suggestion":null,"createdAt":"2026-10-19T15:00:00Z"}
    ],
    "hasMore": true,
    "nextBeforeId": "123"
  }
}
```

此例对应 `limit=1` 且仍有更早记录。下一页请求 `?limit=1&beforeId=123`。无更多记录时 `hasMore=false`、`nextBeforeId=null`；无记录时 `items=[]`。记录仅本人可见，返回值不含学号、昵称或 `userId`。

## 5. 数据库映射与迁移

现有 `users` 字段与账号迁移 `2026-10-19-001` 保持不变；新表定义于 `database/migration/2026-10-19-002-create-feedback.sql`。

| MySQL 列 | Java / JSON | 约束 |
| --- | --- | --- |
| `id BIGINT` | Long / string | 自增主键 |
| `user_id BIGINT` | Long / 不返回 | 非空，外键到 users.id，删除限制 RESTRICT |
| `score TINYINT` | Integer / number | 非空，CHECK 1–5 |
| `favorite_feature VARCHAR(200)` | String / favoriteFeature | 可空 |
| `desired_feature VARCHAR(1000)` | String / desiredFeature | 可空 |
| `suggestion VARCHAR(2000)` | String / suggestion | 可空 |
| `created_at DATETIME(3)` | LocalDateTime / createdAt | UTC，会话下默认 CURRENT_TIMESTAMP(3) |

InnoDB / utf8mb4，与 users 使用相同 signed BIGINT ID 类型。索引 `(user_id, id)` 支持本人记录翻页。SQL 参数绑定，无客户端动态 SQL 排序或拼接。数据库外键避免保存到不存在的账号；插入失败不会伪造成功响应。

空 schema 使用最新 `database/init.sql` 一次创建 users 和 feedback，记录已包含 001、002。已有 users 的 schema 只执行 002；已有表不得重建或覆盖。Compose 已有数据卷不会重跑 init.sql，需要按 [数据库说明](../../../database/README.md) 迁移。应用仍不自动执行 SQL，也未在真实数据库上执行本次迁移。

## 6. 错误与配置

| HTTP | code | 条件 |
| --- | --- | --- |
| 400 | VALIDATION_ERROR | 反馈请求体、文字或查询参数非法；data.fieldErrors 给出字段提示 |
| 401 | UNAUTHORIZED | 无有效登录会话 |
| 403 | CSRF_INVALID | 写请求缺少或使用错误 CSRF；在未登录校验之前发生 |
| 404 | BUILDING_NOT_FOUND | 已登录但建筑 ID 不存在 |
| 415 | UNSUPPORTED_MEDIA_TYPE | POST 不是 application/json |
| 500 | INTERNAL_ERROR | 未预期错误，如 schema 尚未迁移；不暴露 SQL 和原始异常 |
| 503 | SERVICE_UNAVAILABLE | 数据库连接或暂时故障 |

配置沿用当前 JDBC、UTC、严格 SQL 模式、Cookie、CORS 和环境变量，不增加 Redis、外部存储或新依赖。缺少 feedback 表时需执行相应迁移；建筑目录来自本地资源，不依赖新增数据库表。

## 7. 接入与后续依赖

前端可复用现有用户会话和 CSRF 客户端接入上述四个接口。建筑详情按场景 ID 获取；反馈只有收到 201 才显示提交成功，401 引导重新登录，403 重新获取 CSRF 后由用户决定再次提交。

AI 服务目前只提供健康接口，Spring Boot 尚没有可依赖的聊天请求、响应或流式契约。AI 学长问答留待 FastAPI 接口就绪后另立阶段 spec 接入。建筑官方介绍、照片和开放时间也需有可追溯资料后补充。

## 8. 交付与验收标准

预期验收：26 个建筑的标识与当前场景一致；未知 ID 正确报错；合法反馈持久化；非法评分和文字拒绝；用户只能翻页查看本人记录；退出后不能访问；CSRF、数据库异常和响应格式遵守账号契约。以上是后续联调标准，不代表已经运行并通过。

- 本轮遵照用户要求，不编写或运行测试，不进行 HTTP / 数据库联调。
- 编译打包：`mvn -o -B -Dmaven.test.skip=true package`，27 个 Java 源文件编译成功，Maven 输出 `BUILD SUCCESS`；测试资源、测试源码编译和测试执行均跳过。
- 产物：`backend/virtualCampus/target/virtual-campus-backend-0.0.1-SNAPSHOT.jar`。数据库迁移与服务部署尚未执行。
- 其他会话的前端、AI、模型和历史 spec 修改保留。
