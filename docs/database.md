# Database Design

本阶段业务数据库采用 MySQL，依据 [2026-10-03 数据库 spec（10-04 确认）](specs/2026-10-03/database-user-auth.md)。`users` 字段沿用该 spec；新增 `feedback` 表关联 `users.id`，映射与字段见 [2026-10-19 建筑目录与体验反馈契约](specs/2026-10-19/backend-campus-feedback.md#5-数据库映射与迁移)。建筑目录采用应用内 JSON，暂不建建筑表。

初始化、迁移版本与持久化方式见 [database/README.md](../database/README.md)，运行配置见 [后端 README](../backend/virtualCampus/README.md)。真实数据库迁移尚未执行。
