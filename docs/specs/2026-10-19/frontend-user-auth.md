# 用户注册、登录与个人资料：前端实施契约

- 日期：2026-10-19
- 状态：前端代码已接入并通过生产构建；按用户要求未运行测试，真实接口与数据库链路尚未联调。
- 实施位置：`E:/project/virtual-campus/.worktrees/codex-campus-alpha-integration/frontend`。主目录 `frontend` 仍是早期测试场景。
- 历史设计：[2026-10-03 前端 spec](../2026-10-03/frontend-user-auth.md) 保留。本文按 [2026-10-19 后端实施契约](./backend-user-auth.md) 更新其中的上游依赖和实施状态。

## 已确认的上游契约

后端已实现以下六个 `/api` 接口，成功及错误响应统一为 `{ code, message, data }`，成功 `code` 为 `OK`。前端使用响应中的 `code` 和 HTTP 状态处理错误，不另定认证协议。

| 请求 | 用途与成功结果 |
| --- | --- |
| `GET /api/auth/csrf` | 匿名可用；`200`，`data: { headerName, token }` |
| `POST /api/auth/register` | 学号、密码、昵称必填，专业、入学年份、兴趣可选；`201`，`data: User`，不自动登录 |
| `POST /api/auth/login` | 学号和密码；`200`，`data: User`，建立会话 |
| `POST /api/auth/logout` | `200`，`data: null`，使服务端会话失效 |
| `GET /api/users/me` | 查询本人及刷新后恢复身份；`200`，`data: User` |
| `PATCH /api/users/me` | 更新已提交的 `nickname`、`major`、`admissionYear`、`interests`；`200`，`data: User` |

`User` 包含字符串 `id` 和 `studentId`、`nickname`、可空的 `major`/`admissionYear`、字符串数组 `interests`，以及 UTC ISO 8601 的 `createdAt`/`updatedAt`。学号和时间只读，密码及哈希不进入资料响应。PATCH 省略字段表示保持原值；`major: null`、`admissionYear: null`、`interests: []` 表示清空；空 PATCH 和 `nickname: null` 非法。

认证使用 Spring Security `HttpSession`、HttpOnly `JSESSIONID` Cookie 和 CSRF，默认 30 分钟不活动过期。前端从 `GET /api/auth/csrf` 读取实际 `headerName`/`token`，写请求携带该头与同一会话 Cookie。登录会轮换会话 ID 并使旧 CSRF 失效，后续写请求需重新获取 token。刷新页面通过 `GET /api/users/me` 恢复登录状态；前端不保存密码、Cookie 或自建 JWT。开发时同源 `/api` 代理目标为 `http://127.0.0.1:8080`；生产使用同源 HTTPS 代理。

后端已确认的校验：学号原样完整匹配 `^27[0-9]{8}$`；注册密码为 8–64 个 Unicode 码点、UTF-8 不超过 72 字节且不能全为空白；昵称去首尾空白后 1–32 码点；专业选填且最多 100 码点；入学年份为 1900–2100 的整数或 `null`；兴趣最多 10 项，每项去首尾空白后 1–20 码点，规范化后重复项无效。注册与登录不把学号转数字、不补零。表单保留服务端返回的 `data.fieldErrors`，并区分 `INVALID_CREDENTIALS`、`UNAUTHORIZED`、`CSRF_INVALID`、`STUDENT_ID_EXISTS`、服务故障及网络故障；有副作用的写请求遇 CSRF 错误时保留输入、重新取 token，由用户再次提交，不自动重放。

数据库选型已由用户于 2026-10-04 确认是 **MySQL**，取代 2026-10-03 前端 spec 中记录的 PostgreSQL 冲突。后端已将驱动和配置对齐 MySQL，并提供 `database/init.sql` 与 `database/migration/2026-10-19-001-create-users.sql` 两种建表入口。本阶段前端只消费接口，不直接连接数据库。

## 本轮前端实施范围

- 在整合副本接入 `/login`、`/register` 和受保护的校园 `/`；注册成功转登录，登录成功直接使用现有 v2 角色进入校园。保留安全的站内返回地址和既有 `layout`、`review` 查询参数。
- 在校园内提供个人资料查询、编辑与退出登录。专业、入学年份、兴趣可跳过注册并在登录后补充；学号不可编辑。
- 以 Pinia 管理内存中的用户、恢复状态和 CSRF；初始化和刷新时复核服务端会话。无法确认会话的网络或服务错误显示重试，不误判为已退出；服务端确认退出或返回 `UNAUTHORIZED` 后清理状态并离开校园。
- 只有确认已登录才创建 Three.js 校园场景；离开校园时销毁场景。保留现有布局、模型、四动作、3/6.5 m/s 走跑速度、跳跃、镜头、碰撞、地点跳转和路线预览。资料表单打开时暂停并清空角色按键及镜头交互，关闭后按原场景模式恢复，避免表单输入触发 WASD、Shift 或 Space。
- 表单呈现字段级错误、提交加载与重复提交保护，并支持手机与键盘操作。实现修改限于整合副本前端及本实施文档；不覆盖其他会话的校园改动。

## 本轮代码与交付边界

整合副本新增 `src/api/types.ts`、`src/api/auth.ts`、`src/stores/auth.ts`、`src/views/LoginView.vue`、`RegisterView.vue`、`CampusView.vue`、`SessionUnavailableView.vue`、`src/views/auth.css`，完成 `src/components/UserPanel.vue`，更新 `src/router/index.ts`、`src/App.vue`、`vite.config.ts`、场景与玩家输入暂停代码。`App.vue` 现在承载路由，既有校园交互迁入受保护的 `CampusView.vue`。`npm run build` 已完成 TypeScript 检查和 Vite 生产打包。

后端目前仅完成跳过测试的 Maven 编译打包；服务尚未启动，建表 SQL 尚未在真实数据库执行，也没有进行接口请求或数据库联调。用户本轮明确要求不运行测试，因此本次未运行前端测试、浏览器操作或真实登录验证。生产环境仍需将同源 `/api` 转发到后端并启用 HTTPS Cookie 配置；代码完成和实际联调通过应分别确认。
