from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func, select, and_, distinct, literal
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.report import DailyReport, ReportItem, ItemStatus
from app.models.tag import TaskTag, TagCategory
from app.models.user import User
from app.models.organization import Team
from app.schemas.analysis import (
    TaskTagStats, TaskTagListResponse, TaskTagDetail,
    ParticipantDetail, TimelineItem,
    PersonalProfile, PersonalTagDistribution,
    TeamAnalysis, TeamTaskItem, TeamMemberHours,
)

router = APIRouter(prefix="/analysis", tags=["工作分析"])


def _parse_month(month_str: str | None) -> tuple[date, date]:
    """解析 YYYY-MM 格式的月份，返回月初和月末日期。默认当前月。"""
    if month_str:
        parts = month_str.split("-")
        if len(parts) != 2:
            raise HTTPException(status_code=400, detail="month 格式应为 YYYY-MM")
        try:
            year, month = int(parts[0]), int(parts[1])
        except ValueError:
            raise HTTPException(status_code=400, detail="month 格式应为 YYYY-MM")
    else:
        today = date.today()
        year, month = today.year, today.month

    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month + 1, 1)
    from datetime import timedelta
    end = end - timedelta(days=1)
    return start, end


@router.get("/tasks", response_model=TaskTagListResponse)
async def list_task_tags(
    keyword: str | None = None,
    category_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """任务标签列表 + 统计（按累计耗时降序排列）"""

    hours_sum = func.coalesce(func.sum(ReportItem.hours), 0).label("total_hours")
    days_count = func.count(distinct(DailyReport.report_date)).label("work_days")
    users_count = func.count(distinct(DailyReport.user_id)).label("participant_count")
    last_date = func.max(DailyReport.report_date).label("last_update_date")

    has_completed = func.max(
        case(
            (ReportItem.status == ItemStatus.COMPLETED, 1),
            else_=0,
        )
    ).label("has_completed")

    has_in_progress = func.max(
        case(
            (ReportItem.status == ItemStatus.IN_PROGRESS, 1),
            else_=0,
        )
    ).label("has_in_progress")

    query = (
        select(
            TaskTag.id,
            TaskTag.name,
            TaskTag.category_id,
            TagCategory.name.label("category_name"),
            hours_sum,
            days_count,
            users_count,
            last_date,
            has_completed,
            has_in_progress,
        )
        .outerjoin(TagCategory, TaskTag.category_id == TagCategory.id)
        .outerjoin(ReportItem, ReportItem.tag_id == TaskTag.id)
        .outerjoin(DailyReport, ReportItem.daily_report_id == DailyReport.id)
        .group_by(TaskTag.id, TaskTag.name, TaskTag.category_id, TagCategory.name)
        .order_by(hours_sum.desc())
    )

    if keyword:
        query = query.where(TaskTag.name.contains(keyword))
    if category_id is not None:
        query = query.where(TaskTag.category_id == category_id)

    result = await db.execute(query)
    rows = result.all()

    items = []
    for row in rows:
        items.append(TaskTagStats(
            tag_id=row.id,
            tag_name=row.name,
            category_id=row.category_id,
            category_name=row.category_name,
            total_hours=float(row.total_hours or 0),
            work_days=row.work_days or 0,
            participant_count=row.participant_count or 0,
            last_update_date=row.last_update_date,
            has_completed=bool(row.has_completed),
            has_in_progress=bool(row.has_in_progress),
        ))

    return TaskTagListResponse(items=items, total=len(items))


@router.get("/tasks/{tag_id}", response_model=TaskTagDetail)
async def get_task_detail(
    tag_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """任务详情：标签信息、累计耗时、参与人员明细、时间线"""

    tag = await db.get(TaskTag, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")

    cat_name = None
    if tag.category_id:
        cat = await db.get(TagCategory, tag.category_id)
        cat_name = cat.name if cat else None

    # --- 汇总统计 ---
    agg_query = (
        select(
            func.coalesce(func.sum(ReportItem.hours), 0).label("total_hours"),
            func.count(distinct(DailyReport.report_date)).label("work_days"),
            func.count(distinct(DailyReport.user_id)).label("participant_count"),
        )
        .select_from(ReportItem)
        .join(DailyReport, ReportItem.daily_report_id == DailyReport.id)
        .where(ReportItem.tag_id == tag_id)
    )
    agg_result = await db.execute(agg_query)
    agg = agg_result.one()

    # --- 参与人员明细（批量查询） ---
    participant_query = (
        select(
            DailyReport.user_id,
            User.name.label("user_name"),
            func.count(distinct(DailyReport.report_date)).label("work_days"),
            func.coalesce(func.sum(ReportItem.hours), 0).label("total_hours"),
            func.min(DailyReport.report_date).label("first_date"),
            func.max(DailyReport.report_date).label("last_date"),
        )
        .select_from(ReportItem)
        .join(DailyReport, ReportItem.daily_report_id == DailyReport.id)
        .join(User, DailyReport.user_id == User.id)
        .where(ReportItem.tag_id == tag_id)
        .group_by(DailyReport.user_id, User.name)
        .order_by(func.sum(ReportItem.hours).desc())
    )
    participant_result = await db.execute(participant_query)
    participants = [
        ParticipantDetail(
            user_id=row.user_id,
            user_name=row.user_name,
            work_days=row.work_days or 0,
            total_hours=float(row.total_hours or 0),
            first_date=row.first_date,
            last_date=row.last_date,
        )
        for row in participant_result.all()
    ]

    # --- 时间线（批量查询） ---
    timeline_query = (
        select(
            DailyReport.report_date,
            User.name.label("user_name"),
            ReportItem.content,
            ReportItem.hours,
            ReportItem.status,
        )
        .select_from(ReportItem)
        .join(DailyReport, ReportItem.daily_report_id == DailyReport.id)
        .join(User, DailyReport.user_id == User.id)
        .where(ReportItem.tag_id == tag_id)
        .order_by(DailyReport.report_date.desc(), User.name)
    )
    timeline_result = await db.execute(timeline_query)
    timeline = [
        TimelineItem(
            date=row.report_date,
            user_name=row.user_name,
            content=row.content,
            hours=float(row.hours) if row.hours is not None else None,
            status=row.status.value if row.status else "in_progress",
        )
        for row in timeline_result.all()
    ]

    return TaskTagDetail(
        tag_id=tag.id,
        tag_name=tag.name,
        category_id=tag.category_id,
        category_name=cat_name,
        total_hours=float(agg.total_hours or 0),
        work_days=agg.work_days or 0,
        participant_count=agg.participant_count or 0,
        participants=participants,
        timeline=timeline,
    )


@router.get("/personal", response_model=PersonalProfile)
async def get_personal_profile(
    user_id: int | None = None,
    month: str | None = Query(None, pattern=r"^\d{4}-\d{2}$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """个人工作画像：按标签分组的时间分布"""

    target_user_id = user_id if user_id is not None else current_user.id

    target_user = await db.get(User, target_user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="用户不存在")

    month_start, month_end = _parse_month(month)
    month_label = f"{month_start.year}-{month_start.month:02d}"

    # 查询该用户在指定月份的工作日数
    days_query = (
        select(func.count(distinct(DailyReport.report_date)))
        .where(
            DailyReport.user_id == target_user_id,
            DailyReport.report_date >= month_start,
            DailyReport.report_date <= month_end,
        )
    )
    days_result = await db.execute(days_query)
    work_days = days_result.scalar() or 0

    # 按标签分组统计耗时（包含未打标签的）
    tag_dist_query = (
        select(
            ReportItem.tag_id,
            func.coalesce(TaskTag.name, "未分类").label("tag_name"),
            func.coalesce(func.sum(ReportItem.hours), 0).label("total_hours"),
        )
        .select_from(ReportItem)
        .join(DailyReport, ReportItem.daily_report_id == DailyReport.id)
        .outerjoin(TaskTag, ReportItem.tag_id == TaskTag.id)
        .where(
            DailyReport.user_id == target_user_id,
            DailyReport.report_date >= month_start,
            DailyReport.report_date <= month_end,
        )
        .group_by(ReportItem.tag_id, TaskTag.name)
        .order_by(func.sum(ReportItem.hours).desc())
    )
    tag_dist_result = await db.execute(tag_dist_query)
    tag_rows = tag_dist_result.all()

    grand_total = sum(float(r.total_hours or 0) for r in tag_rows)

    distribution = []
    for row in tag_rows:
        hours = float(row.total_hours or 0)
        pct = round(hours / grand_total * 100, 1) if grand_total > 0 else 0
        distribution.append(PersonalTagDistribution(
            tag_id=row.tag_id,
            tag_name=row.tag_name,
            total_hours=hours,
            percentage=pct,
        ))

    return PersonalProfile(
        user_id=target_user_id,
        user_name=target_user.name,
        month=month_label,
        total_hours=grand_total,
        work_days=work_days,
        tag_distribution=distribution,
    )


@router.get("/team", response_model=TeamAnalysis)
async def get_team_analysis(
    team_id: int = Query(..., description="团队 ID"),
    month: str | None = Query(None, pattern=r"^\d{4}-\d{2}$"),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """团队工作分析：进行中任务列表、人员工时分布"""

    team = await db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在")

    month_start, month_end = _parse_month(month)
    month_label = f"{month_start.year}-{month_start.month:02d}"

    # 获取团队成员 ID 列表
    members_query = select(User.id, User.name).where(
        User.team_id == team_id, User.is_active == True
    )
    members_result = await db.execute(members_query)
    members = members_result.all()
    member_ids = [m.id for m in members]
    member_names = {m.id: m.name for m in members}

    if not member_ids:
        return TeamAnalysis(
            team_id=team.id, team_name=team.name, month=month_label,
        )

    # --- 团队进行中的任务（按标签聚合） ---
    active_tasks_query = (
        select(
            TaskTag.id.label("tag_id"),
            TaskTag.name.label("tag_name"),
            func.count(distinct(DailyReport.user_id)).label("participant_count"),
            func.coalesce(func.sum(ReportItem.hours), 0).label("total_hours"),
        )
        .select_from(ReportItem)
        .join(DailyReport, ReportItem.daily_report_id == DailyReport.id)
        .join(TaskTag, ReportItem.tag_id == TaskTag.id)
        .where(
            DailyReport.user_id.in_(member_ids),
            DailyReport.report_date >= month_start,
            DailyReport.report_date <= month_end,
        )
        .group_by(TaskTag.id, TaskTag.name)
        .order_by(func.sum(ReportItem.hours).desc())
    )
    active_result = await db.execute(active_tasks_query)
    active_tasks = [
        TeamTaskItem(
            tag_id=row.tag_id,
            tag_name=row.tag_name,
            participant_count=row.participant_count or 0,
            total_hours=float(row.total_hours or 0),
        )
        for row in active_result.all()
    ]

    # --- 人员工时分布 ---
    hours_query = (
        select(
            DailyReport.user_id,
            func.coalesce(func.sum(ReportItem.hours), 0).label("total_hours"),
        )
        .select_from(ReportItem)
        .join(DailyReport, ReportItem.daily_report_id == DailyReport.id)
        .where(
            DailyReport.user_id.in_(member_ids),
            DailyReport.report_date >= month_start,
            DailyReport.report_date <= month_end,
        )
        .group_by(DailyReport.user_id)
        .order_by(func.sum(ReportItem.hours).desc())
    )
    hours_result = await db.execute(hours_query)
    member_hours = [
        TeamMemberHours(
            user_id=row.user_id,
            user_name=member_names.get(row.user_id, ""),
            total_hours=float(row.total_hours or 0),
        )
        for row in hours_result.all()
    ]

    return TeamAnalysis(
        team_id=team.id,
        team_name=team.name,
        month=month_label,
        active_tasks=active_tasks,
        member_hours=member_hours,
    )
