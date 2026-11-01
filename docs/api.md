# API

当前用户系统接口以 [2026-10-19 后端实施契约](specs/2026-10-19/backend-user-auth.md) 为准，替代 10-03 草案的待确认状态。

- `GET /api/auth/csrf`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/users/me`
- `PATCH /api/users/me`

采用 HttpSession + HttpOnly Cookie + CSRF，成功返回 `{code:"OK",message,data}`。字段、校验与错误码见当前契约；启动说明见 [后端 README](../backend/virtualCampus/README.md)。

校园业务接口见 [2026-10-19 建筑目录与体验反馈契约](specs/2026-10-19/backend-campus-feedback.md)：

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/buildings` | 当前场景的 26 个建筑目录 |
| GET | `/api/buildings/{id}` | 按场景 ID 查询建筑详情 |
| POST | `/api/feedback` | 将当前用户的评分及文字反馈保存到 MySQL |
| GET | `/api/feedback/me` | 当前用户反馈记录，支持 `beforeId` 与 `limit` 游标分页 |

以上四个接口要求已登录；POST 同样需要 CSRF。建筑简介和图片尚无可靠来源，返回 null / []；详情不提供推断的门口坐标。反馈接口需要数据库迁移 `2026-10-19-002`。

原 `GET /api/test` 继续返回 `{"message":"backend running"}`，不代表数据库联调结果。AI 学长问答待 FastAPI 聊天接口和契约就绪后接入。
