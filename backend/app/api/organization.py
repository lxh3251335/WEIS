from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.deps import get_current_admin, get_current_user
from app.models.organization import Department, Team
from app.models.user import User
from app.schemas.organization import (
    DepartmentCreate, DepartmentOut, DepartmentUpdate,
    TeamCreate, TeamOut, TeamUpdate,
)
from app.schemas.user import UserOut

router = APIRouter(prefix="/org", tags=["组织架构"])


@router.get("/users", response_model=list[UserOut])
async def list_org_users(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    """获取所有在职员工，用于下拉选择"""
    result = await db.execute(select(User).where(User.is_active == True).order_by(User.name))
    return result.scalars().all()

# ---- 部门 ----

@router.get("/departments", response_model=list[DepartmentOut])
async def list_departments(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    result = await db.execute(
        select(Department).options(selectinload(Department.teams)).order_by(Department.id)
    )
    departments = result.scalars().all()
    out = []
    for dept in departments:
        member_count = 0
        for team in dept.teams:
            res = await db.execute(
                select(func.count(User.id)).where(User.team_id == team.id, User.is_active == True)
            )
            member_count += res.scalar() or 0
        manager_name = None
        if dept.manager_id:
            mgr = await db.get(User, dept.manager_id)
            manager_name = mgr.name if mgr else None
        out.append(DepartmentOut(
            id=dept.id, name=dept.name, description=dept.description,
            manager_id=dept.manager_id, manager_name=manager_name,
            team_count=len(dept.teams), member_count=member_count,
            created_at=dept.created_at,
        ))
    return out


@router.post("/departments", response_model=DepartmentOut)
async def create_department(
    data: DepartmentCreate, db: AsyncSession = Depends(get_db), _=Depends(get_current_admin),
):
    dept = Department(**data.model_dump())
    db.add(dept)
    await db.flush()
    await db.refresh(dept)
    return DepartmentOut(
        id=dept.id, name=dept.name, description=dept.description,
        manager_id=dept.manager_id, created_at=dept.created_at,
    )


@router.put("/departments/{dept_id}", response_model=DepartmentOut)
async def update_department(
    dept_id: int, data: DepartmentUpdate,
    db: AsyncSession = Depends(get_db), _=Depends(get_current_admin),
):
    dept = await db.get(Department, dept_id)
    if not dept:
        raise HTTPException(status_code=404, detail="部门不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(dept, field, value)
    await db.flush()
    await db.refresh(dept)
    return DepartmentOut(
        id=dept.id, name=dept.name, description=dept.description,
        manager_id=dept.manager_id, created_at=dept.created_at,
    )


@router.delete("/departments/{dept_id}")
async def delete_department(
    dept_id: int, db: AsyncSession = Depends(get_db), _=Depends(get_current_admin),
):
    dept = await db.get(Department, dept_id)
    if not dept:
        raise HTTPException(status_code=404, detail="部门不存在")
    await db.delete(dept)
    return {"message": "删除成功"}


# ---- 团队 ----

@router.get("/teams", response_model=list[TeamOut])
async def list_teams(
    department_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    query = select(Team).options(selectinload(Team.department))
    if department_id:
        query = query.where(Team.department_id == department_id)
    result = await db.execute(query.order_by(Team.id))
    teams = result.scalars().all()
    out = []
    for team in teams:
        res = await db.execute(
            select(func.count(User.id)).where(User.team_id == team.id, User.is_active == True)
        )
        member_count = res.scalar() or 0
        leader_name = None
        if team.leader_id:
            leader = await db.get(User, team.leader_id)
            leader_name = leader.name if leader else None
        out.append(TeamOut(
            id=team.id, name=team.name, department_id=team.department_id,
            department_name=team.department.name if team.department else None,
            leader_id=team.leader_id, leader_name=leader_name,
            member_count=member_count, created_at=team.created_at,
        ))
    return out


@router.post("/teams", response_model=TeamOut)
async def create_team(
    data: TeamCreate, db: AsyncSession = Depends(get_db), _=Depends(get_current_admin),
):
    team = Team(**data.model_dump())
    db.add(team)
    await db.flush()
    await db.refresh(team)
    return TeamOut(
        id=team.id, name=team.name, department_id=team.department_id,
        leader_id=team.leader_id, created_at=team.created_at,
    )


@router.put("/teams/{team_id}", response_model=TeamOut)
async def update_team(
    team_id: int, data: TeamUpdate,
    db: AsyncSession = Depends(get_db), _=Depends(get_current_admin),
):
    team = await db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(team, field, value)
    await db.flush()
    await db.refresh(team)
    return TeamOut(
        id=team.id, name=team.name, department_id=team.department_id,
        leader_id=team.leader_id, created_at=team.created_at,
    )


@router.delete("/teams/{team_id}")
async def delete_team(
    team_id: int, db: AsyncSession = Depends(get_db), _=Depends(get_current_admin),
):
    team = await db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在")
    await db.delete(team)
    return {"message": "删除成功"}
