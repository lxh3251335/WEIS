from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, delete, func, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user, get_current_leader, check_can_view_user, get_visible_user_ids
from app.models.attachment import Attachment
from app.models.interaction import Comment, Like
from app.models.organization import Department, Team
from app.models.report import DailyReport, ReportItem, ReportStatus
from app.models.tag import TaskTag
from app.models.user import User
from app.schemas.report import (
    AttachmentOut, CommentCreate, CommentOut, DailyReportCreate,
    DailyReportListOut, DailyReportOut, DailyReportUpdate, ReportItemOut,
)

router = APIRouter(prefix="/daily-reports", tags=["日报"])


async def _batch_build_report_outs(
    reports: list[DailyReport],
    db: AsyncSession,
    current_user_id: int,
) -> list[DailyReportOut]:
    """批量构建日报输出，解决 N+1 查询问题"""
    if not reports:
        return []

    report_ids = [r.id for r in reports]
    user_ids_from_reports = list(set(r.user_id for r in reports))

    items_result = await db.execute(
        select(ReportItem).where(ReportItem.daily_report_id.in_(report_ids)).order_by(ReportItem.sort_order)
    )
    all_items = items_result.scalars().all()
    items_by_report = {}
    tag_ids = set()
    task_ids = set()
    for item in all_items:
        items_by_report.setdefault(item.daily_report_id, []).append(item)
        if item.tag_id:
            tag_ids.add(item.tag_id)
        if item.task_id:
            task_ids.add(item.task_id)

    tags = {}
    if tag_ids:
        tags_result = await db.execute(select(TaskTag).where(TaskTag.id.in_(tag_ids)))
        tags = {t.id: t for t in tags_result.scalars().all()}
    
    tasks = {}
    if task_ids:
        from app.models.task import Task
        tasks_result = await db.execute(select(Task).where(Task.id.in_(task_ids)))
        tasks = {t.id: t for t in tasks_result.scalars().all()}

    att_result = await db.execute(
        select(Attachment).where(Attachment.report_type == "daily", Attachment.report_id.in_(report_ids))
    )
    att_by_report = {}
    for a in att_result.scalars().all():
        att_by_report.setdefault(a.report_id, []).append(a)

    cmt_result = await db.execute(
        select(Comment).where(Comment.report_type == "daily", Comment.report_id.in_(report_ids)).order_by(Comment.created_at)
    )
    cmt_by_report = {}
    cmt_user_ids = set()
    for c in cmt_result.scalars().all():
        cmt_by_report.setdefault(c.report_id, []).append(c)
        cmt_user_ids.add(c.user_id)

    like_counts_result = await db.execute(
        select(Like.report_id, func.count(Like.id))
        .where(Like.report_type == "daily", Like.report_id.in_(report_ids))
        .group_by(Like.report_id)
    )
    like_counts = dict(like_counts_result.all())

    user_likes_result = await db.execute(
        select(Like.report_id)
        .where(Like.report_type == "daily", Like.report_id.in_(report_ids), Like.user_id == current_user_id)
    )
    user_likes = {row[0] for row in user_likes_result.all()}

    all_user_ids = set(user_ids_from_reports) | cmt_user_ids
    users = {}
    if all_user_ids:
        users_result = await db.execute(select(User).where(User.id.in_(all_user_ids)))
        users = {u.id: u for u in users_result.scalars().all()}

    team_ids = set(u.team_id for u in users.values() if u.team_id)
    teams = {}
    departments = {}
    if team_ids:
        teams_result = await db.execute(select(Team).where(Team.id.in_(team_ids)))
        teams = {t.id: t for t in teams_result.scalars().all()}
        dept_ids = set(t.department_id for t in teams.values() if t.department_id)
        if dept_ids:
            depts_result = await db.execute(select(Department).where(Department.id.in_(dept_ids)))
            departments = {d.id: d for d in depts_result.scalars().all()}

    results = []
    for report in reports:
        user = users.get(report.user_id)
        team_name = dept_name = None
        if user and user.team_id:
            team = teams.get(user.team_id)
            if team:
                team_name = team.name
                dept = departments.get(team.department_id)
                dept_name = dept.name if dept else None

        report_items = items_by_report.get(report.id, [])
        items_out = []
        for item in report_items:
            tag_obj = tags.get(item.tag_id, None)
            task_obj = tasks.get(item.task_id, None)
            items_out.append(ReportItemOut(
                id=item.id, tag_id=item.tag_id,
                tag_name=tag_obj.name if tag_obj else None,
                task_id=item.task_id,
                task_title=task_obj.title if task_obj else None,
                content=item.content, hours=item.hours,
                progress=item.progress, notes=item.notes,
                status=item.status, sort_order=item.sort_order,
            ))

        attachments = [AttachmentOut.model_validate(a) for a in att_by_report.get(report.id, [])]

        comments = []
        for c in cmt_by_report.get(report.id, []):
            cmt_user = users.get(c.user_id)
            comments.append(CommentOut(
                id=c.id, user_id=c.user_id,
                user_name=cmt_user.name if cmt_user else None,
                user_avatar=cmt_user.avatar if cmt_user else None,
                content=c.content, created_at=c.created_at,
            ))

        results.append(DailyReportOut(
            id=report.id, user_id=report.user_id,
            user_name=user.name if user else None,
            user_avatar=user.avatar if user else None,
            department_name=dept_name, team_name=team_name,
            report_date=report.report_date, items=items_out,
            tomorrow_plan=report.tomorrow_plan,
            plan_priority=report.plan_priority,
            plan_regular=report.plan_regular,
            plan_followup=report.plan_followup,
            issues=report.issues,
            coordination=report.coordination,
            remark=report.remark, status=report.status,
            submitted_at=report.submitted_at, attachments=attachments,
            comments=comments,
            like_count=like_counts.get(report.id, 0),
            is_liked=report.id in user_likes,
            created_at=report.created_at, updated_at=report.updated_at,
        ))
    return results


@router.post("", response_model=DailyReportOut)
async def create_daily_report(
    data: DailyReportCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(DailyReport).where(
            DailyReport.user_id == user.id, DailyReport.report_date == data.report_date
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="该日期日报已存在，请使用编辑功能")

    report = DailyReport(
        user_id=user.id,
        report_date=data.report_date,
        tomorrow_plan=data.tomorrow_plan,
        plan_priority=data.plan_priority,
        plan_regular=data.plan_regular,
        plan_followup=data.plan_followup,
        issues=data.issues,
        coordination=data.coordination,
        remark=data.remark,
        status=data.status,
        submitted_at=datetime.now(timezone.utc) if data.status == ReportStatus.SUBMITTED else None,
    )
    db.add(report)
    await db.flush()

    for item_data in data.items:
        tag_id = item_data.tag_id
        if not tag_id and item_data.tag_name:
            tag_result = await db.execute(select(TaskTag).where(TaskTag.name == item_data.tag_name))
            tag = tag_result.scalar_one_or_none()
            if not tag:
                tag = TaskTag(name=item_data.tag_name, created_by=user.id)
                db.add(tag)
                await db.flush()
            tag_id = tag.id
        item = ReportItem(
            daily_report_id=report.id,
            tag_id=tag_id,
            task_id=item_data.task_id,
            content=item_data.content,
            hours=item_data.hours,
            progress=item_data.progress,
            notes=item_data.notes,
            status=item_data.status,
            sort_order=item_data.sort_order,
        )
        db.add(item)
        
        # 同步更新任务进度
        if item_data.task_id and item_data.sync_task_progress:
            from app.models.task import Task, TaskStatus
            task = await db.get(Task, item_data.task_id)
            if task:
                task.progress = item_data.progress
                if item_data.progress >= 100:
                    task.status = TaskStatus.DONE
                    task.completed_at = datetime.now(timezone.utc)
                elif task.status == TaskStatus.TODO:
                    task.status = TaskStatus.IN_PROGRESS

    await db.flush()
    await db.refresh(report)
    outs = await _batch_build_report_outs([report], db, user.id)
    return outs[0]


@router.put("/{report_id}", response_model=DailyReportOut)
async def update_daily_report(
    report_id: int,
    data: DailyReportUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(DailyReport, report_id)
    if not report or report.user_id != user.id:
        raise HTTPException(status_code=404, detail="日报不存在")

    if data.tomorrow_plan is not None:
        report.tomorrow_plan = data.tomorrow_plan
    if data.plan_priority is not None:
        report.plan_priority = data.plan_priority
    if data.plan_regular is not None:
        report.plan_regular = data.plan_regular
    if data.plan_followup is not None:
        report.plan_followup = data.plan_followup
    if data.issues is not None:
        report.issues = data.issues
    if data.coordination is not None:
        report.coordination = data.coordination
    if data.remark is not None:
        report.remark = data.remark
    if data.status is not None:
        report.status = data.status
        if data.status == ReportStatus.SUBMITTED and not report.submitted_at:
            report.submitted_at = datetime.now(timezone.utc)

    if data.items is not None:
        await db.execute(delete(ReportItem).where(ReportItem.daily_report_id == report.id))
        for item_data in data.items:
            tag_id = item_data.tag_id
            if not tag_id and item_data.tag_name:
                tag_result = await db.execute(select(TaskTag).where(TaskTag.name == item_data.tag_name))
                tag = tag_result.scalar_one_or_none()
                if not tag:
                    tag = TaskTag(name=item_data.tag_name, created_by=user.id)
                    db.add(tag)
                    await db.flush()
                tag_id = tag.id
            item = ReportItem(
                daily_report_id=report.id, tag_id=tag_id,
                task_id=item_data.task_id,
                content=item_data.content, hours=item_data.hours,
                progress=item_data.progress, notes=item_data.notes,
                status=item_data.status, sort_order=item_data.sort_order,
            )
            db.add(item)
            
            # 同步更新任务进度
            if item_data.task_id and item_data.sync_task_progress:
                from app.models.task import Task, TaskStatus
                task = await db.get(Task, item_data.task_id)
                if task:
                    task.progress = item_data.progress
                    if item_data.progress >= 100:
                        task.status = TaskStatus.DONE
                        task.completed_at = datetime.now(timezone.utc)
                    elif task.status == TaskStatus.TODO:
                        task.status = TaskStatus.IN_PROGRESS

    await db.flush()
    await db.refresh(report)
    outs = await _batch_build_report_outs([report], db, user.id)
    return outs[0]


@router.get("", response_model=DailyReportListOut)
async def list_daily_reports(
    report_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    user_id: int | None = None,
    keyword: str | None = None,
    tag_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(DailyReport).where(DailyReport.status == ReportStatus.SUBMITTED)
    # 支持单日或日期范围查询
    if report_date:
        query = query.where(DailyReport.report_date == report_date)
    elif start_date and end_date:
        query = query.where(DailyReport.report_date.between(start_date, end_date))
    elif start_date:
        query = query.where(DailyReport.report_date >= start_date)
    elif end_date:
        query = query.where(DailyReport.report_date <= end_date)
    if user_id:
        query = query.where(DailyReport.user_id == user_id)
    if keyword:
        query = query.where(
            or_(
                DailyReport.user.has(User.name.ilike(f"%{keyword}%")),
                DailyReport.items.any(ReportItem.content.ilike(f"%{keyword}%")),
                DailyReport.tomorrow_plan.ilike(f"%{keyword}%"),
                DailyReport.remark.ilike(f"%{keyword}%"),
                DailyReport.issues.ilike(f"%{keyword}%")
            )
        )
    if tag_id:
        query = query.where(DailyReport.items.any(ReportItem.tag_id == tag_id))

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    result = await db.execute(
        query.order_by(DailyReport.report_date.desc(), DailyReport.submitted_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )
    reports = result.scalars().all()
    items = await _batch_build_report_outs(list(reports), db, current_user.id)
    return DailyReportListOut(total=total, items=items)


@router.get("/summary/{user_id}")
async def get_user_report_summary(
    user_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_leader),  # 需要组长及以上权限
):
    """获取员工日报汇总（管理者视图，需要组长及以上权限）"""
    # 默认查看最近7天
    if not end_date:
        end_date = date.today()
    if not start_date:
        from datetime import timedelta
        start_date = end_date - timedelta(days=6)
    
    # 获取目标用户信息
    target_user = await db.get(User, user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 检查是否有权限查看该用户
    can_view = await check_can_view_user(db, current_user, user_id)
    if not can_view:
        raise HTTPException(status_code=403, detail="无权查看该用户的日报")
    
    # 获取日报列表
    query = select(DailyReport).where(
        DailyReport.user_id == user_id,
        DailyReport.report_date.between(start_date, end_date)
    ).order_by(DailyReport.report_date.desc())
    
    result = await db.execute(query)
    reports = result.scalars().all()
    
    # 构建详细输出
    reports_out = await _batch_build_report_outs(list(reports), db, current_user.id)
    
    # 统计数据
    total_items = 0
    completed_items = 0
    total_hours = 0
    tags_count = {}
    
    for report in reports_out:
        for item in report.items:
            total_items += 1
            if item.progress >= 100:
                completed_items += 1
            if item.hours:
                total_hours += float(item.hours)
            if item.tag_name:
                tags_count[item.tag_name] = tags_count.get(item.tag_name, 0) + 1
    
    # 按标签排序
    top_tags = sorted(tags_count.items(), key=lambda x: x[1], reverse=True)[:5]
    
    return {
        "user_id": user_id,
        "user_name": target_user.name,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "report_count": len(reports),
        "total_items": total_items,
        "completed_items": completed_items,
        "total_hours": round(total_hours, 1),
        "top_tags": [{"name": t[0], "count": t[1]} for t in top_tags],
        "reports": reports_out,
    }


@router.get("/my", response_model=DailyReportListOut)
async def list_my_reports(
    month: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(DailyReport).where(DailyReport.user_id == user.id)
    if month:
        year, m = month.split("-")
        from calendar import monthrange
        start = date(int(year), int(m), 1)
        _, last_day = monthrange(int(year), int(m))
        end = date(int(year), int(m), last_day)
        query = query.where(DailyReport.report_date.between(start, end))

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    result = await db.execute(query.order_by(DailyReport.report_date.desc()))
    reports = result.scalars().all()
    items = await _batch_build_report_outs(list(reports), db, user.id)
    return DailyReportListOut(total=total, items=items)


@router.get("/copy-yesterday")
async def copy_yesterday_report(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取昨日日报内容用于复制填充，返回最近的工作日日报"""
    from datetime import timedelta
    today = date.today()
    check_date = today - timedelta(days=1)
    
    # 最多往前查7天
    for _ in range(7):
        # 跳过周末
        while check_date.weekday() >= 5:
            check_date -= timedelta(days=1)

        result = await db.execute(
            select(DailyReport).where(
                DailyReport.user_id == user.id,
                DailyReport.report_date == check_date,
            )
        )
        report = result.scalar_one_or_none()
        if report:
            outs = await _batch_build_report_outs([report], db, user.id)
            return outs[0] if outs else None
        check_date -= timedelta(days=1)
    
    return None


@router.get("/visible-users")
async def get_visible_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_leader),  # 需要组长及以上权限
):
    """获取当前用户可查看的用户列表（用于员工日报汇总的下拉选择）"""
    from app.models.user import UserRole
    
    visible_ids = await get_visible_user_ids(db, current_user, include_self=False)
    
    if visible_ids is None:
        # 可以查看所有人
        result = await db.execute(
            select(User).where(User.is_active == True).order_by(User.name)
        )
    else:
        if not visible_ids:
            return []
        result = await db.execute(
            select(User).where(User.id.in_(visible_ids), User.is_active == True).order_by(User.name)
        )
    
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "team_id": u.team_id,
        }
        for u in users
    ]


@router.get("/submission-status")
async def get_submission_status(
    report_date: date | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_leader),  # 需要组长及以上权限
):
    """获取日报提交状态（用于提醒未提交的用户）"""
    from app.models.user import UserRole
    
    if not report_date:
        report_date = date.today()
    
    visible_ids = await get_visible_user_ids(db, current_user, include_self=False)
    
    # 获取可见用户
    if visible_ids is None:
        users_result = await db.execute(
            select(User).where(User.is_active == True)
        )
    else:
        if not visible_ids:
            return {"submitted": [], "not_submitted": []}
        users_result = await db.execute(
            select(User).where(User.id.in_(visible_ids), User.is_active == True)
        )
    
    users = users_result.scalars().all()
    user_ids = [u.id for u in users]
    
    # 获取已提交的日报
    reports_result = await db.execute(
        select(DailyReport.user_id).where(
            DailyReport.report_date == report_date,
            DailyReport.user_id.in_(user_ids),
            DailyReport.status == ReportStatus.SUBMITTED
        )
    )
    submitted_ids = {row[0] for row in reports_result.all()}
    
    submitted = []
    not_submitted = []
    
    for u in users:
        user_info = {"id": u.id, "name": u.name}
        if u.id in submitted_ids:
            submitted.append(user_info)
        else:
            not_submitted.append(user_info)
    
    return {
        "report_date": report_date.isoformat(),
        "submitted": submitted,
        "not_submitted": not_submitted,
        "submitted_count": len(submitted),
        "not_submitted_count": len(not_submitted),
    }


# ========== 动态路由放在最后 ==========

@router.get("/{report_id}", response_model=DailyReportOut)
async def get_daily_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(DailyReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="日报不存在")
    outs = await _batch_build_report_outs([report], db, user.id)
    return outs[0]


@router.delete("/{report_id}")
async def delete_daily_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(DailyReport, report_id)
    if not report or report.user_id != user.id:
        raise HTTPException(status_code=404, detail="日报不存在")
    await db.delete(report)
    return {"message": "删除成功"}


@router.post("/{report_id}/comments", response_model=CommentOut)
async def add_comment(
    report_id: int, data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(DailyReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="日报不存在")
    comment = Comment(report_type="daily", report_id=report_id, user_id=user.id, content=data.content)
    db.add(comment)
    await db.flush()
    await db.refresh(comment)
    return CommentOut(
        id=comment.id, user_id=user.id, user_name=user.name,
        user_avatar=user.avatar, content=comment.content, created_at=comment.created_at,
    )


@router.post("/{report_id}/like")
async def toggle_like(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(DailyReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="日报不存在")
    result = await db.execute(
        select(Like).where(
            Like.report_type == "daily", Like.report_id == report_id, Like.user_id == user.id
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        await db.delete(existing)
        return {"liked": False}
    else:
        like = Like(report_type="daily", report_id=report_id, user_id=user.id)
        db.add(like)
        return {"liked": True}
