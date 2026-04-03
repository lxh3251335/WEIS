"""日报/周报/月报业务逻辑 Service 层"""
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import and_, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundException, ConflictException
from app.models.attachment import Attachment
from app.models.interaction import Comment, Like
from app.models.organization import Department, Team
from app.models.report import DailyReport, ReportItem, ReportStatus
from app.models.tag import TaskTag
from app.models.user import User


async def get_report_list_data(
    db: AsyncSession,
    report_ids: list[int],
    current_user_id: int,
) -> dict:
    """批量查询日报列表所需的所有关联数据，解决 N+1 问题"""
    if not report_ids:
        return {"users": {}, "teams": {}, "departments": {}, "items": {}, "tags": {}, "attachments": {}, "comments": {}, "like_counts": {}, "user_likes": set()}

    items_result = await db.execute(
        select(ReportItem).where(ReportItem.daily_report_id.in_(report_ids)).order_by(ReportItem.sort_order)
    )
    all_items = items_result.scalars().all()
    items_by_report = {}
    tag_ids = set()
    for item in all_items:
        items_by_report.setdefault(item.daily_report_id, []).append(item)
        if item.tag_id:
            tag_ids.add(item.tag_id)

    tags = {}
    if tag_ids:
        tags_result = await db.execute(select(TaskTag).where(TaskTag.id.in_(tag_ids)))
        tags = {t.id: t for t in tags_result.scalars().all()}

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
    user_likes = {r for (r,) in user_likes_result.all()}

    reports_result = await db.execute(
        select(DailyReport).where(DailyReport.id.in_(report_ids))
    )
    reports = reports_result.scalars().all()
    user_ids = set(r.user_id for r in reports) | cmt_user_ids

    users = {}
    if user_ids:
        users_result = await db.execute(select(User).where(User.id.in_(user_ids)))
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

    return {
        "users": users,
        "teams": teams,
        "departments": departments,
        "items": items_by_report,
        "tags": tags,
        "attachments": att_by_report,
        "comments": cmt_by_report,
        "like_counts": like_counts,
        "user_likes": user_likes,
    }
