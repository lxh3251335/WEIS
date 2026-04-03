from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.organization import Department, Team
from app.models.report import MonthlyReport, ReportStatus, WeeklyReport
from app.models.user import User
from app.schemas.report import (
    MonthlyReportCreate,
    MonthlyReportListOut,
    MonthlyReportOut,
    MonthlyReportUpdate,
)

router = APIRouter(prefix="/monthly-reports", tags=["月报"])


async def _build_monthly_out(
    report: MonthlyReport, db: AsyncSession,
) -> MonthlyReportOut:
    """构建单条月报输出"""
    user = await db.get(User, report.user_id)
    user_name = user.name if user else None
    team_name = dept_name = None
    if user and user.team_id:
        team = await db.get(Team, user.team_id)
        if team:
            team_name = team.name
            if team.department_id:
                dept = await db.get(Department, team.department_id)
                dept_name = dept.name if dept else None

    return MonthlyReportOut(
        id=report.id,
        user_id=report.user_id,
        user_name=user_name,
        department_name=dept_name,
        team_name=team_name,
        year=report.year,
        month=report.month,
        summary=report.summary,
        achievements=report.achievements,
        next_month_plan=report.next_month_plan,
        issues=report.issues,
        growth=report.growth,
        status=report.status,
        submitted_at=report.submitted_at,
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


async def _batch_build_monthly_outs(
    reports: list[MonthlyReport], db: AsyncSession,
) -> list[MonthlyReportOut]:
    """批量构建月报输出"""
    if not reports:
        return []

    user_ids = list(set(r.user_id for r in reports))
    users_result = await db.execute(select(User).where(User.id.in_(user_ids)))
    users = {u.id: u for u in users_result.scalars().all()}

    team_ids = set(u.team_id for u in users.values() if u.team_id)
    teams: dict = {}
    departments: dict = {}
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

        results.append(MonthlyReportOut(
            id=report.id,
            user_id=report.user_id,
            user_name=user.name if user else None,
            department_name=dept_name,
            team_name=team_name,
            year=report.year,
            month=report.month,
            summary=report.summary,
            achievements=report.achievements,
            next_month_plan=report.next_month_plan,
            issues=report.issues,
            growth=report.growth,
            status=report.status,
            submitted_at=report.submitted_at,
            created_at=report.created_at,
            updated_at=report.updated_at,
        ))
    return results


@router.get("/import-weekly")
async def import_weekly_reports(
    year: int,
    month: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """导入指定年月的周报内容，按周次排序汇总"""
    from calendar import monthrange
    from datetime import date

    first_day = date(year, month, 1)
    _, last_day_num = monthrange(year, month)
    last_day = date(year, month, last_day_num)

    result = await db.execute(
        select(WeeklyReport)
        .where(
            WeeklyReport.user_id == user.id,
            WeeklyReport.status == ReportStatus.SUBMITTED,
            WeeklyReport.week_start <= last_day,
            WeeklyReport.week_end >= first_day,
        )
        .order_by(WeeklyReport.week_number)
    )
    weekly_reports = result.scalars().all()
    if not weekly_reports:
        return {"summary": "", "achievements": "", "message": "该月无已提交周报"}

    summary_lines: list[str] = []
    for wr in weekly_reports:
        header = f"第{wr.week_number}周 ({wr.week_start.strftime('%m-%d')} ~ {wr.week_end.strftime('%m-%d')}):"
        summary_lines.append(header)
        if wr.summary:
            for line in wr.summary.strip().splitlines():
                summary_lines.append(f"  {line}")
        if wr.project_progress:
            summary_lines.append(f"  [项目进展] {wr.project_progress.strip()}")
        summary_lines.append("")

    next_plan = ""
    if weekly_reports:
        last_wr = weekly_reports[-1]
        if last_wr.next_week_plan:
            next_plan = last_wr.next_week_plan

    return {
        "summary": "\n".join(summary_lines).strip(),
        "achievements": "",
        "next_month_plan": next_plan,
    }


@router.post("", response_model=MonthlyReportOut)
async def create_monthly_report(
    data: MonthlyReportCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    existing = await db.execute(
        select(MonthlyReport).where(
            MonthlyReport.user_id == user.id,
            MonthlyReport.year == data.year,
            MonthlyReport.month == data.month,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="该月月报已存在，请使用编辑功能")

    report = MonthlyReport(
        user_id=user.id,
        year=data.year,
        month=data.month,
        summary=data.summary,
        achievements=data.achievements,
        next_month_plan=data.next_month_plan,
        issues=data.issues,
        growth=data.growth,
        status=data.status,
        submitted_at=datetime.now(timezone.utc) if data.status == ReportStatus.SUBMITTED else None,
    )
    db.add(report)
    await db.flush()
    await db.refresh(report)
    return await _build_monthly_out(report, db)


@router.put("/{report_id}", response_model=MonthlyReportOut)
async def update_monthly_report(
    report_id: int,
    data: MonthlyReportUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(MonthlyReport, report_id)
    if not report or report.user_id != user.id:
        raise HTTPException(status_code=404, detail="月报不存在")

    if data.summary is not None:
        report.summary = data.summary
    if data.achievements is not None:
        report.achievements = data.achievements
    if data.next_month_plan is not None:
        report.next_month_plan = data.next_month_plan
    if data.issues is not None:
        report.issues = data.issues
    if data.growth is not None:
        report.growth = data.growth
    if data.status is not None:
        report.status = data.status
        if data.status == ReportStatus.SUBMITTED and not report.submitted_at:
            report.submitted_at = datetime.now(timezone.utc)

    await db.flush()
    await db.refresh(report)
    return await _build_monthly_out(report, db)


@router.get("", response_model=MonthlyReportListOut)
async def list_monthly_reports(
    year: int | None = None,
    month: int | None = None,
    user_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """全员月报列表（仅已提交），支持按年+月筛选"""
    query = select(MonthlyReport).where(MonthlyReport.status == ReportStatus.SUBMITTED)
    if year is not None:
        query = query.where(MonthlyReport.year == year)
    if month is not None:
        query = query.where(MonthlyReport.month == month)
    if user_id is not None:
        query = query.where(MonthlyReport.user_id == user_id)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    result = await db.execute(
        query.order_by(MonthlyReport.year.desc(), MonthlyReport.month.desc(), MonthlyReport.submitted_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )
    reports = list(result.scalars().all())
    items = await _batch_build_monthly_outs(reports, db)
    return MonthlyReportListOut(total=total, items=items)


@router.get("/my", response_model=MonthlyReportListOut)
async def list_my_monthly_reports(
    year: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """我的月报列表（含草稿）"""
    query = select(MonthlyReport).where(MonthlyReport.user_id == user.id)
    if year is not None:
        query = query.where(MonthlyReport.year == year)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    result = await db.execute(
        query.order_by(MonthlyReport.year.desc(), MonthlyReport.month.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )
    reports = list(result.scalars().all())
    items = await _batch_build_monthly_outs(reports, db)
    return MonthlyReportListOut(total=total, items=items)


@router.get("/{report_id}", response_model=MonthlyReportOut)
async def get_monthly_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(MonthlyReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="月报不存在")
    return await _build_monthly_out(report, db)


@router.delete("/{report_id}")
async def delete_monthly_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(MonthlyReport, report_id)
    if not report or report.user_id != user.id:
        raise HTTPException(status_code=404, detail="月报不存在")
    await db.delete(report)
    return {"message": "删除成功"}
