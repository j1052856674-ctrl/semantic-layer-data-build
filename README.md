# 语义层统一配置 API

基于 FastAPI 的动态配置 API 服务，实现 YAML 配置的 CRUD、联动同步、AI 安全控制和监控告警。

## 架构

- **FastAPI** + **Pydantic v2** — REST API 框架与数据校验
- **YAML (Git)** 持久化 — 所有配置以 YAML 文件存储，Git 管理版本历史
- **SQLite** 缓存 — 热数据缓存，加速查询
- **filelock** 并发控制 — 防止多进程写入冲突
- **GitPython** — Git 操作集成（自动 commit、push）

## 目录结构

```
.
├── src/
│   ├── app.py              # FastAPI 应用入口
│   ├── config.py           # 配置常量与目录初始化
│   ├── models/             # Pydantic 数据模型
│   ├── routers/            # API 路由（rules, ontologies, tables, metrics, sync, query, health）
│   ├── services/           # 业务逻辑（config_service, git_service, sync_service, sqlite_service）
│   ├── middleware/         # 中间件（audit_middleware）
│   └── utils/              # 工具（filelock）
├── tests/                  # 测试（82 个，全部通过）
├── data/                   # 数据目录（runtime 生成）
├── requirements.txt
├── main.py                 # 启动入口
└── README.md
```

## 启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

## API 文档

启动后访问：

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API 端点

| 路径 | 标签 | 说明 |
|------|------|------|
| `/api/v1/config/rules` | rules | 规则 CRUD |
| `/api/v1/config/ontologies` | ontologies | 本体 CRUD |
| `/api/v1/config/tables` | tables | 表配置 CRUD |
| `/api/v1/config/metrics` | metrics | 指标 CRUD |
| `/api/v1/config/sync` | sync | 联动同步 |
| `/api/v1/config/health` | health | 健康检查 |
| `/api/v1/query` | query | 查询接口 |

## 测试

```bash
pytest tests/ -v
```

当前 82 个测试全部通过，覆盖模型验证、服务层、路由、集成测试和审计中间件。