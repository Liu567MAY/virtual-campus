# 用户注册、登录与个人资料：前端设计

- 日期：2026-10-03
- 状态：待用户审阅；本轮仅形成 spec，尚未修改前端代码或配置，也未进行接口联调
- 实施位置：`E:/project/virtual-campus/.worktrees/codex-campus-alpha-integration/frontend`
- 对接依据：[同日后端 spec](./backend-user-auth.md)；后端接口、认证方式和校验默认值目前是待审建议，实施前须以冻结版本核对

## 1. 目标、依据与边界

本阶段已确认：注册必填学号、密码、昵称；学号作为字符串完整匹配 `^27[0-9]{8}$`；注册和登录要接真实后端与数据库；登录后直接用当前 v2 角色进入校园；专业、入学年份、兴趣选填且可随后补充；支持退出登录、查询和修改本人资料。密码由后端安全处理，前端不保存账号库。此次只设计页面与对接方案，等待用户明确认可 spec 并要求开工后才修改代码、配置或联调。

已阅读主项目 `AGENTS.md`、原《3D虚拟校园 Alpha 版本需求文档》中的 `MVP 用户分析.md`/`开发计划.md`、主项目 `docs/项目理解与开发建议.md`、同日后端及数据库 spec，并核对整合副本的 `package.json`、`App.vue`、`main.ts`、路由、占位组件、Vite 配置和 Three.js 场景/角色输入代码。原需求中的先选头像或创建角色、令牌认证等内容是长期背景；本轮明确的“登录后直接使用现有角色”及后端 spec 优先。建筑信息、AI 学长、反馈、头像/换装、密码重置等功能留在各自后续阶段。

**上游依赖：** `backend-user-auth.md` 已写出六个接口、统一响应及 `HttpSession` + HttpOnly Cookie + CSRF 的建议，但其状态仍是“待用户审阅”，接口尚未实现或冻结。前端以下契约只跟随这份后端草案，不另定 JWT、客户端账号存储或另一套路径。本轮最新用户指示以 PostgreSQL 为项目数据库，而同日 `database-user-auth.md` 仍写为 MySQL；后端 spec 已将两份记录不一致列为实施阻塞。数据库负责人须按最新指示同步数据库 spec、SQL、驱动与部署配置，后端再实施并冻结接口，前端才按最终契约开发和真实联调。

## 2. 当前前端基线

| 位置 | 已核对的现状 | 本阶段接入含义 |
| --- | --- | --- |
| `frontend/src/App.vue` | 直接渲染校园 Canvas、地点跳转、路线预览、俯视切换、俯视图生成/下载和状态面板；`onMounted` 调 `createScene`，`onBeforeUnmount` 调 `destroy`；没有 `RouterView` | 实施时把现有校园 UI 完整迁入受保护的校园页面，根组件只承担页面出口与全局恢复状态；逐项保留现有行为 |
| `frontend/src/router/index.ts`、`main.ts` | Router 和 Pinia 已注册；路由仅有 `/` 指向空白 `UserPanel.vue`，实际可见校园未走该路由 | 增加登录/注册/受保护校园路由和认证守卫；不误把空白占位路由当成现有校园 |
| `frontend/src/components/UserPanel.vue` | 目前为空白 `section`；`BuildingInfo.vue`、`ChatPanel.vue` 也仅占位 | 可将 `UserPanel` 实现为校园内资料面板；其他占位功能不在本阶段扩展 |
| `frontend/src/three/scene/createScene.ts` | 已处理宏观/旧版布局、加载、角色、碰撞、地点跳转、路线预览、镜头、动画帧与资源销毁；`review=macro`/`four-buildings` 默认俯视 | 认证确认前不创建场景；离开校园时调用现有 `destroy`；保留 URL 查询参数行为 |
| `frontend/src/three/player/Player.ts` | v2 角色 idle/walk/run/jump；步速 3 m/s、跑速 6.5 m/s；全局监听 WASD、Shift、Space；已有输入框键盘排除，但焦点变化时仍可能残留按键状态 | 资料面板打开时明确停用并清空角色输入；不改模型、动作、速度、镜头和跳跃语义 |
| `frontend/vite.config.ts`、`package.json` | Vite 仅有 Vue 插件、无 API 代理；已有 Vue/Router/Pinia/Three，无专用 HTTP 客户端 | 实施时只增量添加 `/api` 代理；可用现有浏览器 `fetch`，不为认证强加新依赖 |

整合副本已有大量其他会话的未提交改动，包括 `App.vue`、`createScene.ts` 与 `package.json`。未来实施只对当时最新文件作定点修改，不覆盖或回退既有校园成果；主项目 `frontend` 是早期测试场景，不作为接入目标。现有 `App.vue` 的全局 `body { overflow: hidden }` 与满屏 Canvas 样式只适合校园页，登录/注册页应能在手机上正常滚动。

## 3. 页面、路由与用户流程

| 路由或入口 | 访问条件 | 内容与跳转 |
| --- | --- | --- |
| `/login` | 匿名可访问 | 学号、密码登录；提供注册链接。已确认登录的用户进入校园或安全的站内返回地址 |
| `/register` | 匿名可访问 | 学号、密码、昵称必填；专业、入学年份、兴趣可选且可跳过。按后端草案，成功后转 `/login`，只预填学号，不保留密码 |
| `/` | 需已确认登录 | 原有校园 Canvas 与所有漫游功能；默认现有 v2 角色。`?layout=legacy`、`?review=player`、`?review=macro`、`?review=four-buildings` 等现有参数继续有效 |
| 校园中的“个人资料”入口 | 需已确认登录 | 打开资料面板，查询并编辑本人信息；关闭后回到同一校园视图、地点和路线状态 |
| 校园中的“退出登录”入口 | 需已确认登录 | 服务端退出成功后离开校园并进入 `/login`；失败时显示原因和重试，不冒称已退出 |

进入应用先确认服务器会话，包括直接打开 `/login` 或 `/register`：复用一次 `GET /api/users/me` 恢复检查，已有有效会话则进入安全的站内返回地址或校园，匿名状态才展示登录/注册表单；无法确认时展示重试。访问受保护校园而未登录时，转到 `/login` 并保存原站内地址；登录成功回到原校园路径及 `review`、`layout` 等查询参数，没有合法返回地址时进入 `/`。返回地址只接受路由可解析的站内受保护路径，拒绝外站 URL、协议相对 URL 和异常路径，不把任意字符串交给 `window.location`。登录及注册页不挂载 Three.js 场景。

现有新旧布局切换使用 `<a href>` 整页导航，而 `App.vue` 与 `createScene` 只在创建时读取查询参数。迁移后继续用该导航方式，使 `layout`/`review` 变化时重新创建校园场景；若未来改为 SPA 内查询参数跳转，必须以参数为键重建场景或显式应用参数，不能仅改地址栏。手机端 `review=macro`/`four-buildings` 时地点面板默认收起，俯视图生成与下载入口继续保留。

资料面板是校园页面内的覆盖层，不新建独立资料路由：这样编辑后可继续原地探索，也无需重载 GLB。打开时从 `GET /api/users/me` 获取最新本人资料；学号只读，昵称、专业、入学年份和兴趣可修改。可取消未保存编辑；保存成功用服务端返回的 User 更新画面，关闭时恢复操作。首次登录不要求补齐选填资料，也不要求重新创建角色。

## 4. 后端草案接口与 TypeScript 边界

以下路径、状态码与字段直接依据后端 spec 第 5–7 节，**尚待上游冻结，当前不可视为已上线接口**。基址 `/api`；请求和响应为 JSON；成功响应 `{ code: "OK", message, data }`，错误响应同结构，校验错误可含 `data.fieldErrors`。时间为 UTC ISO 8601 字符串。

| 请求 | 请求体 | 成功响应/用途 |
| --- | --- | --- |
| `GET /api/auth/csrf` | 无 | `200`；`data: { headerName: string, token: string }`；匿名可用 |
| `POST /api/auth/register` | `{ studentId, password, nickname, major?, admissionYear?, interests? }` | `201`；`data: User`；草案建议注册后不自动登录 |
| `POST /api/auth/login` | `{ studentId, password }` | `200`；`data: User`；建立服务端会话 |
| `POST /api/auth/logout` | 空对象或无请求体 | `200`；`data: null`；服务端使会话失效 |
| `GET /api/users/me` | 无 | `200`；`data: User`；恢复会话或查询本人 |
| `PATCH /api/users/me` | 至少一个允许字段；仅 `nickname`、`major`、`admissionYear`、`interests` | `200`；`data: User`；修改本人资料 |

拟在 `src/api` 集中声明与后端同名字段的类型：

```ts
type User = {
  id: string
  studentId: string
  nickname: string
  major: string | null
  admissionYear: number | null
  interests: string[]
  createdAt: string
  updatedAt: string
}
type ApiResponse<T> = { code: string; message: string; data: T }
type ApiErrorData = { fieldErrors?: Record<string, string> } | null
type CsrfData = { headerName: string; token: string }
type RegisterRequest = {
  studentId: string; password: string; nickname: string
  major?: string | null; admissionYear?: number | null; interests?: string[]
}
type LoginRequest = { studentId: string; password: string }
type UpdateMeRequest = Partial<Pick<User, 'nickname' | 'major' | 'admissionYear' | 'interests'>>
```

`User.id` 和 `studentId` 均为字符串；`passwordHash`、Cookie、客户端自选 `userId` 不进入 User 或资料请求。PATCH 以“字段是否出现”区分保持与清空：不传则保持原值，`major: null`/`admissionYear: null` 清空，`interests: []` 清空，`nickname: null` 不合法。只提交发生变化的可编辑字段；无变化不发送空 PATCH。注册若用户跳过选填项，则按最终后端契约省略字段，不伪造必填限制。

HTTP 模块统一处理状态码、包裹体、JSON 解析、字段错误与网络错误。浏览器仅向同源 `/api` 发请求，开发阶段用 Vite 代理到主项目 `backend/virtualCampus` 所启动的服务；请求明确携带同源凭据。生产使用同源 HTTPS 反向代理。若将来改为跨源部署，须先与后端重新核对精确 CORS 来源、Cookie、CSRF 与代理行为，不能在前端单方改认证协议。

## 5. 会话恢复、CSRF 与错误处理

按待审后端方案，认证凭据由 `HttpSession` 与 HttpOnly Cookie 管理；前端不读取 `JSESSIONID`，不在 `localStorage`、`sessionStorage` 或 Pinia 持久化账号、密码、会话令牌。Pinia 仅保存内存中的当前 User、认证检查状态及内存 CSRF 头名/token。会话最终时长以冻结后端 spec 为准，前端不凭本地计时器宣称服务器已退出。

1. 首次打开或刷新任一页面，先调用一次 `GET /api/users/me`。`200` 后设置 User，按路由进入校园；`401 UNAUTHORIZED` 后，受保护页面转登录，公共认证页显示相应表单；网络故障或 5xx 则显示“无法确认登录状态”和重试，不创建校园也不误判退出。并发导航复用同一次恢复请求，避免重复创建场景。
2. 注册或登录写请求前调用 `GET /api/auth/csrf`，保存接口实际返回的 `headerName` 与 `token`；写请求附该头和同一浏览器会话 Cookie，不把示例头名硬编码。`GET /me` 恢复成功后，首次需要写请求时再取 CSRF 即可。
3. 登录成功后将服务端 User 写入内存并直接进入校园；登录引起会话轮换，旧 CSRF 作废。重新获取 CSRF 后再允许后续资料保存或退出；若新 CSRF 暂时获取失败，保留已确认的登录状态，相关写操作显示重试。
4. 退出成功后清空内存 User/CSRF 并离开校园；下一次写请求重新取 CSRF。退出请求网络失败时结果可能不明，可用 `GET /me` 复核；未确认服务端失效前不显示“已退出”。检测到 `UNAUTHORIZED` 时按会话失效清理状态并转登录。
5. `CSRF_INVALID` 只表示写请求验证失败：刷新 CSRF，保留表单数据，提示用户重新提交；注册、资料修改等有副作用请求不自动重放。`FORBIDDEN` 也不等同于退出。网络故障、500/503 不清除已确认的 User。
6. 校园后续受保护请求返回 `UNAUTHORIZED` 时离开校园。浏览器标签恢复可复核 `GET /me`；纯本地漫游期间若没有任何后端请求，现有接口无法秒级得知服务器会话已过期，下一次复核或受保护请求时处理，不通过高频轮询延长会话。

| 结果 | 页面反馈与动作 |
| --- | --- |
| `400 VALIDATION_ERROR` | 把 `fieldErrors` 显示在对应字段，无法定位时显示表单级错误；保留输入 |
| `401 INVALID_CREDENTIALS` | 登录统一提示“学号或密码错误”，不透露账号是否存在 |
| `401 UNAUTHORIZED` | 已登录会话失效；清当前 User，转登录并保留安全的返回地址 |
| `403 CSRF_INVALID` | 重新取 token，提示再次提交，不自动重复写请求 |
| `403 FORBIDDEN` | 显示权限错误，不作为自动退出信号 |
| `409 STUDENT_ID_EXISTS` | 注册学号字段提示已注册，允许改号或转登录 |
| `415 UNSUPPORTED_MEDIA_TYPE`、`500 INTERNAL_ERROR`、`503 SERVICE_UNAVAILABLE`、网络/超时 | 显示可理解的故障与重试，不把它们当作密码错误或成功操作 |

每个表单有独立的加载、成功、错误状态；提交中禁用重复提交，完成后恢复。服务端可能返回的 `message` 可作安全的通用提示，但不直接渲染 HTML。任何错误画面、日志或测试快照都不记录密码、CSRF token、Cookie 或用户会话标识。

## 6. 表单与个人资料规则

- 学号用文本输入并建议数字键盘，不用 `type=number`；注册和登录都原样按 `^27[0-9]{8}$` 完整校验，不 trim、不补零、不转数字。错误文案：“学号须为以27开头的10位数字”。
- 密码注册必填，登录必填；提供显隐切换，登录、注册和切换页面后均不保存密码。后端草案建议注册 8–64 个 Unicode 码点且 UTF-8 不超过 72 字节、全空白拒绝、无大小写或符号组合要求；编码器和长度边界尚待确认，前端实施时与冻结版一致，不自行加复杂度规则。
- 昵称注册必填、资料可改。后端草案建议去首尾空白后 1–32 字符；专业可选，草案建议去空白后 1–100 字符，空白规范化为 `null`；入学年份可选且为整数，草案建议 1900–2100，不从学号推算；兴趣是字符串数组，草案建议最多 10 项、每项去空白后 1–20 字符、去重且不允许 `null`。这些均是待冻结的建议默认，前后端校验必须同步。
- 注册页选填信息可直接填写，也可跳过；登录后可从资料面板补充。资料面板显示学号、创建时间等只读信息，只允许保存后端白名单字段；不会把密码编辑混入普通资料 PATCH。
- 表单均有可关联的标签、字段级错误、键盘可达的操作、密码显隐、提交中提示和成功反馈。登录/注册页在桌面与手机上可滚动、可聚焦、可正常输入；不会被校园全局满屏样式覆盖。

## 7. 校园场景、角色输入与生命周期

认证恢复完成且确认已登录，才渲染校园页面并调用原有 `createScene`；登录页、注册页、恢复中和网络故障页均无校园 Canvas、WebGL renderer 或角色监听。校园页卸载时调用 `destroy()`，沿用其停止动画帧、取消可取消的加载、释放控制器、角色输入监听、模型与 renderer 的行为；异步加载结果若在卸载后到达也必须按现有 `disposed` 分支回收。多次登录、退出、刷新与路由切换后不得叠加 Canvas、renderer、动画循环或键盘监听。

资料面板打开时暂停角色移动、奔跑、跳跃并清空已按下的键；关闭后仅在校园地面漫游状态恢复角色输入，俯视模式仍保持原有禁用逻辑。停用条件须覆盖 `setOverview`、传送落脚点等会重新启用 Player 的路径，避免面板打开时又被激活。输入框、文本域、选择框、可编辑元素及面板内按钮/链接的按键不交给角色；焦点转入表单、窗口失焦、面板开关时清空残留输入。必要时通过 `CampusScene` 暴露窄范围输入门控，不改角色动画/移动算法。资料面板为模态时停用 Canvas 的拖拽、滚轮镜头控制，关闭后按原地面/俯视模式恢复，避免吞掉表单交互。

原校园默认宏观布局、`?layout=legacy` 回退、`review` 俯视行为、现有角色 GLB、四动作、3/6.5 m/s 速度、跳跃 Root 语义、第三人称镜头、碰撞、地点跳转和路线预览全部保持。不恢复废弃 v1，也不将本阶段扩大为模型美术审阅。

## 8. 预计文件组织（获准实施后）

| 位置（均相对于整合副本 `frontend/`） | 计划职责 |
| --- | --- |
| `src/App.vue` | 根级路由出口和认证检查中的页面状态；原校园 UI 迁出后避免全局样式影响表单 |
| `src/router/index.ts` | `/login`、`/register`、受保护 `/`、认证守卫与安全返回地址 |
| `src/views/CampusView.vue` | 承接现有 `App.vue` 的 Canvas、地点/路线/俯视 UI 与创建销毁生命周期 |
| `src/views/LoginView.vue`、`src/views/RegisterView.vue` | 可访问的表单、加载、反馈及导航 |
| `src/components/UserPanel.vue` | 将现有空占位实现为本人资料查询、编辑与保存覆盖层 |
| `src/stores/auth.ts` | 内存 User、恢复状态、单次恢复请求、登录/退出/资料更新协调 |
| `src/api/auth.ts`、`src/api/types.ts` | 六个接口、类型、统一错误解析与 CSRF 处理 |
| `src/three/scene/createScene.ts`、必要时 `src/three/player/Player.ts` | 仅增量加入资料面板的输入暂停/复位，保持原场景行为 |
| `vite.config.ts` | 只增量配置 `/api` 开发代理，保留既有插件与其他构建配置 |
| `tests/` | 认证状态、路由、表单/API 错误与校园生命周期的必要验证 |

文件名是实施建议；动工时以整合副本的最新实际结构为准。文档仍集中归档主项目 `docs/specs/YYYY-MM-DD/`，新阶段使用新日期并保留历史。

## 9. 验收标准与待确认事项

**本轮文档验收：** 本 spec 位于主项目指定日期目录，明确现状、页面流程、接口类型、服务端会话恢复、CSRF、错误/加载、表单校验、资料编辑、场景生命周期、文件组织与下阶段验收；未修改前端代码/配置，未把后端草案或真实数据库联调写成已完成。

**获准实施后的功能验收：**

1. 使用统一后的真实数据库注册有效学号；重复或非法学号、缺少必填项按契约报错；若冻结契约确认注册不自动登录，成功后转登录，密码不被回填或本地持久化。
2. 正确账号登录直接加载现有 v2 角色与校园；错误密码统一提示；受保护校园不能在身份确认前挂载。
3. 登录后刷新恢复有效会话；会话失效后再次校验进入登录页；网络/服务故障时显示重试，不误清用户。
4. 资料可查询、修改及清空选填项；学号不可编辑；仅本人数据被修改，保存结果以服务端 User 为准。
5. 服务端退出成功后无法再访问受保护资料或校园；退出失败有明确反馈；CSRF 过期可刷新并由用户重新提交。
6. 从含 `review`/`layout` 的校园地址登录后返回相同视图；外部返回地址被拒绝。多次进出校园不残留 renderer、动画循环或键盘监听，表单输入不驱动角色。
7. 现有校园测试、必要的新增测试和生产构建通过；桌面/手机表单可操作；角色速度、动画、镜头、导航与模型保持原有体验。若后端或目标数据库未就绪，单独标记未完成的真实联调，不宣称整条链路通过。

**开工前需要统一或审阅：**

1. 数据库：本轮明确的 PostgreSQL 尚未同步到同日 MySQL 数据库 spec；需由数据库/后端方案按最新指示统一表结构、迁移、驱动和部署配置。
2. 后端 spec：确认六个接口、`{code,message,data}`、注册后是否转登录、PATCH 省略/清空语义，以及 `HttpSession` + HttpOnly Cookie + CSRF 是否成为最终协议；前端只跟随冻结结果。
3. 校验默认：确认密码长度与编码器、昵称/专业/年份/兴趣边界，以及建议的会话不活动时长。前端校验和提示届时与后端保持一致。
4. 本前端 spec 经用户认可并明确要求开工后，才开始整合副本中的实现、构建验证和真实联调。
