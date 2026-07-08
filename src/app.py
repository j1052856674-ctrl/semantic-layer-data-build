from fastapi import FastAPI
from src.routers import rules, ontologies, tables, metrics, sync, query, health, feedback, relationships
from src.middleware.audit_middleware import AuditMiddleware

app = FastAPI(title="语义层统一配置 API", version="4.0.0")

# 注册中间件
app.add_middleware(AuditMiddleware)

# 注册路由
app.include_router(rules.router, prefix="/api/v1/config", tags=["rules"])
app.include_router(ontologies.router, prefix="/api/v1/config", tags=["ontologies"])
app.include_router(tables.router, prefix="/api/v1/config", tags=["tables"])
app.include_router(metrics.router, prefix="/api/v1/config", tags=["metrics"])
app.include_router(sync.router, prefix="/api/v1/config", tags=["sync"])
app.include_router(query.router, prefix="/api/v1/query", tags=["query"])
app.include_router(health.router, prefix="/api/v1/config", tags=["health"])
app.include_router(feedback.router, prefix="/api/v1", tags=["feedback"])
app.include_router(relationships.router, prefix="/api/v1", tags=["relationships"])