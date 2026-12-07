import hashlib
import mimetypes
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import AgentTask, Artifact, ArtifactVersion, User, new_id

router = APIRouter(prefix="/api/v1", tags=["项目产物"])

MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_FILES_PER_SCAN = 500
IGNORED_DIRS = {".git", ".openhands", "__pycache__", "node_modules", ".venv"}
ALLOWED_SUFFIXES = {
    ".pdf", ".docx", ".xlsx", ".xls", ".csv", ".txt", ".md",
    ".html", ".htm", ".json", ".png", ".jpg", ".jpeg", ".gif",
    ".webp", ".svg", ".zip", ".pptx", ".ppt", ".py", ".js",
    ".ts", ".css", ".sql", ".xml",
}


def task_workspace(task: AgentTask) -> Path:
    root = Path(get_settings().openhands_workspace_root).expanduser().resolve()
    workspace = (root / task.organization_id / task.project_id / task.id).resolve()
    if not workspace.is_relative_to(root):
        raise HTTPException(status_code=400, detail="任务工作目录无效")
    return workspace


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sync_task_artifacts(db: Session, task: AgentTask) -> None:
    if task.status != "completed":
        return
    workspace = task_workspace(task)
    if not workspace.is_dir():
        return
    seen = 0
    for path in workspace.rglob("*"):
        if seen >= MAX_FILES_PER_SCAN:
            break
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(workspace)
        if any(part.startswith(".") or part in IGNORED_DIRS for part in relative.parts):
            continue
        if path.suffix.lower() not in ALLOWED_SUFFIXES:
            continue
        try:
            resolved = path.resolve(strict=True)
            if not resolved.is_relative_to(workspace) or resolved.is_symlink():
                continue
            size = resolved.stat().st_size
            if size > MAX_FILE_SIZE:
                continue
            checksum = file_digest(resolved)
        except (OSError, RuntimeError):
            continue
        seen += 1
        relative_path = relative.as_posix()
        artifact = db.query(Artifact).filter(
            Artifact.task_id == task.id, Artifact.relative_path == relative_path,
            Artifact.organization_id == task.organization_id, Artifact.owner_id == task.owner_id,
        ).first()
        mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if artifact is None:
            artifact = Artifact(
                id=new_id(), organization_id=task.organization_id, project_id=task.project_id,
                task_id=task.id, owner_id=task.owner_id, name=path.name,
                relative_path=relative_path, mime_type=mime_type, size=size, checksum=checksum,
                version_number=1,
            )
            db.add(artifact)
            db.flush()
            db.add(ArtifactVersion(
                id=new_id(), artifact_id=artifact.id, version_number=1,
                checksum=checksum, size=size,
            ))
        elif artifact.checksum != checksum:
            number = artifact.version_number + 1
            artifact.name, artifact.mime_type = path.name, mime_type
            artifact.size, artifact.checksum = size, checksum
            artifact.version_number = number
            db.add(ArtifactVersion(
                id=new_id(), artifact_id=artifact.id, version_number=number,
                checksum=checksum, size=size,
            ))
    db.commit()


def owned_artifact(db: Session, artifact_id: str, user: User) -> Artifact:
    artifact = db.query(Artifact).filter(
        Artifact.id == artifact_id, Artifact.organization_id == user.organization_id,
        Artifact.owner_id == user.id,
    ).first()
    if artifact is None:
        raise HTTPException(status_code=404, detail="产物不存在")
    return artifact


@router.get("/tasks/{task_id}/artifacts")
def list_task_artifacts(task_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.query(AgentTask).filter(
        AgentTask.id == task_id, AgentTask.organization_id == user.organization_id,
        AgentTask.owner_id == user.id,
    ).first()
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    sync_task_artifacts(db, task)
    artifacts = db.query(Artifact).filter(
        Artifact.task_id == task.id, Artifact.organization_id == user.organization_id,
        Artifact.owner_id == user.id,
    ).order_by(Artifact.updated_at.desc()).all()
    return [{
        "id": item.id, "task_id": item.task_id, "name": item.name,
        "relative_path": item.relative_path, "mime_type": item.mime_type,
        "size": item.size, "version_number": item.version_number,
        "updated_at": item.updated_at.isoformat(),
    } for item in artifacts]


@router.get("/artifacts/{artifact_id}/versions")
def list_artifact_versions(artifact_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artifact = owned_artifact(db, artifact_id, user)
    versions = db.query(ArtifactVersion).filter(
        ArtifactVersion.artifact_id == artifact.id
    ).order_by(ArtifactVersion.version_number.desc()).all()
    return [{
        "id": item.id, "version_number": item.version_number,
        "size": item.size, "checksum": item.checksum,
        "created_at": item.created_at.isoformat(),
    } for item in versions]


@router.get("/artifacts/{artifact_id}/download")
def download_artifact(artifact_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artifact = owned_artifact(db, artifact_id, user)
    task = db.query(AgentTask).filter(
        AgentTask.id == artifact.task_id, AgentTask.organization_id == user.organization_id,
        AgentTask.owner_id == user.id,
    ).first()
    if task is None:
        raise HTTPException(status_code=404, detail="产物不存在")
    workspace = task_workspace(task)
    path = (workspace / artifact.relative_path).resolve()
    if not path.is_relative_to(workspace) or not path.is_file() or path.is_symlink():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(path, media_type=artifact.mime_type, filename=artifact.name)
