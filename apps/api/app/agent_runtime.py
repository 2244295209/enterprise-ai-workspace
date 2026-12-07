from pathlib import Path
from typing import Any

import httpx

from app.config import get_settings


class AgentRuntimeError(RuntimeError):
    pass


def _client_headers() -> dict[str, str]:
    settings = get_settings()
    if not settings.openhands_api_key:
        raise AgentRuntimeError("OpenHands Agent Server 未配置访问密钥")
    return {"X-Session-API-Key": settings.openhands_api_key}


async def start_agent_conversation(
    *,
    task_id: str,
    prompt: str,
    model_id: str,
    model_api_key: str,
    base_url: str,
    workspace: Path,
) -> str:
    settings = get_settings()
    headers = _client_headers()
    payload: dict[str, Any] = {
        "agent": {
            "kind": "Agent",
            "llm": {
                "usage_id": f"enterprise-workspace-{task_id}",
                "model": f"openai/{model_id}",
                "api_key": model_api_key,
                "base_url": base_url,
            },
            "tools": [{"name": "terminal"}, {"name": "file_editor"}],
        },
        "workspace": {"working_dir": str(workspace)},
        "conversation_runtime": "docker",
        "container": {"memory": "2g", "cpus": 1.0, "browser": False},
        "initial_message": {
            "role": "user",
            "content": [{"type": "text", "text": prompt}],
            "run": True,
        },
        "max_budget_per_run": settings.openhands_task_max_budget_usd,
    }
    endpoint = settings.openhands_base_url.rstrip("/") + "/api/conversations"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=8.0)) as client:
            response = await client.post(endpoint, json=payload, headers=headers)
    except httpx.RequestError as exc:
        raise AgentRuntimeError("无法连接 OpenHands Agent Server，请检查服务地址和网络") from exc
    if response.status_code not in (200, 201):
        raise AgentRuntimeError(f"OpenHands 创建任务失败（HTTP {response.status_code}），请检查 Agent Server 配置")
    try:
        conversation_id = response.json().get("id")
    except ValueError as exc:
        raise AgentRuntimeError("OpenHands 返回了无法识别的任务响应") from exc
    if not conversation_id:
        raise AgentRuntimeError("OpenHands 未返回执行会话 ID")
    return str(conversation_id)


async def inspect_agent_conversation(conversation_id: str) -> tuple[str, str, str]:
    settings = get_settings()
    headers = _client_headers()
    base = settings.openhands_base_url.rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=5.0)) as client:
            response = await client.get(f"{base}/api/conversations/{conversation_id}", headers=headers)
            response.raise_for_status()
            data = response.json()
            execution_status = str(data.get("execution_status", "unknown"))
            result = ""
            error = ""
            if execution_status == "finished":
                final_response = await client.get(
                    f"{base}/api/conversations/{conversation_id}/agent_final_response",
                    headers=headers,
                )
                if final_response.is_success:
                    result = str(final_response.json().get("response", ""))
            elif execution_status in ("error", "stuck"):
                error = "Agent 执行失败或进入异常停滞状态，请检查 OpenHands 执行日志。"
            return execution_status, result, error
    except (httpx.RequestError, httpx.HTTPStatusError, ValueError):
        raise AgentRuntimeError("暂时无法读取 OpenHands 任务状态，请稍后重试")
