# 用户注册、登录与个人资料：后端设计

- 日期：2026-10-03
- 状态：待用户审阅；本轮仅编写 spec，未实施代码、依赖、配置、SQL 或联调
- 实施位置：主项目 `backend/virtualCampus`，包根 `com.virtualcampus`
- 数据契约来源：[同日数据库 spec](./database-user-auth.md)。接口契约供前端会话读取；本文中的技术默认须经用户认可后才实施。

## 1. 已确认需求与依赖

已确认的业务要求：注册账号真实写入数据库，之后可重新登录；学号是唯一登录账号，原样完整匹配 `^27[0-9]{8}$`；注册必填学号、密码、昵称，密码只存标准单向哈希；专业、入学年份、兴趣选填；首次登录直接进入校园；本阶段提供注册、登录、退出登录、当前用户资料查询及修改。

**数据库引擎待对齐，实施受此依赖阻塞。** 用户本轮明确写了 PostgreSQL；现有 `database-user-auth.md` 则标注用户指定 MySQL，并以 MySQL 8.0.16+ 的类型、约束、驱动变更和迁移方式写成完整设计。旧后端/前端协作提示词、仓库 PostgreSQL 驱动、`.env.example` 与 `docker-compose.yml` 仍指向 PostgreSQL。本文沿用数据库 spec 的**九个字段名称及业务语义**，不另造同义字段、不编写另一份建表 SQL。确认最终引擎后，数据库负责人须先把数据库 spec、SQL、部署配置与实际目标库统一；后端实现和真实联调再以统一后的版本为准。下表如列出现有 MySQL 类型，只表示读取到的来源，不表示本轮已把 MySQL 定为目标。

本阶段不做头像/角色、建筑、AI 问答、聊天、反馈、其他用户资料、账号删除、密码重置、验证码、角色权限或多实例会话。旧 Alpha 需求中的头像及先建角色流程是长期背景；本轮“首次登录直接进入校园”的要求优先。

## 2. 工程现状

已阅读主项目 `AGENTS.md`、`README.md`、原《3D虚拟校园 Alpha 版本需求文档》、同日数据库 spec、协作提示词及现有后端源码。

| 位置 | 当前事实 | 实施时处理 |
| --- | --- | --- |
| `backend/virtualCampus/pom.xml` | Java 17，Spring Boot parent 3.5.16，MyBatis-Plus 3.5.17，Maven；已有 Web、MyBatis-Plus、PostgreSQL 驱动、Lombok；尚无 Security、Validation 或测试依赖 | 只在获准开工后加入与现有版本兼容的认证、校验和测试依赖；数据库驱动按最终数据库 spec 对齐 |
| `src/main/java/com/virtualcampus/VirtualCampusApplication.java` | `@SpringBootApplication(exclude = DataSourceAutoConfiguration.class)` | 真实接库时移除此排除、配置数据源并验证 Mapper 扫描；仅设置连接参数而保留排除不能完成持久化 |
| `src/main/java/com/virtualcampus/controller/TestController.java` | 只有 `GET /api/test`，返回 `{"message":"backend running"}` | 保留现有测试入口；其可访问不代表账号已落库 |
| `src/main/resources`、`src/test/java` | 尚无应用配置及测试源码 | 实施时增量添加，不覆盖其他会话内容 |
| `com.virtualcampus/{controller,service,mapper,entity,dto,config}` | 除测试控制器外是占位目录；`com.campus` 目录也只是旧草图占位，且不在启动类包扫描内 | 新代码统一放在 `com.virtualcampus`，不复制到工作副本的后端 |
| `database/init.sql` | 只有占位注释；当前无已实施的 `users` SQL | 建表和迁移由数据库阶段负责；后端不能假设数据库已就绪 |

## 3. 建议的分层与职责

以下是待实施的文件组织建议，不代表文件已经存在。

| 层 | 建议位置 | 职责 |
| --- | --- | --- |
| HTTP | `com.virtualcampus.controller.AuthController`、`UserController`、`CsrfController` | 请求绑定、响应码和统一响应；当前用户接口不接收客户端指定的用户 ID |
| DTO | `com.virtualcampus.dto` | `RegisterRequest`、`LoginRequest`、`UpdateMeRequest`、`UserResponse`、`ApiResponse`；请求与数据库实体分开，禁止序列化密码哈希 |
| 业务 | `com.virtualcampus.service.UserService`、`AuthService` | 注册、读写个人资料、学号查找；业务校验和事务边界；认证交给 Spring Security 的组件执行 |
| 持久层 | `com.virtualcampus.entity.User`、`mapper.UserMapper` | 对应现有数据库 spec 的 `users` 九字段；学号唯一键是并发注册的最终防线 |
| 安全与配置 | `com.virtualcampus.security`、`config` | `SecurityFilterChain`、JSON 登录处理、`PasswordEncoder`、会话/CSRF、JSON 异常响应、Mapper 与数据库类型处理配置 |
| 异常 | `com.virtualcampus.config` 中的统一异常处理 | 将校验、唯一键冲突与服务故障转换为下述 JSON 契约；不暴露内部异常或敏感值 |

建议用 Spring Security 的认证过滤器处理 JSON 登录，使会话固定攻击防护、认证上下文持久化和认证成功/失败处理在同一安全链中完成。若改用 Controller 手工认证，必须显式执行相同的会话策略并保存 `SecurityContext`，不能只给当前请求设置身份。登录后从会话主体取得内部用户 ID，再查库返回最新资料。注册由数据库唯一约束处理并发竞争，不能只做“先查是否存在”。修改资料只更新本人及允许字段；仅真实变更时按目标数据库的 UTC 当前时间更新 `updated_at`，`created_at` 不变。

## 4. 数据库映射

唯一业务表为 `users`。以下九字段严格继承同日数据库 spec；物理类型一栏是**现有 MySQL spec 的内容**，最终 PostgreSQL/MySQL 选型与类型处理待数据库 spec 统一。不得以旧需求中的 `interest`、`created_time` 或 `avatar_url` 替换本阶段字段。

| DB 字段 | 现有数据库 spec 类型 | 建议 Java 表达 | API 字段与规则 |
| --- | --- | --- | --- |
| `id` | `BIGINT AUTO_INCREMENT` | `Long` | `id: string`，十进制字符串，避免浏览器整数精度损失；客户端不能提交身份 ID |
| `student_id` | `VARCHAR(10)`，唯一 | `String` | `studentId: string`；注册/登录完整校验；资料中只读 |
| `password_hash` | `VARCHAR(255)` | `String`，仅持久层内部 | 不进入 `UserResponse`、日志或普通资料 PATCH |
| `nickname` | `VARCHAR(32)` | `String` | `nickname: string`；规范化后 1–32 字符 |
| `major` | `VARCHAR(100)`，可空 | `String` | `major: string \| null`；未填与清空为 `null` |
| `admission_year` | `SMALLINT`，可空 | `Short` 或经校验的 `Integer` | `admissionYear: number \| null`；建议 1900–2100 |
| `interests` | `JSON`，默认 `[]` | `List<String>`，显式 JSON 类型处理 | `interests: string[]`；未填及清空为 `[]` |
| `created_at` | `DATETIME(3)`，约定 UTC | 显式 UTC 转换后的时间类型 | `createdAt: string`，带 `Z` 的 ISO 8601；只读 |
| `updated_at` | `DATETIME(3)`，约定 UTC | 显式 UTC 转换后的时间类型 | `updatedAt: string`，带 `Z` 的 ISO 8601 |

最终若使用 PostgreSQL，`interests` 的 JSONB、时间戳及身份列的物理映射应由修订后的数据库 spec/SQL 确认；若使用 MySQL，则按现有 JSON 与 UTC `DATETIME(3)` 处理。MyBatis-Plus 必须明确配置并实测 JSON 字符串数组和时间类型的读写，不能把 JSON 文本误当普通字符串返回。数据库连接、应用与 API 的时区处理须一致。所有表结构、检查约束和迁移执行属数据库阶段，本轮不实施。

## 5. 建议的 HTTP 契约（供前端对接审阅）

API 基址 `/api`，请求和响应使用 `application/json; charset=utf-8`。统一成功体为 `{"code":"OK","message":"...","data":...}`；错误体同结构，`data` 通常为 `null`，字段校验错误时可为 `{"fieldErrors":{"字段名":"错误说明"}}`。所有时间输出 UTC ISO 8601，例如 `2026-10-03T09:00:00Z`。如下接口、状态码和响应包裹是三端协作提示词的**建议契约**，待用户审阅后冻结；当前尚未实现。

`User` 响应固定为：

```json
{
  "id": "42",
  "studentId": "2712345678",
  "nickname": "小林",
  "major": null,
  "admissionYear": null,
  "interests": [],
  "createdAt": "2026-10-03T09:00:00Z",
  "updatedAt": "2026-10-03T09:00:00Z"
}
```

| 方法与路径 | 身份/CSRF | 请求 | 成功 |
| --- | --- | --- | --- |
| `GET /api/auth/csrf` | 匿名可用 | 无 | `200`，返回 `data: {headerName, token}` |
| `POST /api/auth/register` | 匿名可用；需 CSRF | 必填 `studentId`、`password`、`nickname`；可选 `major`、`admissionYear`、`interests` | `201`，`data: User`；**建议**注册后不自动登录 |
| `POST /api/auth/login` | 匿名可用；需 CSRF | `studentId`、`password` | `200`，`data: User`，建立服务端会话 |
| `POST /api/auth/logout` | 匿名也可调用；需 CSRF | 空 JSON 对象或无请求体 | `200`，`data: null`；若有服务端会话则使其失效，重复退出仍返回成功 |
| `GET /api/users/me` | 已登录 | 无 | `200`，`data: User` |
| `PATCH /api/users/me` | 已登录；需 CSRF | 仅 `nickname`、`major`、`admissionYear`、`interests`；至少出现一个字段 | `200`，`data: User`（更新后） |

### 5.1 请求与响应示例

先获取 CSRF token；下列 `X-CSRF-TOKEN` 只是 `headerName` 的示例，客户端应使用接口实际返回的头名。采用建议的会话式 CSRF 时，这次 GET 会创建匿名会话并返回其 Cookie；token 与该会话绑定。注册和登录的写请求**必须同时带匿名会话 Cookie 与 token**，登录成功后会话 ID 轮换并需重新取 token。浏览器同源请求会自动携带 Cookie；使用跨源开发代理或 HTTP 客户端时须显式保持凭据。前端脚本不读取 `JSESSIONID`。

```http
GET /api/auth/csrf

HTTP/1.1 200 OK
Content-Type: application/json
Set-Cookie: JSESSIONID=<anonymous-session>; HttpOnly; SameSite=Lax

{"code":"OK","message":"成功","data":{"headerName":"X-CSRF-TOKEN","token":"<opaque>"}}
```

注册请求允许省略选填项；注册成功的 User 默认 `major: null`、`admissionYear: null`、`interests: []`。下例也展示选填项的写法：

```http
POST /api/auth/register
Content-Type: application/json
X-CSRF-TOKEN: <opaque>
Cookie: JSESSIONID=<anonymous-session>

{"studentId":"2712345678","password":"<原始密码>","nickname":"小林","major":"计算机","admissionYear":2027,"interests":["编程","摄影"]}

HTTP/1.1 201 Created
Content-Type: application/json

{"code":"OK","message":"注册成功","data":{"id":"42","studentId":"2712345678","nickname":"小林","major":"计算机","admissionYear":2027,"interests":["编程","摄影"],"createdAt":"2026-10-03T09:00:00Z","updatedAt":"2026-10-03T09:00:00Z"}}
```

```http
POST /api/auth/login
Content-Type: application/json
X-CSRF-TOKEN: <opaque>
Cookie: JSESSIONID=<anonymous-session>

{"studentId":"2712345678","password":"<原始密码>"}

HTTP/1.1 200 OK
Content-Type: application/json
Set-Cookie: JSESSIONID=<authenticated-session>; HttpOnly; SameSite=Lax

{"code":"OK","message":"登录成功","data":{"id":"42","studentId":"2712345678","nickname":"小林","major":"计算机","admissionYear":2027,"interests":["编程","摄影"],"createdAt":"2026-10-03T09:00:00Z","updatedAt":"2026-10-03T09:00:00Z"}}
```

生产 HTTPS 下会话 Cookie 还应带 `Secure`。登录后会话 ID 轮换、旧 CSRF token 失效，客户端使用新 Cookie 重新调用 `GET /api/auth/csrf`。

```http
GET /api/users/me
Cookie: JSESSIONID=<opaque>

HTTP/1.1 200 OK
Content-Type: application/json

{"code":"OK","message":"成功","data":{"id":"42","studentId":"2712345678","nickname":"小林","major":"计算机","admissionYear":2027,"interests":["编程","摄影"],"createdAt":"2026-10-03T09:00:00Z","updatedAt":"2026-10-03T09:00:00Z"}}
```

`PATCH` 使用字段是否出现区分“不修改”和“清空”：`major: null`、`admissionYear: null` 清空，`interests: []` 清空；`nickname: null` 非法。未提交字段保持原值。空 `{}` 建议返回校验错误；提交与当前值相同可返回 `200` 且保持 `updatedAt` 不变。未知字段，包括 `id`、`studentId`、`passwordHash`、`createdAt`，均拒绝，不能被静默写入。

```http
PATCH /api/users/me
Content-Type: application/json
X-CSRF-TOKEN: <opaque>
Cookie: JSESSIONID=<opaque>

{"nickname":"林同学","major":null,"interests":[]}

HTTP/1.1 200 OK
Content-Type: application/json

{"code":"OK","message":"资料已更新","data":{"id":"42","studentId":"2712345678","nickname":"林同学","major":null,"admissionYear":2027,"interests":[],"createdAt":"2026-10-03T09:00:00Z","updatedAt":"2026-10-03T09:15:00Z"}}
```

```http
POST /api/auth/logout
X-CSRF-TOKEN: <opaque>
Cookie: JSESSIONID=<opaque>

HTTP/1.1 200 OK
Content-Type: application/json

{"code":"OK","message":"已退出登录","data":null}
```

退出后再次访问 `GET /api/users/me` 应返回 `401 UNAUTHORIZED`；客户端重新获取 CSRF token 才能再次登录。浏览器刷新时前端通过 `GET /api/users/me` 恢复仍有效的会话，不把本地存储当作账号数据库。

### 5.2 错误码与响应

| HTTP | `code` | 场景与处理 |
| --- | --- | --- |
| 400 | `VALIDATION_ERROR` | 必填缺失、字段类型/长度/格式不符、非法 PATCH 字段或空 PATCH；`data.fieldErrors` 可定位字段 |
| 401 | `INVALID_CREDENTIALS` | 学号不存在或密码错误；统一提示“学号或密码错误”，不暴露账号是否存在 |
| 401 | `UNAUTHORIZED` | 未登录、会话过期或退出后访问受保护接口；写请求须先通过 CSRF 检查才到此状态 |
| 403 | `CSRF_INVALID` | 写请求无 token、错误 token 或过期 token；即使未登录也先返回此错误。前端可先重新取 token，再由用户决定是否重试有副作用请求 |
| 403 | `FORBIDDEN` | 已登录但无权访问其他受限接口；本阶段不设计角色权限 |
| 409 | `STUDENT_ID_EXISTS` | 注册撞到学号唯一约束，包括并发竞争 |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | 需要 JSON 请求体但内容类型不符 |
| 500 | `INTERNAL_ERROR` | 未预期服务错误；不返回 SQL、堆栈或敏感信息 |
| 503 | `SERVICE_UNAVAILABLE` | 数据库不可用等暂时故障；不能伪装成学号密码错误 |

示例：

```json
{"code":"VALIDATION_ERROR","message":"请求参数不正确","data":{"fieldErrors":{"studentId":"学号须为以27开头的10位数字"}}}
```

```json
{"code":"STUDENT_ID_EXISTS","message":"该学号已注册","data":null}
```

```json
{"code":"UNAUTHORIZED","message":"请先登录","data":null}
```

安全过滤器产生的 401/403 也必须采用上述 JSON，不能返回默认 HTML 登录页或重定向。前端只有在 `UNAUTHORIZED` 时按会话失效处理；网络故障和 5xx 应展示重试，不能直接清除用户状态并声称退出成功。

## 6. 校验与规范化

“已确认”与“建议默认”分开列示。字符长度建议按 Unicode 码点计算，并与前端保持一致；数据库实际字节/字符限制须以最终数据库 spec 验证。

| 字段 | 已确认 | 建议的工程默认，待审阅 |
| --- | --- | --- |
| `studentId` | 注册和登录时完整匹配 `^27[0-9]{8}$`，唯一；以字符串保存 | 不 trim、不自动补零；有首尾空白直接 400。登录也校验格式。 |
| `password` | 注册必填，使用标准单向带盐哈希保存；登录原文只用于验证 | 注册 8–64 个 Unicode 码点，且 UTF-8 不超过 72 字节；不 trim、不静默截断，不要求大小写/符号组合；全空白拒绝。登录仅检查存在与合理请求长度，错误一律按 `INVALID_CREDENTIALS` 处理，避免泄漏账号状态。编码器建议 Spring Security `DelegatingPasswordEncoder`，新密码使用 bcrypt；长度边界与编码器须一起获确认。 |
| `nickname` | 注册必填 | 去首尾空白后 1–32 字符；`null`、空串、全空白非法。 |
| `major` | 选填 | 去首尾空白后最多 100 字符；省略保持默认，`null` 或空白串清空为数据库 `NULL`。 |
| `admissionYear` | 选填 | 整数或 `null`；1900–2100 闭区间，不从学号前缀推算。 |
| `interests` | 选填 | 仅接受字符串数组；默认 `[]`，`null` 非法；最多 10 项，每项去首尾空白后 1–20 字符；按去空白后的完整字符串比较，拒绝重复项并给出字段错误，不在服务端暗中合并。数量、单项长度与去重规则须与前端同步。 |

注册、登录和 PATCH 的未知 JSON 字段均拒绝，防止质量问题和越权写入；请求必须是 JSON 对象。密码及会话标识不得出现在响应、异常、访问日志、应用日志或测试快照中。若采用 bcrypt，实施时须验证编码器对超长 UTF-8 密码的行为，并在编码前拒绝超限输入；最终密码边界由用户审阅后固定。

## 7. 建议的认证、退出和 CSRF 生命周期

**建议方案，待用户认可：** Spring Security 标准 `HttpSession` + HttpOnly 会话 Cookie；单实例内存会话，服务重启后可能需要重新登录，但 `users` 记录仍在数据库。当前不引入 JWT、refresh token、Redis、remember-me 或认证表。会话建议 30 分钟不活动过期；该时长是工程默认。其他会话已把这套方案作为对接默认，但它不是本轮用户逐项确认的业务要求。

1. 前端启动时 `GET /api/auth/csrf`，从返回值取得请求头名和 token，同时保存浏览器收到的匿名会话 Cookie；匿名注册、登录等写请求也带同一 Cookie 和 token。CSRF token 建议由服务端会话仓库维护，不作为可供脚本读取的会话凭据。
2. JSON 登录经 Spring Security 验证 `student_id` 与 `password_hash`；成功时执行会话固定攻击防护、保存安全上下文并返回 User。失败时返回统一的 `INVALID_CREDENTIALS`，不建立已认证会话。
3. 登录成功时会话 ID 轮换；登录成功和退出成功后，旧 CSRF token 作废。前端使用当前 Cookie 重新调用 `GET /api/auth/csrf`。刷新页面后可先调用 `GET /api/users/me` 检查会话，再按需要取得 CSRF token。
4. `POST /api/auth/logout` 通过 Spring Security 的 LogoutFilter/LogoutHandler 使服务端 session 失效、清理安全上下文与 CSRF 状态，返回 JSON；清除 Cookie 的实际行为须在目标容器/代理下验证。不能只清前端变量。
5. `GET /api/users/me`、`PATCH /api/users/me` 只从会话身份取当前用户 ID。注册不自动登录为建议流程，注册成功后前端转登录页；成功登录不检查资料完整度，直接允许进入校园。

开发时优先由 Vite 代理 `/api` 到业务后端，生产使用同源 HTTPS 反向代理。Cookie 应设置 HttpOnly；生产 HTTPS 设置 Secure，SameSite 与实际同源/跨站部署一致。若确需跨域，凭据请求只允许精确来源，并核对 CORS、Cookie 与 CSRF；不能使用带凭据的通配来源。

## 8. 实施配置与任务边界

以下均为**获准开工后的待办**，本轮不执行：

1. 等数据库负责人统一引擎及同日数据库 spec/SQL；检查目标实例版本、实际 schema、迁移状态和连接参数，不覆盖既有数据。后端只使用数据库阶段交付的 `users` schema。
2. 在现有 `pom.xml` 增量配置 Spring Security、Bean Validation 和测试支持；数据库驱动按最终引擎对齐。移除启动类的 `DataSourceAutoConfiguration` 排除，设置 `spring.datasource.url`、`username`、`password` 等配置；真实凭据只来自环境或安全配置，不提交仓库。核对 Mapper 扫描、JSON 映射与 UTC 时间处理。
3. 实现 entity、mapper、DTO、service、controller、安全链、统一异常响应。数据库唯一约束冲突映射为 `STUDENT_ID_EXISTS`，密码编码使用标准 `PasswordEncoder`；资料更新只允许白名单字段。
4. 配置会话、CSRF、JSON 认证失败/拒绝访问/退出响应、Cookie 属性及反向代理信任；保留已有 `/api/test` 行为。应用默认不在启动时自动执行未知 SQL。
5. 与前端会话对齐本节接口、密码与兴趣规则；随后进行构建、相关自动测试和真实数据库联调。若数据库不可用，清楚区分编译/模拟验证与真实落库验证。

环境参数建议在实施交付中说明 `SPRING_DATASOURCE_URL`、`SPRING_DATASOURCE_USERNAME`、`SPRING_DATASOURCE_PASSWORD`、会话超时、Cookie 的 Secure/SameSite、前端来源及服务端口；不能把仓库目前 PostgreSQL 示例凭据当作生产凭据。数据库引擎冲突解决前不提交某一种驱动或 JDBC URL 的实施改动。

## 9. 验收标准

**本轮文档验收：** 本文件位于主项目 `docs/specs/2026-10-03/`，说明工程现状、范围、分层、数据库字段依赖、六个接口、请求/响应、错误码、认证/退出/CSRF、校验与配置；清楚标记建议和数据库冲突；没有改动业务源码、依赖、配置或 SQL。

**未来实施验收（本轮均未执行）：**

1. 在统一后的真实数据库中注册有效学号，确认只存密码哈希；清除浏览器状态或新建会话后仍可用学号密码重新登录，首次登录直接进入校园。
2. 非 `27` 前缀、非 10 位、非数字、首尾空白、必填缺失、密码规则不符均被拒绝；同一学号并发注册最终仅一条记录，另一请求为 409。
3. 错误密码与不存在学号均为统一 401；未登录访问 `GET /api/users/me` 为 401。未登录 PATCH 若缺失/错误 CSRF 先返回 403，带有效 CSRF 才返回 401；安全层错误返回 JSON。
4. 登录后刷新可恢复会话；退出后旧会话不能读取或修改资料；服务重启使会话失效时仍能凭数据库账号重新登录。
5. 查询/修改只作用于本人；选填项默认与清空语义正确；PATCH 不改变 `id`、`student_id`、`password_hash`、`created_at`，成功变更以数据库 UTC 当前时间维护 `updated_at`，无变更请求不伪造更新时间。
6. 响应、日志、异常不暴露密码、哈希或会话标识；构建和相关测试通过；与前端按冻结的接口契约真实联调。若目标数据库未就绪，不宣称真实落库链路通过。

## 10. 待用户审阅的决定

1. **数据库引擎：**本轮指示的 PostgreSQL 与现有 MySQL 数据库 spec 冲突；请明确最终目标。数据库 spec 与 SQL 应先修订/统一，后端不自行改造表结构。
2. **认证：**是否采用上述 `HttpSession` + HttpOnly Cookie + CSRF、单实例内存会话及建议的 30 分钟不活动过期。若改用其他方式，前端接口与数据库认证表判断需要一起更新。
3. **密码：**是否接受建议的 8–64 个 Unicode 码点且 UTF-8 ≤72 字节、无复杂度组合要求，及最终编码器选择。
4. **接口默认：**注册后不自动登录、本文六个路径和 `{code,message,data}` 返回体、PATCH 清空语义是否认可。
5. **兴趣规则：**建议最多 10 项、每项 1–20 字符、去重并拒绝重复；如有产品规则应以产品规则替换。

在用户明确认可 spec 并要求开工前，不修改业务代码、依赖和配置。

## 技术参考

- [Spring Security 6.5：认证持久化与会话管理](https://docs.spring.io/spring-security/reference/6.5/servlet/authentication/session-management.html)
- [Spring Security 6.5：CSRF 与按需 token 接口](https://docs.spring.io/spring-security/reference/6.5/servlet/exploits/csrf.html)
- [Spring Security 6.5：退出处理](https://docs.spring.io/spring-security/reference/6.5/servlet/authentication/logout.html)
- [Spring Security 6.5：密码存储](https://docs.spring.io/spring-security/reference/6.5/features/authentication/password-storage.html)
- [Spring Boot 3.5：数据源配置](https://docs.spring.io/spring-boot/3.5/reference/data/sql.html)
