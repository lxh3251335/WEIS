from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.core.deps import get_current_user, get_current_leader, get_visible_user_ids
from app.models.notification import Notification
from app.models.user import User
from pydantic import BaseModel
from datetime import datetime, date

router = APIRouter(prefix="/notifications", tags=["通知"])


class NotificationOut(BaseModel):
    id: int
    title: str
    content: str
    type: str
    is_read: bool
    link: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=list[NotificationOut])
async def list_notifications(
    is_read: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(Notification).where(Notification.user_id == user.id)
    if is_read is not None:
        query = query.where(Notification.is_read == is_read)
    result = await db.execute(
        query.order_by(Notification.created_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )
    return result.scalars().all()


@router.get("/unread-count")
async def unread_count(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(func.count(Notification.id)).where(
            Notification.user_id == user.id, Notification.is_read == False
        )
    )
    return {"count": result.scalar() or 0}


@router.put("/{notification_id}/read")
async def mark_read(
    notification_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    notif = await db.get(Notification, notification_id)
    if not notif or notif.user_id != user.id:
        return {"message": "ok"}
    notif.is_read = True
    await db.flush()
    return {"message": "ok"}


@router.put("/read-all")
async def mark_all_read(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await db.execute(
        update(Notification).where(
            Notification.user_id == user.id, Notification.is_read == False
        ).values(is_read=True)
    )
    return {"message": "ok"}


class ReminderRequest(BaseModel):
    user_ids: List[int]
    report_date: date | None = None


@router.post("/send-reminder")
async def send_daily_report_reminder(
    data: ReminderRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_leader),  # 需要组长及以上权限
):
    """发送日报提交提醒（需要组长及以上权限）"""
    from app.models.report import DailyReport, ReportStatus
    
    if not data.report_date:
        data.report_date = date.today()
    
    # 检查权限：只能提醒自己可见范围内的用户
    visible_ids = await get_visible_user_ids(db, current_user, include_self=False)
    
    if visible_ids is not None:
        # 过滤掉不在可见范围内的用户
        data.user_ids = [uid for uid in data.user_ids if uid in visible_ids]
    
    if not data.user_ids:
        return {"message": "没有需要提醒的用户", "sent_count": 0}
    
    # 检查哪些用户还没提交
    reports_result = await db.execute(
        select(DailyReport.user_id).where(
            DailyReport.report_date == data.report_date,
            DailyReport.user_id.in_(data.user_ids),
            DailyReport.status == ReportStatus.SUBMITTED
        )
    )
    submitted_ids = {row[0] for row in reports_result.all()}
    
    # 只提醒未提交的用户
    remind_ids = [uid for uid in data.user_ids if uid not in submitted_ids]
    
    if not remind_ids:
        return {"message": "所有用户已提交日报", "sent_count": 0}
    
    # 创建提醒通知
    date_str = data.report_date.strftime("%Y-%m-%d")
    notifications = []
    for user_id in remind_ids:
        notif = Notification(
            user_id=user_id,
            title="日报提交提醒",
            content=f"请及时提交 {date_str} 的日报",
            type="reminder",
            link="/daily/write",
        )
        notifications.append(notif)
    
    db.add_all(notifications)
    await db.commit()
    
    return {
        "message": f"已发送 {len(notifications)} 条提醒",
        "sent_count": len(notifications),
        "reminded_user_ids": remind_ids,
    }


@router.post("/send-batch-reminder")
async def send_batch_reminder_to_unsubmitted(
    report_date: date | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_leader),  # 需要组长及以上权限
):
    """向所有未提交日报的用户发送提醒（需要组长及以上权限）"""
    from app.models.report import DailyReport, ReportStatus
    
    if not report_date:
        report_date = date.today()
    
    # 获取可见用户
    visible_ids = await get_visible_user_ids(db, current_user, include_self=False)
    
    if visible_ids is None:
        users_result = await db.execute(
            select(User.id).where(User.is_active == True)
        )
    else:
        if not visible_ids:
            return {"message": "没有可提醒的用户", "sent_count": 0}
        users_result = await db.execute(
            select(User.id).where(User.id.in_(visible_ids), User.is_active == True)
        )
    
    all_user_ids = [row[0] for row in users_result.all()]
    
    # 获取已提交的
    reports_result = await db.execute(
        select(DailyReport.user_id).where(
            DailyReport.report_date == report_date,
            DailyReport.user_id.in_(all_user_ids),
            DailyReport.status == ReportStatus.SUBMITTED
        )
    )
    submitted_ids = {row[0] for row in reports_result.all()}
    
    # 未提交的用户
    remind_ids = [uid for uid in all_user_ids if uid not in submitted_ids]
    
    if not remind_ids:
        return {"message": "所有用户已提交日报", "sent_count": 0}
    
    # 创建提醒通知
    date_str = report_date.strftime("%Y-%m-%d")
    notifications = []
    for user_id in remind_ids:
        notif = Notification(
            user_id=user_id,
            title="日报提交提醒",
            content=f"请及时提交 {date_str} 的日报",
            type="reminder",
            link="/daily/write",
        )
        notifications.append(notif)
    
    db.add_all(notifications)
    await db.commit()
    
    return {
        "message": f"已发送 {len(notifications)} 条提醒",
        "sent_count": len(notifications),
    }
