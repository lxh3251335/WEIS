from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.organization import Department, Team
from app.models.report import DailyReport, ReportStatus
from app.models.user import User
from app.schemas.stats import RankingItem, SubmitOverview, TeamStats, UnsubmittedItem

router = APIRouter(prefix="/stats", tags=["统计"])


def _get_workdays(start: date, end: date) -> list[date]:
    """获取日期范围内的工作日（周一到周五）"""
    days = []
    current = start
    while current <= end:
        if current.weekday() < 5:
            days.append(current)
        current += timedelta(days=1)
    return days


@router.get("/overview", response_model=SubmitOverview)
async def get_overview(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    today = date.today()

    today_submitted_q = await db.execute(
        select(func.count(func.distinct(DailyReport.user_id))).where(
            DailyReport.report_date == today,
            DailyReport.status == ReportStatus.SUBMITTED,
        )
    )
    today_submitted = today_submitted_q.scalar() or 0

    total_q = await db.execute(
        select(func.count(User.id)).where(User.is_active == True)
    )
    today_total = total_q.scalar() or 0
    today_rate = round((today_submitted / today_total * 100) if today_total > 0 else 0, 1)

    month_start = today.replace(day=1)
    workdays = _get_workdays(month_start, today)
    month_rate = 0.0
    if workdays and today_total > 0:
        month_q = await db.execute(
            select(func.count(DailyReport.id)).where(
                DailyReport.report_date.in_(workdays),
                DailyReport.status == ReportStatus.SUBMITTED,
            )
        )
        month_submitted_total = month_q.scalar() or 0
        month_rate = round(month_submitted_total / (len(workdays) * today_total) * 100, 1)

    return SubmitOverview(
        today_submitted=today_submitted, today_total=today_total,
        today_rate=today_rate, month_rate=month_rate,
    )


@router.get("/ranking", response_model=list[RankingItem])
async def get_ranking(
    period: str = Query("month", regex="^(week|month)$"),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    today = date.today()
    if period == "week":
        start = today - timedelta(days=today.weekday())
    else:
        start = today.replace(day=1)

    workdays = _get_workdays(start, today)
    required_days = len(workdays)
    if required_days == 0:
        return []

    users_result = await db.execute(
        select(User).where(User.is_active == True).order_by(User.id)
    )
    users = users_result.scalars().all()
    user_ids = [u.id for u in users]

    submitted_counts_q = await db.execute(
        select(DailyReport.user_id, func.count(DailyReport.id))
        .where(
            DailyReport.user_id.in_(user_ids),
            DailyReport.report_date.between(start, today),
            DailyReport.status == ReportStatus.SUBMITTED,
        )
        .group_by(DailyReport.user_id)
    )
    submitted_counts = dict(submitted_counts_q.all())

    submitted_dates_q = await db.execute(
        select(DailyReport.user_id, DailyReport.report_date)
        .where(
            DailyReport.user_id.in_(user_ids),
            DailyReport.report_date >= start - timedelta(days=60),
            DailyReport.status == ReportStatus.SUBMITTED,
        )
    )
    user_dates = {}
    for uid, rd in submitted_dates_q.all():
        user_dates.setdefault(uid, set()).add(rd)

    team_ids = set(u.team_id for u in users if u.team_id)
    teams = {}
    departments = {}
    if team_ids:
        teams_q = await db.execute(select(Team).where(Team.id.in_(team_ids)))
        teams = {t.id: t for t in teams_q.scalars().all()}
        dept_ids = set(t.department_id for t in teams.values() if t.department_id)
        if dept_ids:
            depts_q = await db.execute(select(Department).where(Department.id.in_(dept_ids)))
            departments = {d.id: d for d in depts_q.scalars().all()}

    ranking = []
    for u in users:
        submitted_days = submitted_counts.get(u.id, 0)
        submit_rate = round(submitted_days / required_days * 100, 1) if required_days > 0 else 0

        dates = user_dates.get(u.id, set())
        streak = 0
        check_date = today
        while True:
            if check_date.weekday() >= 5:
                check_date -= timedelta(days=1)
                continue
            if check_date in dates:
                streak += 1
                check_date -= timedelta(days=1)
            else:
                break

        team_name = dept_name = None
        if u.team_id:
            team = teams.get(u.team_id)
            if team:
                team_name = team.name
                dept = departments.get(team.department_id)
                dept_name = dept.name if dept else None

        ranking.append(RankingItem(
            rank=0, user_id=u.id, user_name=u.name,
            department_name=dept_name, team_name=team_name,
            submitted_days=submitted_days, required_days=required_days,
            submit_rate=submit_rate, streak_days=streak,
        ))

    ranking.sort(key=lambda x: (-x.submit_rate, -x.streak_days))
    for i, item in enumerate(ranking):
        item.rank = i + 1

    return ranking


@router.get("/unsubmitted", response_model=list[UnsubmittedItem])
async def get_unsubmitted(
    period: str = Query("today", regex="^(today|week|month)$"),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    today = date.today()
    if period == "today":
        check_dates = [today] if today.weekday() < 5 else []
    elif period == "week":
        start = today - timedelta(days=today.weekday())
        check_dates = _get_workdays(start, today)
    else:
        start = today.replace(day=1)
        check_dates = _get_workdays(start, today)

    if not check_dates:
        return []

    users_result = await db.execute(select(User).where(User.is_active == True))
    users = users_result.scalars().all()
    user_ids = [u.id for u in users]

    submitted_q = await db.execute(
        select(DailyReport.user_id, DailyReport.report_date)
        .where(
            DailyReport.user_id.in_(user_ids),
            DailyReport.report_date.in_(check_dates),
            DailyReport.status == ReportStatus.SUBMITTED,
        )
    )
    submitted_set = set()
    for uid, rd in submitted_q.all():
        submitted_set.add((uid, rd))

    team_ids = set(u.team_id for u in users if u.team_id)
    teams = {}
    departments = {}
    if team_ids:
        teams_q = await db.execute(select(Team).where(Team.id.in_(team_ids)))
        teams = {t.id: t for t in teams_q.scalars().all()}
        dept_ids = set(t.department_id for t in teams.values() if t.department_id)
        if dept_ids:
            depts_q = await db.execute(select(Department).where(Department.id.in_(dept_ids)))
            departments = {d.id: d for d in depts_q.scalars().all()}

    result = []
    for u in users:
        missing = [d for d in check_dates if (u.id, d) not in submitted_set]
        if missing:
            team_name = dept_name = None
            if u.team_id:
                team = teams.get(u.team_id)
                if team:
                    team_name = team.name
                    dept = departments.get(team.department_id)
                    dept_name = dept.name if dept else None
            result.append(UnsubmittedItem(
                user_id=u.id, user_name=u.name,
                department_name=dept_name, team_name=team_name,
                missing_dates=missing, missing_count=len(missing),
            ))

    result.sort(key=lambda x: -x.missing_count)
    return result


@router.get("/team-stats", response_model=list[TeamStats])
async def get_team_stats(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    today = date.today()
    month_start = today.replace(day=1)
    workdays = _get_workdays(month_start, today)
    required_days = len(workdays)

    teams_result = await db.execute(select(Team).order_by(Team.id))
    all_teams = teams_result.scalars().all()

    if not all_teams:
        return []

    team_ids = [t.id for t in all_teams]

    members_q = await db.execute(
        select(User.team_id, func.count(User.id))
        .where(User.team_id.in_(team_ids), User.is_active == True)
        .group_by(User.team_id)
    )
    member_counts = dict(members_q.all())

    team_user_ids_q = await db.execute(
        select(User.id, User.team_id)
        .where(User.team_id.in_(team_ids), User.is_active == True)
    )
    user_team_map = {}
    for uid, tid in team_user_ids_q.all():
        user_team_map[uid] = tid

    submitted_q = await db.execute(
        select(DailyReport.user_id, func.count(DailyReport.id))
        .where(
            DailyReport.user_id.in_(list(user_team_map.keys())),
            DailyReport.report_date.between(month_start, today),
            DailyReport.status == ReportStatus.SUBMITTED,
        )
        .group_by(DailyReport.user_id)
    )
    user_submitted = dict(submitted_q.all())

    team_submitted = {}
    for uid, count in user_submitted.items():
        tid = user_team_map.get(uid)
        if tid:
            team_submitted[tid] = team_submitted.get(tid, 0) + count

    depts_q = await db.execute(select(Department))
    dept_map = {d.id: d.name for d in depts_q.scalars().all()}

    result = []
    for team in all_teams:
        mc = member_counts.get(team.id, 0)
        ts = team_submitted.get(team.id, 0)
        rate = round(ts / (mc * required_days) * 100, 1) if mc > 0 and required_days > 0 else 0
        today_q = await db.execute(
            select(func.count(func.distinct(DailyReport.user_id))).where(
                DailyReport.user_id.in_([uid for uid, tid in user_team_map.items() if tid == team.id]),
                DailyReport.report_date == today,
                DailyReport.status == ReportStatus.SUBMITTED,
            )
        )
        today_count = today_q.scalar() or 0
        today_rate = round(today_count / mc * 100, 1) if mc > 0 else 0

        result.append(TeamStats(
            team_id=team.id, team_name=team.name,
            department_name=dept_map.get(team.department_id, ""),
            total_members=mc, submit_rate=rate,
            today_rate=today_rate, month_rate=rate,
        ))

    result.sort(key=lambda x: -x.submit_rate)
    return result
