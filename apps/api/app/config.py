from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Enterprise AI Workspace"
    app_env: str = "development"
    database_url: str = "postgresql+psycopg://workspace:workspace_dev_password@localhost:5432/workspace"
    jwt_secret: str = "development-only-change-me"
    bootstrap_admin_key: str = ""
    model_encryption_key: str = ""
    jwt_access_token_expire_minutes: int = 60
    litellm_base_url: str = "http://localhost:4000"
    litellm_api_key: str = ""
    agent_engine: str = "openhands"
    openhands_base_url: str = "http://localhost:3000"
    openhands_api_key: str = ""
    openhands_workspace_root: str = "../data/agent-workspaces"
    openhands_workspace_mount_root: str = "/workspace"
    openhands_task_max_budget_usd: float = 2.0
    file_storage_root: str = "./data/files"
    model_config = SettingsConfigDict(env_file="../../.env", extra="ignore", case_sensitive=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
