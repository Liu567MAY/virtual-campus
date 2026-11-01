# 用户账号后端实施与接口契约

- 日期：2026-10-19。
- 授权：用户本轮委托直接完成当前后端开发，技术选择由本会话落实，并明确要求不运行测试。
- 工程：主项目 `E:/project/virtual-campus/backend/virtualCampus`，Java 17、Spring Boot 3.5.16、MyBatis-Plus 3.5.17，包根 `com.virtualcampus`。
- 本文是当前实施契约，承接并取代 [10-03 后端草案](../2026-10-03/backend-user-auth.md) 的待确认项，历史文件保留。数据库遵循 [数据库 spec](../2026-10-03/database-user-auth.md) 中记录的 **2026-10-04 用户确认 MySQL** 决定。
- 状态：六个接口及运行配置已实现，跳过测试的 Maven 编译打包成功；没有运行接口请求或数据库联调，没有对真实数据库执行迁移。

## 1. 工程接续与范围

实现位于原后端，已恢复 `DataSourceAutoConfiguration`、增加 Mapper 扫描，将业务数据库驱动对齐 MySQL 并加入 Spring Security。保留原 `GET /api/test`。实体、Mapper、服务、请求校验、控制器、安全配置和响应 DTO 分工明确。JSON 输入使用显式类型和字段校验，PATCH 区分“未提交”与“null 清空”，没有额外引入校验框架。

本次完成注册、登录、退出、本人资料查询及修改。账号保存到数据库，首次登录不检查选填资料完整度。建筑信息与反馈已在同日后续阶段接续，见 [建筑目录与体验反馈契约](backend-campus-feedback.md)；AI、头像、密码重置、账号注销与多人功能尚属后续范围。

## 2. 数据契约与持久化

`users` 沿用九字段：

| MySQL | Java | JSON |
| --- | --- | --- |
| `id BIGINT AUTO_INCREMENT` | `Long` | `id: string` |
| `student_id VARCHAR(10)`，唯一 | `String` | `studentId: string`，只读 |
| `password_hash VARCHAR(255)` | 内部 `String` | 不返回 |
| `nickname VARCHAR(32)` | `String` | `nickname: string` |
| `major VARCHAR(100)`，可空 | `String` | `major: string \| null` |
| `admission_year SMALLINT`，可空 | `Integer` | `admissionYear: number \| null` |
| `interests JSON`，默认 `[]` | `List<String>`，显式 TypeHandler | `interests: string[]` |
| `created_at DATETIME(3)` | `LocalDateTime`，UTC | `createdAt: string`，UTC ISO 8601 |
| `updated_at DATETIME(3)` | `LocalDateTime`，UTC | `updatedAt: string`，UTC ISO 8601 |

注册依靠唯一键 `uq_users_student_id` 处理并发重复账号。密码通过 Spring Security `DelegatingPasswordEncoder` 编码，新密码保存为带盐 `{bcrypt}` 哈希。资料仅通过 `UserResponse` 输出，不序列化实体。

PATCH 在事务中锁定本人行再合并已提交字段，避免并发请求覆盖未提交字段；无实际变化不写数据库，有变化用数据库 `UTC_TIMESTAMP(3)` 维护 `updated_at`。连接会话固定 UTC 和严格 SQL 模式。JSON 类型处理器验证数组根值及字符串元素。

用户表建表入口为 `database/init.sql`（新库）和 `database/migration/2026-10-19-001-create-users.sql`（已有库、尚无 users），同一库不能重复应用已包含版本；已有同名表报错，不覆盖。同日后续阶段的最新 init.sql 还包含 002 反馈表，已有账号库只需追加 002，详见 [数据库运行说明](../../../database/README.md)。Spring Boot 不自动执行 SQL。Compose 仅在新的 MySQL 数据卷中执行初始化，使用命名卷保存账号。

## 3. 六个接口与响应

所有新增接口使用 `{code, message, data}`，成功 `code: "OK"`。注册、登录、PATCH 请求体必须是 `application/json`。Cookie 由浏览器保持；GET 不需要 CSRF，所有写接口都需要有效 CSRF。

| 方法与路径 | 请求 | 成功响应 |
| --- | --- | --- |
| `GET /api/auth/csrf` | 无；匿名可用 | 200，`data: {headerName, token}` |
| `POST /api/auth/register` | `{studentId, password, nickname, major?, admissionYear?, interests?}` | 201，`data: User`；不自动登录 |
| `POST /api/auth/login` | `{studentId, password}` | 200，`data: User`；建立会话 |
| `POST /api/auth/logout` | 无或 `{}`；匿名亦可调用 | 200，`data: null`；注销当前会话，重复退出幂等 |
| `GET /api/users/me` | 有效会话 | 200，`data: User` |
| `PATCH /api/users/me` | 至少一个资料字段：`nickname/major/admissionYear/interests` | 200，`data: User`，保存后的资料 |

User 示例：

```json
{
  "code": "OK",
  "message": "登录成功",
  "data": {
    "id": "42",
    "studentId": "2712345678",
    "nickname": "小林",
    "major": null,
    "admissionYear": null,
    "interests": [],
    "createdAt": "2026-10-19T06:00:00Z",
    "updatedAt": "2026-10-19T06:00:00Z"
  }
}
```

请求示例继续适用 [10-03 草案中的完整 HTTP 示例](../2026-10-03/backend-user-auth.md#51-请求与响应示例)。注册和登录拒绝未知字段；PATCH 拒绝 `id`、`studentId`、密码和时间等非白名单字段。PATCH 未提供字段保持原值；`major: null` / `admissionYear: null` 清空，`interests: []` 清空，`nickname: null` 或空 PATCH 非法。

## 4. 本轮确定的输入规则

| 字段 | 规则 |
| --- | --- |
| 学号 | 原样字符串完整匹配 `^27[0-9]{8}$`；不 trim、不转数字，注册/登录均校验 |
| 注册密码 | 8–64 个 Unicode 码点，UTF-8 ≤72 字节，不能全为空白；不 trim，不要求大小写/符号组合，不静默截断 |
| 登录密码 | 必填字符串，密码错误统一 401；超长或非法 Unicode 在编码器调用前拒绝，不截断 |
| 昵称 | 去 Unicode 首尾空白后 1–32 码点，注册必填，资料可改 |
| 专业 | 选填，去首尾空白后最多 100 码点；空白或 null 转为数据库 NULL |
| 入学年份 | 选填，1900–2100 的整数或 null，不从学号推算 |
| 兴趣 | 省略默认 []，null 非法；最多 10 个字符串，各去首尾空白后 1–20 码点；规范化后完全相同的项拒绝，大小写不合并 |

请求必须是 JSON 对象，不接受重复键、尾随多余 JSON、数字自动转字符串等宽松输入；拒绝不配对的 Unicode 代理项。字段错误示例：

```json
{"code":"VALIDATION_ERROR","message":"请求参数不正确","data":{"fieldErrors":{"studentId":"学号须为以27开头的10位数字"}}}
```

## 5. 认证、CSRF 和错误

采用 Spring Security HttpSession；HttpOnly Cookie 默认名 `JSESSIONID`、路径 `/`、SameSite `lax`，30 分钟不活动过期。生产 HTTPS 应启用 Secure。账号持久化在 MySQL，内存会话在服务重启后可以失效。没有 JWT、Redis、remember-me 或新认证表。

JSON 登录在 Controller 中调用框架的 AuthenticationManager / DaoAuthenticationProvider，显式执行会话 ID 轮换和 CSRF 失效策略，再通过与安全过滤链相同的 SecurityContextRepository 保存身份。框架在认证完成后擦除会话主体中的密码哈希。

初次 `GET /api/auth/csrf` 取得 token 并建立匿名会话。注册和登录必须带同一会话 Cookie 与 token；登录后用新 Cookie 重新获取 CSRF。退出通过 LogoutFilter 使会话失效，清理安全上下文、CSRF 和 Cookie；下次登录前重新获取 CSRF。

| HTTP | code | 含义 |
| --- | --- | --- |
| 400 | VALIDATION_ERROR | 类型、字段、格式、长度、空 PATCH 或非法 JSON |
| 401 | INVALID_CREDENTIALS | 学号不存在或密码错误，统一提示 |
| 401 | UNAUTHORIZED | 无有效身份访问本人资料 |
| 403 | CSRF_INVALID | 写请求缺失或错误 CSRF，优先于未登录检查 |
| 403 | FORBIDDEN | 其他访问拒绝 |
| 404 / 405 | NOT_FOUND / METHOD_NOT_ALLOWED | 已认证请求的路径或方法不支持 |
| 409 | STUDENT_ID_EXISTS | 学号唯一键冲突 |
| 415 | UNSUPPORTED_MEDIA_TYPE | 注册/登录/PATCH 不是 JSON 请求体 |
| 500 | INTERNAL_ERROR | 未预期服务错误，不输出原始异常内容 |
| 503 | SERVICE_UNAVAILABLE | 连接或暂时数据库故障，不伪装成密码错误 |

认证与业务异常均返回 JSON。缺失 CSRF 的未登录 PATCH 先得到 403；带有效 CSRF 但未登录才是 401。前端按 code 处理，不能把 CSRF 或网络故障当作退出成功。匿名请求访问未知受保护路径会先经过认证检查。

## 6. 配置与交付记录

运行方式和前端接入见 [后端 README](../../../backend/virtualCampus/README.md)。根目录 Compose 对齐 MySQL 8.4，包含数据库持久卷、后端 Dockerfile 和数据库就绪依赖。环境变量模板不含真实口令，`.env` 已加入忽略。

开发优先用同源 `/api` 代理；直接跨源时配置精确的 `CORS_ALLOWED_ORIGINS`，不允许通配来源携带凭据。启动必须提供真实数据库密码，未用内存账号替代持久化。

- 编译打包：2026-10-19，`mvn -B -Dmaven.test.skip=true package` 成功，17 个 Java 源文件完成编译。Maven 明确跳过测试源码编译与执行。
- 自动测试、接口测试、真实数据库联调：按用户要求未运行。
- SQL 执行与服务部署：未执行；需要配置目标 MySQL 并初始化表后运行。
- 修改范围：原后端、必要数据库脚本、部署与环境模板、接口文档。其他会话的前端、AI、模型改动及旧日期 spec 保留。
