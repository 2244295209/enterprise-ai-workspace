from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import init_db
from app.routes import artifacts, auth, models, tasks, workspace

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", description="企业级持续上下文 AI Agent 工作平台 API")
app.include_router(auth.router)
app.include_router(workspace.router)
app.include_router(models.router)
app.include_router(tasks.router)
app.include_router(artifacts.router)

@app.on_event("startup")
def startup() -> None:
    if settings.app_env == "development":
        init_db()

app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "tauri://localhost", "http://tauri.localhost"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/health", tags=["系统"])
async def health():
    return {"status": "ok", "service": "api", "version": "0.1.0"}

@app.get("/api/v1/system/info", tags=["系统"])
async def system_info():
    return {"name": settings.app_name, "environment": settings.app_env, "agent_engine": settings.agent_engine, "features": {"projects": "persisted", "persistent_conversations": "persisted", "agent_tasks": "openhands-docker-sandbox", "artifacts": "persisted-versioned", "model_gateway": "openai-compatible"}}
