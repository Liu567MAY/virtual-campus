# Virtual Campus

# 项目想法暂时超过本人能力，暂时搁置


3D virtual campus project with a Vue 3 + Three.js frontend, Spring Boot backend, FastAPI AI service, and supporting database/deployment assets.

## Project Structure

- `frontend/`: Vue 3 + Three.js client
- `backend/virtualCampus/`: Spring Boot business service
- `ai-service/`: FastAPI + LangGraph AI service
- `database/`: schema initialization and migrations
- `assets/`: source art, textures, Blender files, and references
- `deploy/`: deployment configuration
- `docs/`: product, architecture, database, and API documentation

## 当前开发入口

实际校园前端接续 `.worktrees/codex-campus-alpha-integration/frontend/`；根目录 `frontend/` 是早期基础场景，不要混用。业务后端接续根目录 `backend/virtualCampus/`，AI 服务接续根目录 `ai-service/`。

开发顺序、当前验收结果和启动方法见 [开发接管与验收记录](docs/development-status-2026-11-01.md)。当前账号业务使用 MySQL，依据 2026-10-19 的实现契约；历史 PRD 中的 PostgreSQL / pgvector 不代表已经部署。
