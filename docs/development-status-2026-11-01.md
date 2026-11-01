# 开发接管与验收记录

日期：2026-11-01。

## 产品目标与开发边界

继续围绕“新生愿意探索 3D 校园，并通过 AI 学长获得有价值的信息”推进 Alpha，不重做已完成的校园和人物资产。本轮先把现有账号流程从编译通过提升到真实数据库和浏览器验收通过，再接通建筑信息、体验反馈与 AI 校园助手。

不在本轮增加多人同步、好友、私聊、任务、成就、换装或新的校园建模。不启用 Superpowers 或 Ponytail。新增代码注释使用中文。

## 实际代码基线

| 模块 | 接续位置 | 当前情况 |
| --- | --- | --- |
| 校园前端 | `.worktrees/codex-campus-alpha-integration/frontend/` | Vue3 / TypeScript / Three.js，已有校园布局、漫游、角色四动作及账号页面 |
| 根目录前端 | `frontend/` | 早期基础场景，保留，不作为当前校园开发入口 |
| 业务后端 | `backend/virtualCampus/` | Java 17 / Spring Boot / MyBatis-Plus / MySQL，提供账号、建筑目录与反馈接口 |
| AI 服务 | `ai-service/` | FastAPI router / service 骨架和 health 接口；尚未提供校园问答 |
| 产品依据 | `《3D虚拟校园 Alpha 版本需求文档》/` | 用户分析文档包含完整需求、流程和架构；开发计划独立成文 |
| 最新账号契约 | `docs/specs/2026-10-19/` | 账号使用 MySQL、服务端 Session 和 CSRF；不恢复历史 Token / PostgreSQL 账号实现 |

根目录与整合工作树均有此前尚未提交的修改。本轮原位保留，不移动目录、不合并工作树、不提交或推送。提交时需分别检查主目录与整合工作树，不能只提交其中一个目录就视为整套功能已交付。

## 本轮完成内容

1. 修复账号状态竞争：身份恢复、资料查询和资料保存请求在退出或切换登录后返回，不再覆盖新会话或返回已退出的旧身份。
2. 新增 7 项账号状态回归测试，使用现有 Vue / Pinia 与 Node.js 内置测试工具；没有引入依赖或测试框架。
3. 修正两项校园界面测试的文件入口：校园界面已从 `App.vue` 迁入 `CampusView.vue`，保留原断言。
4. Vite 代理增加可选 `CAMPUS_API_PROXY_TARGET`；默认仍为 `http://127.0.0.1:8080`，便于独立后端端口联调。
5. 新增 `scripts/verify-local-stack.mjs`：自动创建独立 MySQL 数据目录，启动真实后端、执行接口和持久化验收，并停止自己创建的服务。
6. 更新主 README 和后端说明，记录真实入口及可复现的验收命令。

未修改业务后端 Java 实现、数据库迁移、校园布局、模型、玩家动作或 AI 代码。

### 修改文件

主目录：

- `README.md`
- `backend/virtualCampus/README.md`
- `scripts/verify-local-stack.mjs`
- `docs/development-status-2026-11-01.md`
- `docs/acceptance/2026-11-01/` 中的浏览器截图

整合工作树内：

- `frontend/src/stores/auth.ts`
- `frontend/src/api/auth.ts`：类型导入显式包含 `.ts`，供 Node.js 原生测试执行
- `frontend/tests/auth.test.ts`
- `frontend/tests/sceneIntegration.test.ts`
- `frontend/vite.config.ts`
- `frontend/package.json`：新增 `test:auth` 命令

## 验收结果

| 检查 | 结果 |
| --- | --- |
| 既有校园自动测试 | 86 / 86 通过 |
| 账号状态回归测试 | 7 / 7 通过 |
| 前端类型检查和生产构建 | 通过；Three.js / GLTFLoader 相关块仍有超过 500 kB 的体积提示，未隐藏提示 |
| Java 离线 Maven 打包 | 通过；未新增或运行 JUnit 测试 |
| 真实 MySQL + Java HTTP 验收 | 12 / 12 通过 |
| 浏览器账号流程 | 注册后转登录、登录进入校园、编辑资料、刷新后资料和会话保留、退出、匿名访问重定向均通过 |
| 校园浏览器显示 | 场景和现有角色实际显示，状态为“校园已就绪”；未重新做模型美术验收 |
| 浏览器日志 | 本次检查未发现 warn / error |

12 项接口检查覆盖：匿名保护、注册写库且不自动登录、重复学号、错误密码、登录会话轮换、旧 CSRF 令牌失效、资料保存、建筑目录和详情、反馈保存及评分校验、跨用户反馈隔离、退出失效、重启后数据保留。

原始报告在 `backend/virtualCampus/target/acceptance-P1kIY6/result.json`；同目录有后端、MySQL 启动和客户端日志。该目录已被 target 忽略规则排除，不包含在交付源码中。使用独立临时实例不代表用户现有数据库迁移、生产部署或负载测试已通过。

浏览器证据：

- [登录后校园与角色显示](acceptance/2026-11-01/virtual-campus-account-campus-2026-11-01.png)
- [刷新后资料仍保留](acceptance/2026-11-01/virtual-campus-profile-2026-11-01.png)

## 启动与复验

### 正常开发

后端在 IDEA 打开 `backend/virtualCampus/pom.xml`，按该目录 README 配置 MySQL 连接，启动 `VirtualCampusApplication`；程序不会自动建表。AI 服务仍可在 PyCharm 独立打开，本轮账号与校园流程不依赖它。

前端在 VSCode 打开实际整合前端目录：

```powershell
Set-Location 'E:\project\virtual-campus\.worktrees\codex-campus-alpha-integration\frontend'
npm.cmd run dev -- --host 127.0.0.1 --port 5178 --strictPort
```

访问 `http://127.0.0.1:5178/`，默认代理后端 8080。端口被占用时更换端口，不终止不明来源进程。有效学号规则沿用当前契约：`27` 加 8 位数字；这是格式校验，不是学校身份核验。

### 自动验收

```powershell
Set-Location 'E:\project\virtual-campus\backend\virtualCampus'
mvn.cmd -o -B '-Dmaven.test.skip=true' package
Set-Location 'E:\project\virtual-campus'
node scripts/verify-local-stack.mjs

Set-Location 'E:\project\virtual-campus\.worktrees\codex-campus-alpha-integration\frontend'
npm.cmd test
npm.cmd run test:auth
npm.cmd run build
```

需要 Windows、Node.js 24、Java 17、Maven、MySQL 服务端和客户端。Maven `-o` 仅在依赖已缓存时使用；首次取依赖去掉该参数。`test:auth` 使用 Node.js 的 `--experimental-transform-types`，实验性提示不是测试失败。

继续浏览器验收时，在独立终端运行 `node scripts/verify-local-stack.mjs --serve`，把其打印的后端地址设为前端环境变量后再启动 Vite：

```powershell
$env:CAMPUS_API_PROXY_TARGET = Read-Host '临时后端地址，例如 http://127.0.0.1:53836'
npm.cmd run dev -- --host 127.0.0.1 --port 5178 --strictPort
```

每次新建验收库都为空，端口和密码随机生成；不要把示例端口当成固定配置。浏览器验收账号也只属于该临时库。两个终端分别按 Ctrl+C，停止前端和脚本创建的后端 / MySQL。

## 后续开发顺序

### 下一里程碑：建筑信息与体验反馈

接入已经存在的建筑目录、详情和反馈接口，保留 Three.js 场景逻辑与现有地图。按真实建筑 ID 对接，不杜撰简介、图片或开放时间。提供加载、失败、重试和登录失效处理，完成“探索建筑 → 查看信息 → 提交反馈”浏览器验收。

### 随后：AI 学长问答闭环

保持 `Vue / Three.js → Spring Boot → FastAPI` 调用链。先整理可追溯校园资料与问答样例，再实现一个学长 Agent 的最小 RAG 流程，回答附来源；未命中资料时明确说明。模型地址、密钥和模型名通过环境配置提供，不写入源码或浏览器。暂不扩大为多 Agent 或复杂工具系统。

历史 PRD 使用 PostgreSQL / pgvector，当前业务系统已按较新的契约落在 MySQL。AI 向量存储方案需要独立落实，不能把 pgvector 视为 MySQL 插件，也不为了迎合旧文档迁移现有账号库。本轮不增加第二个数据库。

### 最后：Alpha 集成与部署

完成加载性能基线、反馈中的探索 / 问答有效性指标和 Docker / Nginx 同源部署验收。线上发布、付费模型调用、大规模数据迁移或不可逆删除另行确认。美术外观由用户验收，技术测试通过不代表美术批准。
