from typing import List, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User, UserRole

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的认证凭证")
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的认证凭证")
    result = await db.execute(select(User).where(User.id == int(user_id), User.is_active == True))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在或已禁用")
    return user


async def get_current_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理员权限")
    return user


async def get_current_leader(user: User = Depends(get_current_user)) -> User:
    """允许 leader / manager / admin 角色"""
    allowed = {UserRole.LEADER, UserRole.MANAGER, UserRole.ADMIN}
    if user.role not in allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要团队主管及以上权限")
    return user


async def get_current_manager(user: User = Depends(get_current_user)) -> User:
    """允许 manager / admin 角色"""
    allowed = {UserRole.MANAGER, UserRole.ADMIN}
    if user.role not in allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要部门经理及以上权限")
    return user


def is_leader_or_above(user: User) -> bool:
    """检查是否是组长及以上角色"""
    return user.role in {UserRole.LEADER, UserRole.MANAGER, UserRole.ADMIN}


def is_manager_or_above(user: User) -> bool:
    """检查是否是经理及以上角色"""
    return user.role in {UserRole.MANAGER, UserRole.ADMIN}


async def get_visible_user_ids(
    db: AsyncSession,
    current_user: User,
    include_self: bool = True
) -> Optional[List[int]]:
    """
    获取当前用户可以查看的用户ID列表
    - admin/manager: 返回None表示可以查看所有人
    - leader: 返回同团队的用户ID
    - employee: 只返回自己的ID
    """
    if current_user.role == UserRole.ADMIN:
        return None  # 可查看所有人
    
    if current_user.role == UserRole.MANAGER:
        return None  # 经理也可查看所有人
    
    if current_user.role == UserRole.LEADER:
        # 组长查看本团队成员
        if current_user.team_id:
            result = await db.execute(
                select(User.id).where(
                    User.team_id == current_user.team_id,
                    User.is_active == True
                )
            )
            user_ids = [row[0] for row in result.all()]
            return user_ids
        else:
            return [current_user.id] if include_self else []
    
    # 普通员工只能查看自己
    return [current_user.id] if include_self else []


async def check_can_view_user(
    db: AsyncSession,
    current_user: User,
    target_user_id: int
) -> bool:
    """检查当前用户是否可以查看目标用户的数据"""
    if current_user.role in {UserRole.ADMIN, UserRole.MANAGER}:
        return True
    
    if current_user.id == target_user_id:
        return True
    
    if current_user.role == UserRole.LEADER and current_user.team_id:
        # 检查目标用户是否在同一团队
        target_user = await db.get(User, target_user_id)
        if target_user and target_user.team_id == current_user.team_id:
            return True
    
    return False


async def check_can_assign_task(
    db: AsyncSession,
    current_user: User,
    target_user_id: Optional[int] = None
) -> bool:
    """检查当前用户是否可以分配任务"""
    # 只有leader及以上可以分配任务
    if not is_leader_or_above(current_user):
        return False
    
    if target_user_id is None:
        return True
    
    # admin/manager可以分配给任何人
    if current_user.role in {UserRole.ADMIN, UserRole.MANAGER}:
        return True
    
    # leader只能分配给本团队成员
    if current_user.role == UserRole.LEADER and current_user.team_id:
        target_user = await db.get(User, target_user_id)
        if target_user and target_user.team_id == current_user.team_id:
            return True
    
    return False
