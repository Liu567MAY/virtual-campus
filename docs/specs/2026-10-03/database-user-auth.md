# 用户账号与认证数据库设计

- 日期：2026-10-03
- 状态：2026-10-04 用户确认 MySQL 版设计；待明确开工指令
- 本轮边界：只形成 spec；不编写建表或迁移 SQL，不连接或修改数据库。
- 目标数据库：MySQL 8.0.16 或更高版本，InnoDB，utf8mb4；实施前核实目标实例版本与严格 SQL 模式。
- 后续阶段的新 spec 存放在主项目 docs/specs/YYYY-MM-DD/，保留本文件作为本阶段历史记录。

## 1. 依据、现状与范围

本轮用户已确认：账号真实持久化；学号是不可重复的登录账号，完整匹配 ^27[0-9]{8}$；注册必填学号、密码、昵称，数据库只存密码哈希；专业、入学年份、兴趣可选；首次登录直接进入校园；功能为注册、登录、退出登录、个人资料查询和修改。

已阅读主项目 AGENTS.md、README.md、原《3D虚拟校园 Alpha 版本需求文档》、docs/项目理解与开发建议.md、docs/database.md、database/，以及 2026-10-03 的数据库、后端和前端协作提示词。原需求文档中的 users 草图使用 avatar_url、interest、created_time，缺少学号、密码哈希和更新时间；其 Token 设想与“暂缓完整认证”的旧建议均是历史背景，以本轮确认的需求为准。2026-10-03 的协作提示词提供三端共同的字段和接口默认值，但其中 PostgreSQL 选型已被用户本次 MySQL 指示取代；其中“随后实施 SQL”的旧安排也已被本轮仅做 spec 的指令取代。

仓库现状：database/init.sql 只有占位注释，database/migration/ 只有 .gitkeep，docs/database.md 尚为 TODO。后端位于主项目 backend/virtualCampus，使用 Java 17、Spring Boot 3.5.16、MyBatis-Plus 3.5.17；当前依赖仍是 PostgreSQL 驱动，启动类排除了 DataSourceAutoConfiguration，尚无用户实体、认证配置或迁移框架。实施阶段须将后端数据源和驱动与 MySQL 对齐，不沿用原提示词的 PostgreSQL 类型。可试玩校园在整合工作副本，本 spec 不修改该工作副本。仓库文件状态不代表任何现存 MySQL 实例的真实 schema，实施前仍须检查目标库。

本阶段数据库对象只设计 users。一切头像/角色、建筑、AI 对话、反馈、社交及用户行为数据留给后续阶段；将来业务表需要关联用户时引用 users.id。本轮也不增加账号删除、密码重置、邮件验证或角色权限。

## 2. 字段字典

表名为 users，放入实施时指定的 MySQL 数据库，使用 InnoDB 和 utf8mb4。字段名固定为 snake_case，不沿用旧草图的 interest 或 created_time。

| 字段 | MySQL 类型 | 空值、默认值与约束建议 | 依据与语义 |
| --- | --- | --- | --- |
| id | BIGINT AUTO_INCREMENT | 主键；自动生成；无客户端默认值 | 使用有符号 BIGINT 作为稳定内部关联键；正常注册不可指定 ID。API 对外转为字符串，避免浏览器整数精度问题。 |
| student_id | VARCHAR(10) | NOT NULL；唯一；完整匹配 ^27[0-9]{8}$ | 学号是登录账号和自然唯一键。按字符串保存以保留格式；不转数字、不自动补位；注册和登录都拒绝首尾空白。 |
| password_hash | VARCHAR(255) | NOT NULL；非空；无默认值 | 只接收后端 PasswordEncoder 生成的带盐单向哈希。数据库不能可靠辨认“是否为哈希”，因此不能用数据库约束代替编码、校验和保密责任。 |
| nickname | VARCHAR(32) | NOT NULL；去除首尾空白后长度 1–32 | 注册必填，拒绝全空白。后端按相同规则规范化再写入；数据库兜底拒绝空白昵称。32 是三端协作提示词的工程默认。 |
| major | VARCHAR(100) | 可为 NULL；非空值去除首尾空白后长度 1–100 | 选填；未填写和清空时存 NULL，不用空字符串表示“未填”。100 是工程默认。 |
| admission_year | SMALLINT | 可为 NULL；非空时 1900–2100 | 选填，独立于学号前缀，不从学号推算。该工程范围已随本阶段设计获得认可。 |
| interests | JSON | NOT NULL；默认空数组 []；根值必须为 JSON 数组 | 使用 MySQL JSON 表达字符串数组，默认值采用表达式形式；后端验证每个元素为字符串并规范化。不沿用旧草图的 {interest: [...]} 对象结构。 |
| created_at | DATETIME(3) | NOT NULL；默认当前时间 | 创建时间，统一按 UTC 写入和读取；API 输出带 UTC 时区的 ISO 8601。 |
| updated_at | DATETIME(3) | NOT NULL；默认当前时间 | 初始值等于创建时间；成功修改资料时由后端更新，统一按 UTC 处理。 |

密码原文仅在注册或登录请求的受控处理过程中使用，不进入 users 的任何字段、种子数据、日志或响应。哈希列不绑定特定算法前缀，方便未来升级 PasswordEncoder。interests 的 JSON 结构只在数据库约束根数组类型；字符串元素、空白和长度由后端输入校验负责，具体数量上限由后端 spec 与前端统一。MySQL DATETIME 不携带时区，连接与应用写入、读取都必须使用 UTC，API 再明确输出 UTC 时间。

## 3. 约束与索引

1. id 为 MySQL 的 PRIMARY KEY；student_id 建立名为 uq_users_student_id 的 UNIQUE KEY。学号唯一键是并发重复注册的最终防线，后端应按该键冲突返回重复学号错误，不能只依靠“先查询再插入”。
2. 检查约束建议如下，均需在 MySQL 8.0.16+ 中启用实际执行的 CHECK；NOT NULL 与 CHECK 同时使用，使必填项没有空值漏洞。学号采用 REGEXP_LIKE 和首尾锚点完整校验，VARCHAR(10) 限制列宽；应用必须先验证原始输入，避免任何写入前的隐式截断或规范化改变学号。

| 建议名称 | 判定语义 |
| --- | --- |
| ck_users_student_id_format | REGEXP_LIKE 判定 student_id 完整匹配 ^27[0-9]{8}$。 |
| ck_users_password_hash_nonblank | password_hash 去除两端普通空格后至少有 1 个字符；此约束不能证明内容确为哈希。 |
| ck_users_nickname_nonblank | nickname 去除两端普通空格后至少有 1 个字符；列类型限制最多 32 字符。 |
| ck_users_major_nonblank | major 为 NULL，或去除两端普通空格后至少有 1 个字符；列类型限制最多 100 字符。 |
| ck_users_admission_year_range | admission_year 为 NULL，或在 1900–2100 闭区间。 |
| ck_users_interests_array | JSON_TYPE(interests) 为 ARRAY。 |

后端还需识别并处理更广的 Unicode 空白；数据库检查是最低防线，不替代请求校验。连接须启用严格 SQL 模式，尤其要避免超长 VARCHAR 输入被截断后再通过校验；不得使用忽略错误的写入方式。
3. InnoDB 主键索引和学号唯一索引足够支持按 id 查询个人资料和按 student_id 登录/查重。不再为这两列建立重复索引。现阶段没有按昵称、专业、兴趣或创建时间搜索/排序的已确认需求，暂不增加这些索引或 JSON 的派生索引。
4. student_id、id、created_at 不允许通过个人资料修改；password_hash 不进入普通资料修改接口。用户资料 PATCH 只涉及 nickname、major、admission_year、interests。

## 4. 认证相关表的决定

采用已认可的 Spring Security 标准 HttpSession：浏览器通过 HttpOnly Cookie 维持会话，退出时由服务端使会话失效；写请求保留 CSRF 防护。账号记录在 MySQL users 中，会话由当前 Spring Boot 实例管理。本阶段允许服务重启使已有会话失效，但用户可凭数据库中保留的学号和哈希重新登录。

因此目前不设计 token、refresh token、会话、JWT 黑名单或权限角色表，也不为“退出登录”增加 users 字段。若以后需要多实例共享会话、跨重启保留会话、设备管理或长期令牌，再单独设计 Spring Session 存储或相应认证表；不提前占用本阶段 schema。后端和前端 spec 必须与此认证方式保持一致。

## 5. 初始化、迁移与持久化方案

本轮不生成 SQL。待用户明确要求开工后，预定把 users 的版本化变更放入主项目 database/migration/2026-10-03-001-create-users.sql，并维护 database/init.sql 作为全新 MySQL 数据库的初始化入口。两种入口生成的 users schema 必须一致，但针对同一个库只选一种入口，不能先执行初始化又重复执行同一建表迁移。

- **全新数据库**：对空的 MySQL 数据库，由维护者受控执行 init.sql；记录其已包含版本 2026-10-03-001。不依赖服务启动时自动运行脚本。
- **已有数据库**：先只读盘点真实表、约束、数据与迁移历史并备份；确认 users 不存在或与目标 schema 的差异后，再由维护者执行一次版本化迁移。若已有同名表或部分字段，应停止并制定数据保留方案，不盲目重建、清表、覆盖或用 IF NOT EXISTS 掩盖结构冲突。迁移执行应遇错停止，逐步核验并记录已应用版本。
- **MySQL DDL 特性**：InnoDB 的单条 DDL 可具备原子性，但建表和改表会隐式提交，不能把整份迁移脚本承诺为一个可回滚的事务。失败后应先核对实际 schema，再决定恢复或补做步骤，不直接重跑。
- **验证一致性**：在隔离的新库和隔离的“已有库”路径分别验证两种入口的最终字段、约束、默认值和索引一致；确认重复执行不会悄悄覆盖数据。任何真实库执行均属后续实施，不属于本轮。

当前仓库没有 Flyway/Liquibase，本阶段也不额外创建迁移历史表。实施时应为每个目标库保留受控的变更记录，至少写明数据库实例标识、版本 2026-10-03-001、脚本校验值、执行时间、执行者和结果。通过 init.sql 建立的新库记录为已经包含该基线版本，后续迁移不得重放 create-users；若以后引入迁移框架，先核对 schema 并以该版本为基线。版本记录方式与首次部署步骤须在实施交付中明确。

MySQL 的 PRIMARY KEY 和 UNIQUE KEY 本身提供索引；JSON 空数组默认值须写为表达式，CHECK 约束须由目标版本实际执行，见文末参考。

## 6. 后端映射与接口约定

后端接续主项目 backend/virtualCampus 的 com.virtualcampus 包。实施阶段须恢复数据源自动配置，将现有 PostgreSQL 驱动与连接配置改为 MySQL，并加入与 Spring Boot 版本兼容的 Spring Security；本轮不修改后端代码。

| 数据库 | Java / API 约定 |
| --- | --- |
| id BIGINT | Java Long；JSON User.id 为十进制字符串。客户端提交的 userId 不作为当前用户身份依据。 |
| student_id | Java String；API studentId，注册/登录校验完整格式，个人资料中只读。 |
| password_hash | Java String，仅实体/持久层内部；由标准 PasswordEncoder 生成及校验，不序列化至 User DTO。 |
| nickname、major | Java String；major 可为 null。昵称保存前去首尾空白；major 空白输入规范化为 null。 |
| admission_year SMALLINT | Java Short 或经明确转换的 Integer；API admissionYear 为数字或 null。 |
| interests JSON | Java List<String>；API interests 为字符串数组，未填为空数组。MyBatis-Plus 须明确配置并验证 MySQL JSON 类型处理，不能把 JSON 文本误当普通 VARCHAR。 |
| created_at、updated_at | Java LocalDateTime 按 UTC 约定映射，或使用显式转换器转为时间点；连接会话固定 UTC，API createdAt、updatedAt 输出带 Z 的 ISO 8601 字符串。 |

注册仅要求 studentId、password、nickname；专业、年份、兴趣可后补，首次登录不以资料完整度拦截。密码输入必须非空，不能静默截断；具体长度上限与所选 PasswordEncoder 一起在后端 spec 固定并同步前端。登录按 student_id 查单个用户并使用 PasswordEncoder 校验；注册插入依赖唯一键处理并发冲突。资料更新只允许 nickname、major、admissionYear、interests，未提交字段保持原值；major/admissionYear 可用 null 清空，interests 用 [] 清空。只有资料确实更新成功时用 UTC 数据库当前时间维护 updated_at，created_at 保持不变。本阶段不增加自动更新时间子句或触发器；若以后允许服务外直接更新 users，须同时明确维护 updated_at 的责任。后端不得将密码或哈希、会话标识写入响应或日志。

三端提示词建议的接口为注册、登录、退出、当前用户查询和当前用户修改，使用会话和 CSRF；详细 HTTP 路径、响应码及校验长度由后端 spec 固定。本数据库 spec 约定数据语义，不把尚未实施的接口宣称已可用。

## 7. 验收标准

**本轮文档验收**：本文件位于主项目指定日期目录；准确区分已确认需求与工程默认；包含九字段字典、约束、索引、认证表决策、初始化/迁移双入口、后端映射和验证矩阵；不触碰 SQL、真实数据库或其他工作副本。

**实施阶段验收，当前均未执行**：

1. 目标实例确认为 MySQL 8.0.16+，使用 InnoDB、utf8mb4 和严格 SQL 模式；新库初始化与已有库迁移分别得到同一 users schema。通过实际元数据核对主键、学号唯一键、已执行的检查约束和默认值，不丢失已有数据。
2. 有效学号可注册并在新会话重新登录；错误前缀、长度、非数字字符、首尾空白、重复学号均被拒绝；并发重复注册最终只能有一条记录。
3. 必填项缺失、空白昵称被拒绝；选填项缺省后 major/admission_year 为 NULL、interests 为 []；非法年份或非数组 JSON 根值被拒绝，兴趣的非字符串元素被后端拒绝。
4. 数据库中的 password_hash 不等于明文密码，标准 PasswordEncoder 校验成功；任何用户资料响应不含 password_hash。资料修改不能改变 id/student_id/created_at，成功修改后 updated_at 更新。
5. 刷新页面后有效会话仍可查询本人；退出使服务端会话失效；服务重启后即使旧会话失效，账号仍能从 MySQL 再次登录。不能用仅前端存储充当账号持久化验收。
6. 不创建本阶段以外的业务表或额外认证表；检查实际索引不存在与主键/学号唯一约束重复的副本。

## 8. 已认可设计与实施前核对

1. **认证**：HttpSession + HttpOnly Cookie + CSRF，单实例内存会话；重启后重新登录可接受。若以后需要跨重启/多实例保留会话，另起阶段调整。
2. **字段边界**：昵称 1–32、专业 1–100、入学年份 1900–2100；学号规则和必填/选填语义按本文件执行。
3. **兴趣输入**：API 只接收字符串数组，空数组表示未填；标签数量、单项长度和去重规则由后端/前端共同写入对应 spec，不在数据库层臆造独立规则。
4. **实施前核对**：确认实际 MySQL 版本、SQL 模式、连接时区和现有 schema；将后端驱动及数据源配置与 MySQL 对齐。现有项目资料和后端依赖仍指向 PostgreSQL，本轮只修订数据库 spec，其他文件留待明确开工后协调。

在用户明确要求开工之前，不创建实施 SQL，不执行数据库变更。

## 参考

- MySQL CHECK 约束与 8.0.16 生效边界：https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html
- MySQL JSON 表达式默认值：https://dev.mysql.com/doc/refman/8.0/en/data-type-defaults.html
- MySQL JSON 类型判定：https://dev.mysql.com/doc/refman/8.0/en/json-attribute-functions.html
- MySQL 正则表达式锚点：https://dev.mysql.com/doc/refman/8.0/en/regexp.html
- MySQL DATETIME 与 TIMESTAMP：https://dev.mysql.com/doc/refman/8.0/en/datetime.html
- MySQL DDL 原子性与隐式提交：https://dev.mysql.com/doc/refman/8.0/en/atomic-ddl.html
- MySQL 严格模式与 VARCHAR 截断：https://dev.mysql.com/doc/refman/8.0/en/char.html
- Spring Security 6.5 会话管理：https://docs.spring.io/spring-security/reference/6.5/servlet/authentication/session-management.html
