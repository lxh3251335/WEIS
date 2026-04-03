import calendar
import io
from datetime import date, datetime

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.organization import Department, Team
from app.models.report import DailyReport, ReportItem, ReportStatus
from app.models.user import User

router = APIRouter(prefix="/export", tags=["数据导出"])

HEADER_FONT = Font(name="微软雅黑", bold=True, size=11, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
CELL_ALIGN = Alignment(vertical="center", wrap_text=True)


def _style_header(ws, headers: list[str]):
    """写入并美化表头行"""
    ws.append(headers)
    for col_idx, _ in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGN


def _to_streaming(wb: Workbook, filename: str) -> StreamingResponse:
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    encoded = filename.encode("utf-8").decode("latin-1", errors="replace")
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{encoded}"'},
    )


@router.get("/daily-reports")
async def export_daily_reports(
    start_date: date = Query(..., description="开始日期"),
    end_date: date = Query(..., description="结束日期"),
    user_id: int | None = Query(None, description="用户 ID（可选）"),
    team_id: int | None = Query(None, description="团队 ID（可选）"),
    _: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """导出日报数据为 Excel"""
    stmt = (
        select(DailyReport)
        .join(User, DailyReport.user_id == User.id)
        .outerjoin(Team, User.team_id == Team.id)
        .outerjoin(Department, Team.department_id == Department.id)
        .options(selectinload(DailyReport.items), selectinload(DailyReport.user))
        .where(
            and_(
                DailyReport.report_date >= start_date,
                DailyReport.report_date <= end_date,
                DailyReport.status == ReportStatus.SUBMITTED,
            )
        )
        .order_by(DailyReport.report_date, User.name)
    )

    if user_id:
        stmt = stmt.where(DailyReport.user_id == user_id)
    if team_id:
        stmt = stmt.where(User.team_id == team_id)

    result = await db.execute(stmt)
    reports = result.scalars().unique().all()

    user_ids = {r.user_id for r in reports}
    user_map: dict[int, tuple[str, str, str]] = {}
    if user_ids:
        user_stmt = (
            select(User, Team.name, Department.name)
            .outerjoin(Team, User.team_id == Team.id)
            .outerjoin(Department, Team.department_id == Department.id)
            .where(User.id.in_(user_ids))
        )
        rows = await db.execute(user_stmt)
        for u, team_name, dept_name in rows:
            user_map[u.id] = (u.name, dept_name or "", team_name or "")

    wb = Workbook()
    ws = wb.active
    ws.title = "日报数据"
    headers = ["日期", "姓名", "部门", "团队", "工作项", "耗时(h)", "状态"]
    _style_header(ws, headers)

    col_widths = [12, 10, 14, 14, 50, 10, 10]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w

    for report in reports:
        name, dept, team = user_map.get(report.user_id, ("", "", ""))
        if report.items:
            for item in report.items:
                status_text = "已完成" if item.status.value == "completed" else "进行中"
                ws.append([
                    report.report_date.strftime("%Y-%m-%d"),
                    name, dept, team,
                    item.content,
                    float(item.hours) if item.hours else "",
                    status_text,
                ])
        else:
            ws.append([
                report.report_date.strftime("%Y-%m-%d"),
                name, dept, team, "(无工作项)", "", "",
            ])

    filename = f"日报数据_{start_date}_{end_date}.xlsx"
    return _to_streaming(wb, filename)


@router.get("/stats")
async def export_stats(
    month: str = Query(..., description="月份，格式 YYYY-MM"),
    _: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """导出提交率统计为 Excel"""
    try:
        year, mon = map(int, month.split("-"))
    except (ValueError, AttributeError):
        from fastapi import HTTPException, status as http_status
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="month 格式应为 YYYY-MM")

    _, days_in_month = calendar.monthrange(year, mon)
    month_start = date(year, mon, 1)
    month_end = date(year, mon, days_in_month)

    workdays = 0
    for day in range(1, days_in_month + 1):
        d = date(year, mon, day)
        if d > date.today():
            break
        if d.weekday() < 5:
            workdays += 1

    users_result = await db.execute(
        select(User, Team.name, Department.name)
        .outerjoin(Team, User.team_id == Team.id)
        .outerjoin(Department, Team.department_id == Department.id)
        .where(User.is_active == True)
    )
    users_data = users_result.all()

    submit_counts_stmt = (
        select(DailyReport.user_id, func.count(DailyReport.id))
        .where(
            and_(
                DailyReport.report_date >= month_start,
                DailyReport.report_date <= month_end,
                DailyReport.status == ReportStatus.SUBMITTED,
            )
        )
        .group_by(DailyReport.user_id)
    )
    sc_result = await db.execute(submit_counts_stmt)
    submit_map = dict(sc_result.all())

    stats_rows = []
    for user, team_name, dept_name in users_data:
        submitted = submit_map.get(user.id, 0)
        rate = round(submitted / workdays * 100, 1) if workdays > 0 else 0
        stats_rows.append({
            "name": user.name,
            "dept": dept_name or "",
            "team": team_name or "",
            "submitted": submitted,
            "required": workdays,
            "rate": rate,
        })

    stats_rows.sort(key=lambda x: x["rate"], reverse=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "提交率统计"
    headers = ["排名", "姓名", "部门", "团队", "提交天数", "应提交天数", "提交率(%)"]
    _style_header(ws, headers)

    col_widths = [8, 10, 14, 14, 12, 12, 12]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w

    for rank, row in enumerate(stats_rows, 1):
        ws.append([
            rank, row["name"], row["dept"], row["team"],
            row["submitted"], row["required"], row["rate"],
        ])

    filename = f"提交率统计_{month}.xlsx"
    return _to_streaming(wb, filename)
