# Virtual Campus 后端

接续本目录的 Java 17 / Spring Boot / MyBatis-Plus 工程，包根 `com.virtualcampus`。当前提供 MySQL 用户注册、登录、退出、本人资料查询与修改，以及建筑目录和体验反馈接口。

- [账号与认证契约](../../docs/specs/2026-10-19/backend-user-auth.md)
- [建筑目录与体验反馈契约](../../docs/specs/2026-10-19/backend-campus-feedback.md)

## 本地启动

需要 Java 17、Maven 和已经初始化 `users`、`feedback` 表的 MySQL 8.0.16+。数据库初始化见 [database/README.md](../../database/README.md)。已有账号库需增加 `2026-10-19-002-create-feedback.sql` 迁移；本程序不会自动建表或迁移已有数据。

在 PowerShell 中设置实际数据库连接信息：

```powershell
Set-Location 'E:\project\virtual-campus\backend\virtualCampus'
$env:SPRING_DATASOURCE_URL = 'jdbc:mysql://127.0.0.1:3306/virtual_campus?connectionTimeZone=UTC&forceConnectionTimeZoneToSession=true&characterEncoding=UTF-8'
$env:SPRING_DATASOURCE_USERNAME = 'campus'
$databasePassword = Read-Host 'MySQL password' -AsSecureString
$env:SPRING_DATASOURCE_PASSWORD = [System.Net.NetworkCredential]::new('', $databasePassword).Password
mvn '-Dmaven.test.skip=true' spring-boot:run
```

默认端口 8080。参数模板见本目录 `.env.example`；Spring Boot 不会自行加载 `.env` 文件，须由运行环境注入。生产 HTTPS 设置 `SESSION_COOKIE_SECURE=true`。配置关闭 SQL 参数日志；程序不记录请求密码。

仅编译打包（不编译或执行测试）及运行已有包：

```powershell
mvn '-Dmaven.test.skip=true' package
java -jar target/virtual-campus-backend-0.0.1-SNAPSHOT.jar
```

## 容器启动

在主项目根目录将 `.env.example` 复制为 `.env`，填入 `MYSQL_PASSWORD` 和独立的 `MYSQL_ROOT_PASSWORD`，再执行：

```text
docker compose up --build -d database backend
```

这条命令只启动 MySQL 与业务后端。MySQL 8.4 将数据保存在 `campus_mysql_data` 命名卷，首次创建空数据卷时执行 `database/init.sql`；已有卷不会重新初始化。账号持久性依赖保留数据库卷。已有 MySQL 库的接入与迁移按数据库说明进行。

## 前端接入

开发时让实际校园前端的 Vite `/api` 代理指向 `http://127.0.0.1:8080`，生产使用同源 HTTPS 代理。若直接跨源请求，设置 `CORS_ALLOWED_ORIGINS` 为确切来源（例如 `http://127.0.0.1:5178`），请求使用 `credentials: 'include'`。Cookie 的 SameSite 默认 `lax`；真正跨站部署需要 `none` 与 HTTPS Secure Cookie。

1. 页面加载用 `GET /api/users/me` 恢复身份，401 表示未登录。
2. 写请求前用 `GET /api/auth/csrf` 获取 `{headerName, token}`，同时保持该请求收到的会话 Cookie。
3. 注册、登录、PATCH 和反馈提交请求带 JSON、对应 CSRF 请求头及同一 Cookie。
4. 注册成功不自动登录。登录成功后重新获取 CSRF，再发送后续写请求。
5. 退出成功使服务端会话失效，下一次登录前重新获取 CSRF。

资料和反馈返回的数据库 `id` 为字符串，时间为 UTC ISO 8601。所有新增接口使用 `{code, message, data}`。保留的 `GET /api/test` 仍返回 `{"message":"backend running"}`，它不是数据库可用性检查。

## 校园业务接口

登录后可调用 `GET /api/buildings` 和 `GET /api/buildings/{id}`。目录匹配当前场景版本 `macro-2026-10-12-canteen-1918` 的 26 个建筑，资源位于 `src/main/resources/catalog/buildings.json`。场景变化需同步目录版本与数据。坐标是场景实例根位置，不用于门口导航；缺少可靠来源的简介和图片当前为 null / []。

`POST /api/feedback` 接收 1–5 分的 `score` 及选填 `favoriteFeature`、`desiredFeature`、`suggestion`。`GET /api/feedback/me?limit=20&beforeId=123` 查询本人记录，`beforeId` 首次省略，后续使用响应中的 `nextBeforeId`。未完成 002 迁移前不要接入反馈提交。AI 服务尚无聊天接口，本阶段未接入 AI 学长问答。

2026-10-19 的交付仅完成编译打包。2026-11-01 已使用独立临时 MySQL 实例完成 12 项真实 HTTP / 数据持久化验收，以及前端浏览器注册、登录、资料保存和退出联调；未连接或迁移用户的现有数据库。详见 [开发接管与验收记录](../../docs/development-status-2026-11-01.md)。

## 独立本地验收

Windows 环境需要 Node.js 24、Java 17、MySQL 8.0.16+ 的 `mysql.exe` 和 `mysqld.exe`。先执行上述 Maven 打包命令，再从主项目根目录运行：

```powershell
Set-Location 'E:\project\virtual-campus'
node scripts/verify-local-stack.mjs
```

脚本使用 Node.js 内置功能，不安装测试框架。在 `target/acceptance-*` 下初始化全新数据目录，随机分配回环端口和临时数据库密码，执行 `database/init.sql`，启动后端并验证账号、CSRF、建筑目录、反馈隔离及重启后数据保留。不会使用默认 3306 端口，也不会连接已有数据库。成功后写入 `result.json`，正常退出或按 Ctrl+C 时停止其创建的后端和 MySQL；日志和临时数据保留供排查，不提交 Git。

MySQL 未加入 PATH 时，先设置 `$env:MYSQL_BIN_DIR = 'E:\develop\MySQL\bin'`。需要继续浏览器联调时追加 `--serve`；脚本打印临时后端地址，并保持运行直到按 Ctrl+C，前端代理按该地址配置。临时验收库不是开发或生产数据库，也不能代替正式数据库备份和迁移验证。
