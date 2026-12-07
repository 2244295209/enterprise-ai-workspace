import asyncio
from pathlib import Path

from app import agent_runtime
from app.models import AgentTask
from app.schemas import AgentTaskCreate


def test_agent_task_schema_requires_prompt_and_title():
    payload = AgentTaskCreate(title="销售分析", prompt="分析最近三个月销售趋势")
    assert payload.title == "销售分析"
    assert payload.conversation_id is None


def test_agent_task_table_is_organization_and_owner_scoped():
    table = AgentTask.__table__
    assert {"organization_id", "project_id", "owner_id", "runtime_conversation_id"} <= set(table.columns.keys())
    assert any(index.name == "ix_agent_tasks_status" for index in table.indexes)


def test_openhands_adapter_starts_docker_sandbox_with_task_budget(monkeypatch):
    captured = {}

    class FakeResponse:
        status_code = 201

        @staticmethod
        def json():
            return {"id": "runtime-conversation-123"}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, json, headers):
            captured.update({"url": url, "payload": json, "headers": headers})
            return FakeResponse()

    monkeypatch.setattr(agent_runtime.httpx, "AsyncClient", lambda **_kwargs: FakeClient())
    monkeypatch.setattr(agent_runtime.get_settings(), "openhands_api_key", "test-session-key")
    runtime_id = asyncio.run(agent_runtime.start_agent_conversation(
        task_id="task-123",
        prompt="Create a report",
        model_id="deepseek-chat",
        model_api_key="sk-test-secret",
        base_url="https://api.example.test/v1",
        workspace=Path("/workspace/org/project/task-123"),
    ))

    assert runtime_id == "runtime-conversation-123"
    assert captured["headers"]["X-Session-API-Key"] == "test-session-key"
    assert captured["payload"]["conversation_runtime"] == "docker"
    assert captured["payload"]["container"] == {"memory": "2g", "cpus": 1.0, "browser": False}
    assert captured["payload"]["workspace"]["working_dir"] == "/workspace/org/project/task-123"
    assert captured["payload"]["initial_message"]["run"] is True
    assert captured["payload"]["agent"]["llm"]["api_key"] == "sk-test-secret"
