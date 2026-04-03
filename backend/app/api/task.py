"""
任务管理 API 接口
"""
from datetime import datetime, date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_, and_, inspect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.deps import (
    get_current_user, get_current_leader,
    is_leader_or_above, check_can_assign_task, get_visible_user_ids
)
from app.models.user import User, UserRole
from app.models.task import Task, TaskComment, DailyReportTask, TaskStatus, TaskPriority
from app.models.organization import Team
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskOut, TaskBrief, SubtaskCreate, SubtaskOut,
    TaskCommentCreate, TaskCommentOut,
    TaskStats, TaskKanbanBoard, TaskKanbanColumn
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


async def _update_parent_progress(db: AsyncSession, parent_id: int):
    """更新主任务进度：基于子任务完成情况自动计算"""
    if not parent_id:
        return
    
    # 获取父任务及其所有子任务
    parent_result = await db.execute(
        select(Task).options(selectinload(Task.subtasks)).where(Task.id == parent_id)
    )
    parent = parent_result.scalar_one_or_none()
    if not parent or not parent.subtasks:
        return
    
    subtasks = parent.subtasks
    total = len(subtasks)
    completed = sum(1 for st in subtasks if st.status == TaskStatus.DONE)
    
    # 计算加权进度：完成的子任务按100%，未完成的按各自进度
    total_progress = sum(
        100 if st.status == TaskStatus.DONE else (st.progress or 0)
        for st in subtasks
    )
    avg_progress = int(total_progress / total) if total > 0 else 0
    
    parent.progress = avg_progress
    
    # 如果所有子任务都完成，主任务也标记完成
    if completed == total and total > 0:
        if parent.status != TaskStatus.DONE:
            parent.status = TaskStatus.DONE
            parent.completed_at = datetime.now()
    elif parent.status == TaskStatus.DONE:
        # 如果有子任务未完成但主任务已完成，重新设为进行中
        parent.status = TaskStatus.IN_PROGRESS
        parent.completed_at = None
    
    await db.flush()


def _build_subtask_out(task: Task) -> SubtaskOut:
    """构建子任务输出对象"""
    return SubtaskOut(
        id=task.id,
        title=task.title,
        status=task.status,
        priority=task.priority,
        progress=task.progress,
        due_date=task.due_date,
        assignee_id=task.assignee_id,
        assignee_name=task.assignee.name if task.assignee else None,
        created_at=task.created_at,
    )


def _build_task_out(task: Task) -> TaskOut:
    """构建任务输出对象"""
    subtasks_list = []
    completed_count = 0
    if task.subtasks:
        for st in task.subtasks:
            subtasks_list.append(_build_subtask_out(st))
            if st.status == TaskStatus.DONE:
                completed_count += 1
    
    return TaskOut(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        progress=task.progress,
        due_date=task.due_date,
        start_date=task.start_date,
        source=task.source,
        source_id=task.source_id,
        creator_id=task.creator_id,
        owner_id=task.owner_id,
        assignee_id=task.assignee_id,
        team_id=task.team_id,
        parent_id=task.parent_id,
        tags=task.tags or [],
        estimated_hours=task.estimated_hours,
        actual_hours=task.actual_hours,
        completed_at=task.completed_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
        is_parent=task.is_parent if hasattr(task, 'is_parent') and task.is_parent else False,
        creator_name=task.creator.name if task.creator else None,
        owner_name=task.owner.name if task.owner else None,
        assignee_name=task.assignee.name if task.assignee else None,
        team_name=task.team.name if task.team else None,
        subtask_count=len(subtasks_list),
        completed_subtask_count=completed_count,
        comment_count=len(task.comments) if task.comments else 0,
        subtasks=subtasks_list,
    )


def _build_task_brief(task: Task) -> TaskBrief:
    """构建任务简要信息"""
    subtask_count = 0
    completed_count = 0
    
    # 使用 inspect 检查 subtasks 是否已加载，避免触发懒加载
    insp = inspect(task)
    if 'subtasks' in insp.dict and task.subtasks:
        subtask_count = len(task.subtasks)
        completed_count = sum(1 for st in task.subtasks if st.status == TaskStatus.DONE)
    
    # 检查 owner 是否已加载
    owner_name = None
    if 'owner' in insp.dict and task.owner:
        owner_name = task.owner.name
    
    # 检查 assignee 是否已加载
    assignee_name = None
    if 'assignee' in insp.dict and task.assignee:
        assignee_name = task.assignee.name
    
    return TaskBrief(
        id=task.id,
        title=task.title,
        status=task.status,
        priority=task.priority,
        progress=task.progress,
        due_date=task.due_date,
        owner_id=getattr(task, 'owner_id', None),
        owner_name=owner_name,
        assignee_id=task.assignee_id,
        assignee_name=assignee_name,
        tags=task.tags or [],
        is_parent=getattr(task, 'is_parent', False) or False,
        parent_id=task.parent_id,
        subtask_count=subtask_count,
        completed_subtask_count=completed_count,
        created_at=task.created_at,
    )


# ============ 任务 CRUD ============

@router.post("", response_model=TaskOut)
async def create_task(
    data: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建任务（支持主任务和子任务）"""
    # 如果是子任务，检查父任务是否存在
    if data.parent_id:
        parent = await db.get(Task, data.parent_id)
        if not parent:
            raise HTTPException(status_code=404, detail="父任务不存在")
        # 将父任务标记为主任务
        if not parent.is_parent:
            parent.is_parent = True
    
    task = Task(
        title=data.title,
        description=data.description,
        status=data.status,
        priority=data.priority,
        progress=data.progress,
        due_date=data.due_date,
        start_date=data.start_date,
        source=data.source,
        source_id=data.source_id,
        creator_id=current_user.id,
        owner_id=data.owner_id,
        assignee_id=data.assignee_id,
        team_id=data.team_id or current_user.team_id,
        parent_id=data.parent_id,
        tags=data.tags,
        estimated_hours=data.estimated_hours,
        is_parent=data.is_parent,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    
    # 加载关联
    result = await db.execute(
        select(Task)
        .options(
            selectinload(Task.creator),
            selectinload(Task.owner),
            selectinload(Task.assignee),
            selectinload(Task.team),
            selectinload(Task.subtasks).selectinload(Task.assignee),
            selectinload(Task.comments),
        )
        .where(Task.id == task.id)
    )
    task = result.scalar_one()
    return _build_task_out(task)


@router.get("", response_model=List[TaskBrief])
async def list_tasks(
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    assignee_id: Optional[int] = None,
    team_id: Optional[int] = None,
    keyword: Optional[str] = None,
    include_done: bool = False,
    parent_only: bool = True,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取任务列表（按角色过滤可见范围）"""
    query = select(Task).options(
        selectinload(Task.assignee),
        selectinload(Task.owner),
        selectinload(Task.subtasks),
    )
    
    # 默认只显示主任务
    conditions = []
    if parent_only:
        conditions.append(Task.parent_id == None)
    
    # 权限过滤：员工只能看分配给自己或自己创建的任务
    if current_user.role == UserRole.EMPLOYEE:
        conditions.append(or_(
            Task.assignee_id == current_user.id,
            Task.owner_id == current_user.id,
            Task.creator_id == current_user.id
        ))
    elif current_user.role == UserRole.LEADER and current_user.team_id:
        # 组长看本团队的任务
        conditions.append(Task.team_id == current_user.team_id)
    # manager/admin 看所有
    
    if status:
        conditions.append(Task.status == status)
    elif not include_done:
        conditions.append(Task.status.notin_([TaskStatus.DONE, TaskStatus.CANCELLED]))
    
    if priority:
        conditions.append(Task.priority == priority)
    if assignee_id:
        conditions.append(Task.assignee_id == assignee_id)
    if team_id:
        conditions.append(Task.team_id == team_id)
    if keyword:
        conditions.append(or_(
            Task.title.ilike(f"%{keyword}%"),
            Task.description.ilike(f"%{keyword}%"),
        ))
    
    if conditions:
        query = query.where(and_(*conditions))
    
    # 排序：优先级 > 截止日期 > 创建时间
    query = query.order_by(
        Task.priority.desc(),
        func.coalesce(Task.due_date, '9999-12-31').asc(),
        Task.created_at.desc()
    )
    
    # 分页
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    return [_build_task_brief(t) for t in tasks]


@router.get("/my", response_model=List[TaskBrief])
async def list_my_tasks(
    include_created: bool = False,
    include_owned: bool = True,
    include_done: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取我的任务（我负责的 + 我是owner的主任务 + 可选我创建的）"""
    query = select(Task).options(
        selectinload(Task.assignee),
        selectinload(Task.owner),
        selectinload(Task.subtasks),
    )
    
    # 我分配到的任务（子任务）
    user_conditions = [Task.assignee_id == current_user.id]
    
    # 我是owner的主任务
    if include_owned:
        user_conditions.append(Task.owner_id == current_user.id)
    
    if include_created:
        user_conditions.append(Task.creator_id == current_user.id)
    
    conditions = [or_(*user_conditions)]
    
    if not include_done:
        conditions.append(Task.status.notin_([TaskStatus.DONE, TaskStatus.CANCELLED]))
    
    query = query.where(and_(*conditions))
    query = query.order_by(
        Task.priority.desc(),
        func.coalesce(Task.due_date, '9999-12-31').asc(),
        Task.created_at.desc()
    )
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    return [_build_task_brief(t) for t in tasks]


@router.get("/kanban", response_model=TaskKanbanBoard)
async def get_kanban_board(
    team_id: Optional[int] = None,
    assignee_id: Optional[int] = None,
    show_subtasks: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取看板视图数据（按角色过滤可见范围）"""
    query = select(Task).options(
        selectinload(Task.assignee),
        selectinload(Task.owner),
        selectinload(Task.subtasks).selectinload(Task.assignee),
    )
    
    # 默认只显示主任务（非子任务），除非明确要求显示子任务
    conditions = [Task.status.notin_([TaskStatus.CANCELLED])]
    if not show_subtasks:
        conditions.append(Task.parent_id == None)
    
    # 权限过滤
    if current_user.role == UserRole.EMPLOYEE:
        conditions.append(or_(
            Task.assignee_id == current_user.id,
            Task.owner_id == current_user.id,
            Task.creator_id == current_user.id
        ))
    elif current_user.role == UserRole.LEADER and current_user.team_id:
        conditions.append(Task.team_id == current_user.team_id)
    # manager/admin 看所有
    
    if team_id:
        conditions.append(Task.team_id == team_id)
    if assignee_id:
        conditions.append(or_(
            Task.assignee_id == assignee_id,
            Task.owner_id == assignee_id
        ))
    
    query = query.where(and_(*conditions))
    query = query.order_by(Task.priority.desc(), Task.created_at.desc())
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    # 按状态分组
    status_labels = {
        TaskStatus.TODO: "待办",
        TaskStatus.IN_PROGRESS: "进行中",
        TaskStatus.BLOCKED: "阻塞",
        TaskStatus.DONE: "已完成",
    }
    
    columns = []
    stats = TaskStats()
    today = date.today()
    
    for status in [TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.BLOCKED, TaskStatus.DONE]:
        status_tasks = [t for t in tasks if t.status == status]
        columns.append(TaskKanbanColumn(
            status=status,
            label=status_labels[status],
            tasks=[_build_task_brief(t) for t in status_tasks],
            count=len(status_tasks),
        ))
    
    # 统计
    stats.total = len(tasks)
    stats.todo = len([t for t in tasks if t.status == TaskStatus.TODO])
    stats.in_progress = len([t for t in tasks if t.status == TaskStatus.IN_PROGRESS])
    stats.blocked = len([t for t in tasks if t.status == TaskStatus.BLOCKED])
    stats.done = len([t for t in tasks if t.status == TaskStatus.DONE])
    stats.overdue = len([t for t in tasks if t.due_date and t.due_date < today and t.status not in [TaskStatus.DONE, TaskStatus.CANCELLED]])
    
    return TaskKanbanBoard(columns=columns, stats=stats)


@router.get("/by-assignee")
async def get_tasks_by_assignee(
    team_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_leader),  # 需要组长及以上权限
):
    """按负责人分组获取任务（用于任务分配视图，需要组长及以上权限）"""
    from app.models.organization import Team
    
    # 权限范围过滤
    effective_team_id = team_id
    if current_user.role == UserRole.LEADER:
        # 组长只能看本团队
        effective_team_id = current_user.team_id
    
    # 获取团队成员
    user_query = select(User).where(User.is_active == True)
    if effective_team_id:
        user_query = user_query.where(User.team_id == effective_team_id)
    users_result = await db.execute(user_query)
    users = users_result.scalars().all()
    
    # 获取未完成的任务（包含子任务，用于显示子任务信息）
    task_query = select(Task).options(
        selectinload(Task.assignee),
        selectinload(Task.owner),
        selectinload(Task.subtasks),
    ).where(
        Task.status.notin_([TaskStatus.DONE, TaskStatus.CANCELLED])
    )
    if effective_team_id:
        task_query = task_query.where(Task.team_id == effective_team_id)
    tasks_result = await db.execute(task_query)
    tasks = tasks_result.scalars().all()
    
    # 按负责人分组
    tasks_by_user = {}
    unassigned = []
    for task in tasks:
        if task.assignee_id:
            tasks_by_user.setdefault(task.assignee_id, []).append(task)
        else:
            unassigned.append(task)
    
    # 构建返回结构
    members = []
    for user in users:
        user_tasks = tasks_by_user.get(user.id, [])
        members.append({
            "user_id": user.id,
            "user_name": user.name,
            "task_count": len(user_tasks),
            "tasks": [_build_task_brief(t) for t in user_tasks],
        })
    
    return {
        "members": members,
        "unassigned": [_build_task_brief(t) for t in unassigned],
        "unassigned_count": len(unassigned),
        "can_assign": True,  # 能访问此接口就有分配权限
    }


@router.put("/{task_id}/assign")
async def assign_task(
    task_id: int,
    assignee_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_leader),  # 需要组长及以上权限
):
    """分配任务给指定用户（需要组长及以上权限）"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 检查是否有权分配给目标用户
    can_assign = await check_can_assign_task(db, current_user, assignee_id)
    if not can_assign:
        raise HTTPException(status_code=403, detail="无权分配任务给此用户")
    
    old_assignee = task.assignee_id
    task.assignee_id = assignee_id
    
    # 添加分配记录
    assignee_name = "无"
    if assignee_id:
        user = await db.get(User, assignee_id)
        assignee_name = user.name if user else "无"
    
    comment = TaskComment(
        task_id=task_id,
        user_id=current_user.id,
        content=f"任务已分配给: {assignee_name}",
    )
    db.add(comment)
    
    await db.commit()
    return {"message": "分配成功", "assignee_id": assignee_id}


@router.post("/{task_id}/subtasks", response_model=TaskOut)
async def create_subtask(
    task_id: int,
    data: SubtaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """为主任务创建子任务"""
    # 获取父任务
    parent = await db.get(Task, task_id)
    if not parent:
        raise HTTPException(status_code=404, detail="父任务不存在")
    
    # 将父任务标记为主任务
    if not parent.is_parent:
        parent.is_parent = True
    
    # 创建子任务
    subtask = Task(
        title=data.title,
        description=data.description,
        priority=data.priority,
        due_date=data.due_date,
        creator_id=current_user.id,
        assignee_id=data.assignee_id,
        team_id=parent.team_id,
        parent_id=task_id,
        estimated_hours=data.estimated_hours,
        source=parent.source,
        is_parent=False,
    )
    db.add(subtask)
    await db.commit()
    
    # 返回更新后的父任务（含子任务列表）
    result = await db.execute(
        select(Task)
        .options(
            selectinload(Task.creator),
            selectinload(Task.owner),
            selectinload(Task.assignee),
            selectinload(Task.team),
            selectinload(Task.subtasks).selectinload(Task.assignee),
            selectinload(Task.comments),
        )
        .where(Task.id == task_id)
    )
    parent = result.scalar_one()
    return _build_task_out(parent)


@router.post("/{task_id}/subtasks/batch", response_model=TaskOut)
async def create_subtasks_batch(
    task_id: int,
    subtasks: List[SubtaskCreate],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """批量为主任务创建子任务"""
    # 获取父任务
    parent = await db.get(Task, task_id)
    if not parent:
        raise HTTPException(status_code=404, detail="父任务不存在")
    
    # 将父任务标记为主任务
    if not parent.is_parent:
        parent.is_parent = True
    
    # 批量创建子任务
    for sub_data in subtasks:
        subtask = Task(
            title=sub_data.title,
            description=sub_data.description,
            priority=sub_data.priority,
            due_date=sub_data.due_date,
            creator_id=current_user.id,
            assignee_id=sub_data.assignee_id,
            team_id=parent.team_id,
            parent_id=task_id,
            estimated_hours=sub_data.estimated_hours,
            source=parent.source,
            is_parent=False,
        )
        db.add(subtask)
    
    await db.commit()
    
    # 返回更新后的父任务
    result = await db.execute(
        select(Task)
        .options(
            selectinload(Task.creator),
            selectinload(Task.owner),
            selectinload(Task.assignee),
            selectinload(Task.team),
            selectinload(Task.subtasks).selectinload(Task.assignee),
            selectinload(Task.comments),
        )
        .where(Task.id == task_id)
    )
    parent = result.scalar_one()
    return _build_task_out(parent)


@router.get("/{task_id}/subtasks", response_model=List[SubtaskOut])
async def list_subtasks(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取主任务的所有子任务"""
    result = await db.execute(
        select(Task)
        .options(selectinload(Task.assignee))
        .where(Task.parent_id == task_id)
        .order_by(Task.priority.desc(), Task.created_at.asc())
    )
    subtasks = result.scalars().all()
    return [_build_subtask_out(st) for st in subtasks]


@router.get("/stats", response_model=TaskStats)
async def get_task_stats(
    team_id: Optional[int] = None,
    assignee_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取任务统计"""
    query = select(Task)
    conditions = []
    if team_id:
        conditions.append(Task.team_id == team_id)
    if assignee_id:
        conditions.append(Task.assignee_id == assignee_id)
    if conditions:
        query = query.where(and_(*conditions))
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    today = date.today()
    return TaskStats(
        total=len(tasks),
        todo=len([t for t in tasks if t.status == TaskStatus.TODO]),
        in_progress=len([t for t in tasks if t.status == TaskStatus.IN_PROGRESS]),
        blocked=len([t for t in tasks if t.status == TaskStatus.BLOCKED]),
        done=len([t for t in tasks if t.status == TaskStatus.DONE]),
        cancelled=len([t for t in tasks if t.status == TaskStatus.CANCELLED]),
        overdue=len([t for t in tasks if t.due_date and t.due_date < today and t.status not in [TaskStatus.DONE, TaskStatus.CANCELLED]]),
    )


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取任务详情"""
    result = await db.execute(
        select(Task)
        .options(
            selectinload(Task.creator),
            selectinload(Task.owner),
            selectinload(Task.assignee),
            selectinload(Task.team),
            selectinload(Task.subtasks).selectinload(Task.assignee),
            selectinload(Task.comments),
        )
        .where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return _build_task_out(task)


@router.get("/{task_id}/daily-reports")
async def get_task_daily_reports(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取与任务关联的日报记录（任务→日报追溯）"""
    from app.models.report import ReportItem, DailyReport
    
    # 检查任务是否存在
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 查询关联的日报条目
    result = await db.execute(
        select(ReportItem, DailyReport, User)
        .join(DailyReport, ReportItem.daily_report_id == DailyReport.id)
        .join(User, DailyReport.user_id == User.id)
        .where(ReportItem.task_id == task_id)
        .order_by(DailyReport.report_date.desc())
    )
    rows = result.all()
    
    # 构建返回数据
    reports = []
    for item, report, user in rows:
        reports.append({
            "report_id": report.id,
            "report_date": report.report_date.isoformat(),
            "user_id": user.id,
            "user_name": user.name,
            "content": item.content,
            "hours": float(item.hours) if item.hours else 0,
            "progress": item.progress,
            "status": item.status.value if item.status else None,
            "submitted_at": report.submitted_at.isoformat() if report.submitted_at else None,
        })
    
    # 统计
    total_hours = sum(r["hours"] for r in reports)
    contributors = list(set(r["user_name"] for r in reports))
    
    return {
        "task_id": task_id,
        "task_title": task.title,
        "task_status": task.status.value,
        "task_progress": task.progress,
        "report_count": len(reports),
        "total_hours": round(total_hours, 1),
        "contributors": contributors,
        "reports": reports,
    }


@router.put("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: int,
    data: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新任务"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    update_data = data.model_dump(exclude_unset=True)
    
    # 记录状态变更
    old_status = task.status
    old_progress = task.progress
    parent_id = task.parent_id
    
    for key, value in update_data.items():
        setattr(task, key, value)
    
    # 如果状态变为完成，记录完成时间
    if data.status == TaskStatus.DONE and old_status != TaskStatus.DONE:
        task.completed_at = datetime.now()
        task.progress = 100
    elif old_status == TaskStatus.DONE and data.status and data.status != TaskStatus.DONE:
        task.completed_at = None
    
    # 如果是子任务，更新父任务进度
    if parent_id:
        await _update_parent_progress(db, parent_id)
    
    await db.commit()
    
    # 加载关联并返回
    result = await db.execute(
        select(Task)
        .options(
            selectinload(Task.creator),
            selectinload(Task.owner),
            selectinload(Task.assignee),
            selectinload(Task.team),
            selectinload(Task.subtasks).selectinload(Task.assignee),
            selectinload(Task.comments),
        )
        .where(Task.id == task_id)
    )
    task = result.scalar_one()
    return _build_task_out(task)


@router.delete("/{task_id}")
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除任务（主任务删除时子任务一起删除）"""
    result = await db.execute(
        select(Task).options(selectinload(Task.subtasks)).where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 只有创建者或管理员可以删除
    if task.creator_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="无权删除此任务")
    
    # 先删除所有子任务（不依赖 is_parent，避免标记与数据不一致时产生孤儿子任务）
    sub_count = len(task.subtasks) if task.subtasks else 0
    if task.subtasks:
        for subtask in task.subtasks:
            await db.delete(subtask)

    await db.delete(task)
    await db.commit()

    deleted_count = 1 + sub_count
    return {"message": f"删除成功，共删除 {deleted_count} 个任务"}


# ============ 任务评论 ============

@router.get("/{task_id}/comments", response_model=List[TaskCommentOut])
async def list_task_comments(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取任务评论列表"""
    result = await db.execute(
        select(TaskComment)
        .options(selectinload(TaskComment.user))
        .where(TaskComment.task_id == task_id)
        .order_by(TaskComment.created_at.desc())
    )
    comments = result.scalars().all()
    return [
        TaskCommentOut(
            id=c.id,
            task_id=c.task_id,
            user_id=c.user_id,
            user_name=c.user.name if c.user else None,
            content=c.content,
            progress_before=c.progress_before,
            progress_after=c.progress_after,
            status_before=c.status_before,
            status_after=c.status_after,
            created_at=c.created_at,
        )
        for c in comments
    ]


@router.post("/{task_id}/comments", response_model=TaskCommentOut)
async def add_task_comment(
    task_id: int,
    data: TaskCommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """添加任务评论/进度更新"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    comment = TaskComment(
        task_id=task_id,
        user_id=current_user.id,
        content=data.content,
    )
    
    # 如果有进度更新
    if data.progress_update is not None:
        comment.progress_before = task.progress
        comment.progress_after = data.progress_update
        task.progress = data.progress_update
    
    # 如果有状态更新
    if data.status_update is not None:
        comment.status_before = task.status.value
        comment.status_after = data.status_update.value
        task.status = data.status_update
        if data.status_update == TaskStatus.DONE:
            task.completed_at = datetime.now()
            task.progress = 100
        elif task.completed_at:
            task.completed_at = None
    
    db.add(comment)
    
    # 如果是子任务，更新父任务进度
    if task.parent_id:
        await _update_parent_progress(db, task.parent_id)
    
    await db.commit()
    await db.refresh(comment)
    
    return TaskCommentOut(
        id=comment.id,
        task_id=comment.task_id,
        user_id=comment.user_id,
        user_name=current_user.name,
        content=comment.content,
        progress_before=comment.progress_before,
        progress_after=comment.progress_after,
        status_before=comment.status_before,
        status_after=comment.status_after,
        created_at=comment.created_at,
    )


# ============ 快捷操作 ============

@router.post("/{task_id}/status")
async def update_task_status(
    task_id: int,
    status: TaskStatus,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """快速更新任务状态"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    old_status = task.status
    task.status = status
    
    if status == TaskStatus.DONE:
        task.completed_at = datetime.now()
        task.progress = 100
    elif old_status == TaskStatus.DONE:
        # 从完成恢复到其他状态
        task.completed_at = None
    
    # 添加状态变更记录
    comment = TaskComment(
        task_id=task_id,
        user_id=current_user.id,
        content=f"状态更新: {old_status.value} → {status.value}",
        status_before=old_status.value,
        status_after=status.value,
    )
    db.add(comment)
    
    # 如果是子任务，更新父任务进度
    if task.parent_id:
        await _update_parent_progress(db, task.parent_id)
    
    await db.commit()
    return {"message": "状态更新成功", "status": status.value}
