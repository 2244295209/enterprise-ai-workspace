from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import ModelProvider, User
from app.schemas import ModelProviderCreate, ModelProviderOut, ModelProviderUpdate
from app.security import decrypt_secret, encrypt_secret

router = APIRouter(prefix="/api/v1", tags=["模型配置"])


def require_admin(user: User) -> None:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="只有企业管理员可以管理模型配置")


def provider_for_org(db: Session, provider_id: str, user: User) -> ModelProvider:
    item = db.query(ModelProvider).filter(
        ModelProvider.id == provider_id,
        ModelProvider.organization_id == user.organization_id,
    ).first()
    if item is None:
        raise HTTPException(status_code=404, detail="模型配置不存在")
    return item


def apply_default(db: Session, item: ModelProvider, make_default: bool) -> None:
    if make_default:
        db.query(ModelProvider).filter(
            ModelProvider.organization_id == item.organization_id,
            ModelProvider.model_type == item.model_type,
            ModelProvider.id != item.id,
        ).update({ModelProvider.is_default: False})


@router.get("/models", response_model=list[ModelProviderOut])
def list_available_models(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(ModelProvider).filter(
        ModelProvider.organization_id == user.organization_id,
        ModelProvider.enabled.is_(True),
    ).order_by(ModelProvider.is_default.desc(), ModelProvider.name.asc()).all()


@router.get("/admin/models", response_model=list[ModelProviderOut])
def list_model_configs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    return db.query(ModelProvider).filter(
        ModelProvider.organization_id == user.organization_id,
    ).order_by(ModelProvider.created_at.desc()).all()


@router.post("/admin/models", response_model=ModelProviderOut, status_code=201)
def create_model_config(payload: ModelProviderCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    try:
        encrypted = encrypt_secret(payload.api_key)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    item = ModelProvider(
        organization_id=user.organization_id,
        name=payload.name,
        provider=payload.provider,
        api_base_url=str(payload.api_base_url).rstrip("/"),
        model_id=payload.model_id,
        model_type=payload.model_type,
        api_key_encrypted=encrypted,
        enabled=payload.enabled,
        is_default=payload.is_default,
    )
    db.add(item)
    db.flush()
    apply_default(db, item, item.is_default)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/admin/models/{provider_id}", response_model=ModelProviderOut)
def update_model_config(provider_id: str, payload: ModelProviderUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    item = provider_for_org(db, provider_id, user)
    values = payload.model_dump(exclude_unset=True)
    api_key = values.pop("api_key", None)
    if api_key:
        try:
            item.api_key_encrypted = encrypt_secret(api_key)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc))
    for key, value in values.items():
        if key == "api_base_url" and value is not None:
            value = str(value).rstrip("/")
        setattr(item, key, value)
    db.flush()
    apply_default(db, item, item.is_default)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/admin/models/{provider_id}", status_code=204)
def delete_model_config(provider_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    item = provider_for_org(db, provider_id, user)
    db.delete(item)
    db.commit()
    return None


@router.post("/admin/models/{provider_id}/test")
async def test_model_config(provider_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    item = provider_for_org(db, provider_id, user)
    if item.model_type != "chat":
        raise HTTPException(status_code=400, detail="当前测试接口仅支持对话模型")
    try:
        api_key = decrypt_secret(item.api_key_encrypted)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    url = item.api_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": item.model_id,
        "messages": [{"role": "user", "content": "Reply with OK."}],
        "max_tokens": 8,
        "stream": False,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=8.0)) as client:
            response = await client.post(url, json=payload, headers={"Authorization": f"Bearer {api_key}"})
        if response.is_success:
            data = response.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            return {"success": True, "model": item.model_id, "response_preview": str(content)[:120]}
        return {"success": False, "status_code": response.status_code, "message": "模型服务返回错误，请检查 API 地址、模型 ID 和密钥"}
    except httpx.TimeoutException:
        return {"success": False, "message": "连接模型服务超时"}
    except httpx.RequestError:
        return {"success": False, "message": "无法连接模型服务，请检查 API 地址和网络"}
