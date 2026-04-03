import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.attachment import Attachment
from app.models.user import User
from app.schemas.report import AttachmentOut

router = APIRouter(prefix="/upload", tags=["文件上传"])

ALLOWED_EXTENSIONS = {
    "jpg", "jpeg", "png", "gif",
    "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx",
    "zip", "rar",
}


def _get_extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


@router.post("", response_model=AttachmentOut)
async def upload_file(
    file: UploadFile,
    report_type: str = "daily",
    report_id: int = 0,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ext = _get_extension(file.filename or "")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: .{ext}")

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过限制(20MB)")

    # 保存到本地（后续可替换为 OSS）
    upload_dir = Path(settings.UPLOAD_DIR) / report_type
    upload_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = upload_dir / filename
    with open(filepath, "wb") as f:
        f.write(content)

    file_url = f"/uploads/{report_type}/{filename}"

    attachment = Attachment(
        report_type=report_type,
        report_id=report_id,
        user_id=user.id,
        filename=filename,
        original_name=file.filename or filename,
        file_size=len(content),
        file_type=ext,
        file_url=file_url,
    )
    db.add(attachment)
    await db.flush()
    await db.refresh(attachment)
    return AttachmentOut.model_validate(attachment)


@router.put("/{attachment_id}/bindreport")
async def bind_attachment_to_report(
    attachment_id: int,
    report_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    att = await db.get(Attachment, attachment_id)
    if not att or att.user_id != user.id:
        raise HTTPException(status_code=404, detail="附件不存在")
    att.report_id = report_id
    await db.flush()
    return {"message": "绑定成功"}
