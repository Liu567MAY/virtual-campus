# 用户与体验反馈数据库初始化及迁移

本目录按 [2026-10-03 用户账号数据库设计](../docs/specs/2026-10-03/database-user-auth.md) 提供 MySQL `users` 表（版本 `2026-10-19-001`），按 [2026-10-19 体验反馈契约](../docs/specs/2026-10-19/backend-campus-feedback.md#5-数据库映射与迁移) 增加 `feedback` 表（版本 `2026-10-19-002`）。历史设计文档和 001 迁移保留。脚本不创建数据库、不写入种子账号，也不由后端启动时自动执行。

## 前置条件

- 目标为 MySQL **8.0.16 或更高版本**，启用严格 SQL 模式（例如包含 `STRICT_TRANS_TABLES`），使用 InnoDB 和 utf8mb4。实施前检查实际版本、`@@SESSION.sql_mode`、目标 schema 及已有迁移记录。不要使用 `INSERT IGNORE` 或其他忽略约束错误的写入方式。
- MySQL 的 `DATETIME(3)` 没有时区。运行后端的所有数据库连接会话必须固定 `time_zone = '+00:00'`，应用也按 UTC 写入和读取；API 再输出带 `Z` 的时间。`created_at` 和 `updated_at` 使用 UTC 会话下的 `CURRENT_TIMESTAMP(3)` 作为插入默认值。后端仅在成功修改资料时显式更新 `updated_at`，表中没有自动更新子句或触发器。
- MySQL 数据目录必须位于持久磁盘。容器部署时将 `/var/lib/mysql` 接到持久卷，并按 MySQL 的一致性备份方案定期备份；不要把账号数据放在临时容器层或 `tmpfs`，也不要把运行中数据目录的普通文件复制当作可恢复备份。备份须有恢复演练，重建应用容器不应清空数据库卷。

## 选择一个入口

| 目标库 | 执行入口 | 操作 |
| --- | --- | --- |
| 全新空 schema | [`init.sql`](init.sql) | 创建或选定空的 MySQL schema 后，仅执行此文件，建立 users 和 feedback。记录该库已包含 001、002。 |
| 已有 schema，且尚无 users 和 feedback | [`001-create-users`](migration/2026-10-19-001-create-users.sql)，然后 [`002-create-feedback`](migration/2026-10-19-002-create-feedback.sql) | 核查真实表、约束、数据与迁移历史并完成备份，按顺序各执行一次。 |
| 已有符合 001 的 users，尚无 feedback | [`002-create-feedback`](migration/2026-10-19-002-create-feedback.sql) | 只增加反馈表，保留全部账号数据；不要重跑 init.sql 或 001。 |
| users 和 feedback 都已存在 | 无建表操作 | 核对实际结构与迁移记录，不重跑已应用版本。 |

`init.sql` 是包含 001、002 的最新完整基线；每张表的定义与对应迁移一致。不要在同一个 schema 中既执行完整基线又重放已包含的迁移。已有同名表时脚本会报错；不要改为 `IF NOT EXISTS`、直接重跑、清表或覆盖。先核对已有结构和数据，再另行制定保留数据的变更方案。MySQL DDL 会隐式提交，不能把整个迁移承诺为可回滚事务；执行失败后先检查实际 schema。

在 MySQL 命令行客户端选中目标 schema 后，按上表选择入口，例如新库执行 `source E:/project/virtual-campus/database/init.sql`；已有账号库执行 `source E:/project/virtual-campus/database/migration/2026-10-19-002-create-feedback.sql`。连接凭据由维护者安全提供，不写入仓库或命令历史。执行后检查两张表的 `SHOW CREATE TABLE`、CHECK 约束、主键、`uq_users_student_id` 唯一键、JSON 默认值、反馈外键及 `(user_id,id)` 索引；检查约束在目标 MySQL 版本中必须实际生效。

仓库暂未引入 Flyway 或 Liquibase，也不创建迁移历史表。每个目标实例须在受控变更记录中保存：实例与 schema 标识、所应用版本、脚本 SHA-256、执行时间、执行者、结果及核验摘要。通过最新 `init.sql` 建立的新库也记录 001、002 为已包含，后续不得重放。Compose 已有数据库卷不会重跑初始化，增加反馈表仍须应用 002；不要删除数据卷触发重建。本轮仅提供脚本，尚未向真实 MySQL 实例执行。
