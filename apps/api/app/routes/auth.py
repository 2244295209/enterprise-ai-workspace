import hmac

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import Organization, User
from app.schemas import BootstrapRequest, LoginRequest, TokenOut, UserOut
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/v1/auth", tags=["认证"])


@router.post("/bootstrap", response_model=TokenOut)
def bootstrap(payload: BootstrapRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    if not settings.bootstrap_admin_key or not hmac.compare_digest(payload.bootstrap_key, settings.bootstrap_admin_key):
        raise HTTPException(status_code=403, detail="初始化密钥无效")
    if db.query(User).first():
        raise HTTPException(status_code=409, detail="系统已初始化，请联系管理员")
    org = Organization(name=payload.organization_name)
    db.add(org)
    db.flush()
    user = User(organization_id=org.id, email=payload.email.lower(), display_name=payload.display_name, password_hash=hash_password(payload.password), is_admin=True)
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenOut(access_token=create_access_token(user.id, user.organization_id), user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="邮箱或密码错误")
    return TokenOut(access_token=create_access_token(user.id, user.organization_id), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
