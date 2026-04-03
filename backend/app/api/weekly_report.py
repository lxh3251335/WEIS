from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.organization import Department, Team
from app.models.report import DailyReport, ReportItem, ReportStatus, WeeklyReport
from app.models.tag import TaskTag
from app.models.user import User, UserRole
from app.models.task import Task, TaskStatus
from app.schemas.report import (
    WeeklyReportCreate,
    WeeklyReportListOut,
    WeeklyReportOut,
    WeeklyReportUpdate,
)

router = APIRouter(prefix="/weekly-reports", tags=["周报"])


def get_iso_week_range(year: int, week: int) -> tuple[date, date]:
    # 1月4日一定在第一周
    jan4 = date(year, 1, 4)
    # 找到1月4日所在周的周一
    start_of_first_week = jan4 - timedelta(days=jan4.weekday())
    # 目标周的周一
    week_start = start_of_first_week + timedelta(weeks=week - 1)
    week_end = week_start + timedelta(days=6)
    return week_start, week_end


async def _build_weekly_out(
    report: WeeklyReport, db: AsyncSession,
) -> WeeklyReportOut:
    """构建单条周报输出，附带用户/部门/团队信息"""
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

    return WeeklyReportOut(
        id=report.id,
        user_id=report.user_id,
        user_name=user_name,
        department_name=dept_name,
        team_name=team_name,
        year=report.year,
        week_number=report.week_number,
        week_start=report.week_start,
        week_end=report.week_end,
        summary=report.summary,
        next_week_plan=report.next_week_plan,
        project_progress=report.project_progress,
        coordination=report.coordination,
        reflection=report.reflection,
        status=report.status,
        submitted_at=report.submitted_at,
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


async def _batch_build_weekly_outs(
    reports: list[WeeklyReport], db: AsyncSession,
) -> list[WeeklyReportOut]:
    """批量构建周报输出，减少 N+1 查询"""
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

        results.append(WeeklyReportOut(
            id=report.id,
            user_id=report.user_id,
            user_name=user.name if user else None,
            department_name=dept_name,
            team_name=team_name,
            year=report.year,
            week_number=report.week_number,
            week_start=report.week_start,
            week_end=report.week_end,
            summary=report.summary,
            next_week_plan=report.next_week_plan,
            project_progress=report.project_progress,
            coordination=report.coordination,
            reflection=report.reflection,
            status=report.status,
            submitted_at=report.submitted_at,
            created_at=report.created_at,
            updated_at=report.updated_at,
        ))
    return results


@router.get("/import-daily")
async def import_daily_reports(
    year: int,
    week_number: int,
    scope: str = Query("personal", description="导入范围：personal或team"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """导入指定周日期范围内的日报，按日期分组汇总工作项"""
    week_start, week_end = get_iso_week_range(year, week_number)
    
    query = select(DailyReport).where(
        DailyReport.status == ReportStatus.SUBMITTED,
        DailyReport.report_date.between(week_start, week_end),
    )
    
    if scope == "team" and user.role in [UserRole.LEADER, UserRole.MANAGER] and user.team_id:
        # 获取同团队或部门下的所有员工ID (这里简化为同团队)
        team_users_result = await db.execute(select(User.id).where(User.team_id == user.team_id))
        team_user_ids = team_users_result.scalars().all()
        query = query.where(DailyReport.user_id.in_(team_user_ids))
    else:
        query = query.where(DailyReport.user_id == user.id)

    result = await db.execute(query.order_by(DailyReport.report_date))
    daily_reports = result.scalars().all()
    if not daily_reports:
        return {"summary": "", "message": "该周无已提交日报"}

    report_ids = [r.id for r in daily_reports]
    items_result = await db.execute(
        select(ReportItem)
        .where(ReportItem.daily_report_id.in_(report_ids))
        .order_by(ReportItem.sort_order)
    )
    all_items = items_result.scalars().all()
    items_by_report: dict[int, list] = {}
    tag_ids = set()
    for item in all_items:
        items_by_report.setdefault(item.daily_report_id, []).append(item)
        if item.tag_id:
            tag_ids.add(item.tag_id)

    tags: dict = {}
    if tag_ids:
        tags_result = await db.execute(select(TaskTag).where(TaskTag.id.in_(tag_ids)))
        tags = {t.id: t for t in tags_result.scalars().all()}

    if scope == "team":
        # 获取用户名字
        user_ids = list(set(r.user_id for r in daily_reports))
        users_result = await db.execute(select(User.id, User.name).where(User.id.in_(user_ids)))
        users_map = {row.id: row.name for row in users_result}
        
        # 按人员分组
        reports_by_user = {}
        for dr in daily_reports:
            reports_by_user.setdefault(dr.user_id, []).append(dr)
            
        lines: list[str] = []
        for uid, user_reports in reports_by_user.items():
            u_name = users_map.get(uid, "未知")
            lines.append(f"【{u_name}】")
            for dr in user_reports:
                day_str = dr.report_date.strftime("%m-%d")
                day_items = items_by_report.get(dr.id, [])
                if day_items:
                    item_texts = []
                    for item in day_items:
                        tag_name = tags[item.tag_id].name if item.tag_id and item.tag_id in tags else ""
                        prefix = f"[{tag_name}] " if tag_name else ""
                        item_texts.append(f"  - {prefix}{item.content}")
                    lines.append(f"  {day_str}:")
                    lines.extend(item_texts)
            lines.append("") # 空行分隔
        return {"summary": "\n".join(lines).strip()}
    else:
        # 个人日报导入逻辑
        lines: list[str] = []
        for dr in daily_reports:
            day_str = dr.report_date.strftime("%m-%d (%a)")
            day_items = items_by_report.get(dr.id, [])
            if day_items:
                item_texts = []
                for item in day_items:
                    tag_name = tags[item.tag_id].name if item.tag_id and item.tag_id in tags else ""
                    prefix = f"[{tag_name}] " if tag_name else ""
                    hours = f" ({item.hours}h)" if item.hours else ""
                    item_texts.append(f"  - {prefix}{item.content}{hours}")
                lines.append(f"{day_str}:")
                lines.extend(item_texts)
            else:
                lines.append(f"{day_str}: (无工作项)")

        return {"summary": "\n".join(lines)}


@router.get("/smart-generate")
async def smart_generate_weekly(
    year: int,
    week_number: int,
    scope: str = "personal",
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    智能生成周报内容
    自动将日报分类为：本周完成、进行中工作、问题与风险、下周计划
    同时汇总关联任务的进度变化
    """
    week_start, week_end = get_iso_week_range(year, week_number)
    
    # 确定用户范围
    if scope == "team" and user.role.value in ("leader", "manager", "admin"):
        team_result = await db.execute(select(User).where(User.team_id == user.team_id))
        team_users = team_result.scalars().all()
        user_ids = [u.id for u in team_users]
    else:
        user_ids = [user.id]
    
    # 获取日报
    query = select(DailyReport).where(
        DailyReport.user_id.in_(user_ids),
        DailyReport.report_date.between(week_start, week_end),
    ).order_by(DailyReport.report_date, DailyReport.user_id)
    result = await db.execute(query)
    daily_reports = result.scalars().all()
    
    if not daily_reports:
        return {
            "completed": "",
            "in_progress": "",
            "issues": "",
            "next_week": "",
            "task_summary": "",
            "summary": "",
        }
    
    # 获取工作项
    report_ids = [r.id for r in daily_reports]
    items_result = await db.execute(
        select(ReportItem).where(ReportItem.daily_report_id.in_(report_ids))
    )
    all_items = items_result.scalars().all()
    
    # 获取标签
    tag_ids = set(i.tag_id for i in all_items if i.tag_id)
    tags = {}
    if tag_ids:
        tags_result = await db.execute(select(TaskTag).where(TaskTag.id.in_(tag_ids)))
        tags = {t.id: t for t in tags_result.scalars().all()}
    
    # 获取关联任务
    task_ids = set(i.task_id for i in all_items if i.task_id)
    tasks = {}
    if task_ids:
        tasks_result = await db.execute(select(Task).where(Task.id.in_(task_ids)))
        tasks = {t.id: t for t in tasks_result.scalars().all()}
    
    # 获取用户名
    users_result = await db.execute(select(User).where(User.id.in_(user_ids)))
    users = {u.id: u for u in users_result.scalars().all()}
    
    # 按日报分组工作项
    items_by_report = {}
    for item in all_items:
        items_by_report.setdefault(item.daily_report_id, []).append(item)
    
    # 分类整理
    completed = []  # 已完成项目
    in_progress = []  # 进行中
    issues = []  # 问题
    next_plans = []  # 下周计划（从日报的明日计划中提取）
    task_progress = {}  # 任务进度追踪
    
    for dr in daily_reports:
        user_prefix = f"【{users[dr.user_id].name}】" if scope == "team" else ""
        day_items = items_by_report.get(dr.id, [])
        
        for item in day_items:
            tag_name = tags[item.tag_id].name if item.tag_id and item.tag_id in tags else ""
            tag_prefix = f"[{tag_name}] " if tag_name else ""
            text = f"{user_prefix}{tag_prefix}{item.content}"
            
            if item.progress >= 100:
                completed.append(f"- {text}")
            else:
                in_progress.append(f"- {text} (进度{item.progress}%)")
            
            # 追踪任务进度
            if item.task_id and item.task_id in tasks:
                task = tasks[item.task_id]
                if task.id not in task_progress:
                    task_progress[task.id] = {
                        "title": task.title,
                        "status": task.status.value,
                        "progress": task.progress,
                        "hours": 0,
                    }
                if item.hours:
                    task_progress[task.id]["hours"] += float(item.hours)
        
        # 提取问题
        if dr.issues:
            try:
                import json
                parsed_issues = json.loads(dr.issues)
                for issue in parsed_issues:
                    problem = issue.get('problem', '')
                    solution = issue.get('solution', '')
                    if problem:
                        issues.append(f"- {user_prefix}{problem}")
                        if solution:
                            issues.append(f"  解决方案: {solution}")
            except:
                pass
        
        # 最后一天的计划作为下周计划参考
        if dr.report_date == week_end or dr == daily_reports[-1]:
            if dr.plan_priority:
                next_plans.append(f"- {user_prefix}【优先】{dr.plan_priority}")
            if dr.plan_regular:
                next_plans.append(f"- {user_prefix}{dr.plan_regular}")
    
    # 去重
    completed = list(dict.fromkeys(completed))
    in_progress = list(dict.fromkeys(in_progress))
    
    # 构建任务进度汇总
    task_summary_lines = []
    for tid, tinfo in task_progress.items():
        status_text = {
            "todo": "待办",
            "in_progress": "进行中",
            "blocked": "阻塞",
            "done": "已完成",
        }.get(tinfo["status"], tinfo["status"])
        task_summary_lines.append(
            f"- 【{tinfo['title']}】{status_text} {tinfo['progress']}% (本周投入{tinfo['hours']}h)"
        )
    
    # 构建结构化输出
    smart_result = {
        "completed": "\n".join(completed[:20]) if completed else "（无完成项）",
        "in_progress": "\n".join(in_progress[:10]) if in_progress else "（无进行中工作）",
        "issues": "\n".join(issues[:10]) if issues else "（无问题与风险）",
        "next_week": "\n".join(next_plans[:10]) if next_plans else "（待补充）",
        "task_summary": "\n".join(task_summary_lines) if task_summary_lines else "（无关联任务）",
    }
    
    # 生成完整摘要
    summary_lines = [
        "## 一、本周完成", smart_result["completed"], "",
        "## 二、进行中工作", smart_result["in_progress"], "",
    ]
    
    # 只有当有任务进度时才添加任务汇总
    if task_summary_lines:
        summary_lines.extend(["## 三、任务进度", smart_result["task_summary"], ""])
        summary_lines.extend(["## 四、问题与风险", smart_result["issues"], ""])
        summary_lines.extend(["## 五、下周计划", smart_result["next_week"]])
    else:
        summary_lines.extend(["## 三、问题与风险", smart_result["issues"], ""])
        summary_lines.extend(["## 四、下周计划", smart_result["next_week"]])
    
    smart_result["summary"] = "\n".join(summary_lines)
    
    return smart_result


@router.post("", response_model=WeeklyReportOut)
async def create_weekly_report(
    data: WeeklyReportCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    existing = await db.execute(
        select(WeeklyReport).where(
            WeeklyReport.user_id == user.id,
            WeeklyReport.year == data.year,
            WeeklyReport.week_number == data.week_number,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="该周周报已存在，请使用编辑功能")

    week_start, week_end = get_iso_week_range(data.year, data.week_number)
    
    report = WeeklyReport(
        user_id=user.id,
        year=data.year,
        week_number=data.week_number,
        week_start=data.week_start or week_start,
        week_end=data.week_end or week_end,
        summary=data.summary,
        next_week_plan=data.next_week_plan,
        project_progress=data.project_progress,
        coordination=data.coordination,
        reflection=data.reflection,
        status=data.status,
        submitted_at=datetime.now(timezone.utc) if data.status == ReportStatus.SUBMITTED else None,
    )
    db.add(report)
    await db.flush()
    await db.refresh(report)
    return await _build_weekly_out(report, db)


@router.put("/{report_id}", response_model=WeeklyReportOut)
async def update_weekly_report(
    report_id: int,
    data: WeeklyReportUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(WeeklyReport, report_id)
    if not report or report.user_id != user.id:
        raise HTTPException(status_code=404, detail="周报不存在")

    if data.summary is not None:
        report.summary = data.summary
    if data.next_week_plan is not None:
        report.next_week_plan = data.next_week_plan
    if data.project_progress is not None:
        report.project_progress = data.project_progress
    if data.coordination is not None:
        report.coordination = data.coordination
    if data.reflection is not None:
        report.reflection = data.reflection
    if data.status is not None:
        report.status = data.status
        if data.status == ReportStatus.SUBMITTED and not report.submitted_at:
            report.submitted_at = datetime.now(timezone.utc)

    await db.flush()
    await db.refresh(report)
    return await _build_weekly_out(report, db)


@router.get("", response_model=WeeklyReportListOut)
async def list_weekly_reports(
    year: int | None = None,
    week_number: int | None = None,
    user_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """全员周报列表（仅已提交），支持按年+周次筛选"""
    query = select(WeeklyReport).where(WeeklyReport.status == ReportStatus.SUBMITTED)
    if year is not None:
        query = query.where(WeeklyReport.year == year)
    if week_number is not None:
        query = query.where(WeeklyReport.week_number == week_number)
    if user_id is not None:
        query = query.where(WeeklyReport.user_id == user_id)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    result = await db.execute(
        query.order_by(WeeklyReport.year.desc(), WeeklyReport.week_number.desc(), WeeklyReport.submitted_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )
    reports = list(result.scalars().all())
    items = await _batch_build_weekly_outs(reports, db)
    return WeeklyReportListOut(total=total, items=items)


@router.get("/my", response_model=WeeklyReportListOut)
async def list_my_weekly_reports(
    year: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """我的周报列表（含草稿）"""
    query = select(WeeklyReport).where(WeeklyReport.user_id == user.id)
    if year is not None:
        query = query.where(WeeklyReport.year == year)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    result = await db.execute(
        query.order_by(WeeklyReport.year.desc(), WeeklyReport.week_number.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )
    reports = list(result.scalars().all())
    items = await _batch_build_weekly_outs(reports, db)
    return WeeklyReportListOut(total=total, items=items)


@router.get("/{report_id}", response_model=WeeklyReportOut)
async def get_weekly_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(WeeklyReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="周报不存在")
    return await _build_weekly_out(report, db)


@router.delete("/{report_id}")
async def delete_weekly_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await db.get(WeeklyReport, report_id)
    if not report or report.user_id != user.id:
        raise HTTPException(status_code=404, detail="周报不存在")
    await db.delete(report)
    return {"message": "删除成功"}
