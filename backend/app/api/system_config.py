from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.system import SystemConfig
from app.models.user import User

router = APIRouter(prefix="/system-config", tags=["系统配置"])


@router.get("")
async def get_all_configs(
    _: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """获取所有配置项（返回 dict）"""
    result = await db.execute(select(SystemConfig))
    configs = result.scalars().all()
    return {c.key: c.value for c in configs}


@router.get("/{key}")
async def get_config_by_key(
    key: str,
    _: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """获取单个配置值"""
    result = await db.execute(
        select(SystemConfig).where(SystemConfig.key == key)
    )
    config = result.scalar_one_or_none()
    if config is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"配置项 '{key}' 不存在")
    return {"key": config.key, "value": config.value, "description": config.description}


@router.put("")
async def batch_update_configs(
    data: dict[str, str],
    _: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """批量更新配置（逐个 upsert）"""
    for key, value in data.items():
        result = await db.execute(
            select(SystemConfig).where(SystemConfig.key == key)
        )
        config = result.scalar_one_or_none()
        if config:
            config.value = value
        else:
            db.add(SystemConfig(key=key, value=value))
    await db.flush()
    return {"detail": "配置已更新", "updated_keys": list(data.keys())}
