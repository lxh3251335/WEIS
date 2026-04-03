import logging
from datetime import date, datetime, timezone

import httpx
from sqlalchemy import and_, select

from app.core.config import settings
from app.core.database import get_sync_db
from app.models.notification import Notification
from app.models.report import DailyReport, ReportStatus
from app.models.user import User
from app.tasks import celery_app

logger = logging.getLogger(__name__)


def _get_unsubmitted_users(session) -> list[User]:
    """查询今日未提交日报的活跃用户"""
    today = date.today()
    submitted_user_ids = (
        select(DailyReport.user_id)
        .where(
            and_(
                DailyReport.report_date == today,
                DailyReport.status == ReportStatus.SUBMITTED,
            )
        )
    )
    result = session.execute(
        select(User).where(
            and_(
                User.is_active == True,
                User.id.notin_(submitted_user_ids),
            )
        )
    )
    return list(result.scalars().all())


def _create_notifications(session, users: list[User], reminder_type: str):
    """为未提交用户创建站内通知"""
    today_str = date.today().strftime("%Y-%m-%d")
    title = "日报提醒" if reminder_type == "first" else "日报催交提醒"
    content = (
        f"您今日（{today_str}）的日报尚未提交，请尽快填写。"
        if reminder_type == "first"
        else f"您今日（{today_str}）的日报仍未提交，请立即填写！"
    )
    for user in users:
        notification = Notification(
            user_id=user.id,
            title=title,
            content=content,
            type="reminder",
            link="/daily-report",
        )
        session.add(notification)
    session.flush()


def _send_dingtalk_notifications(users: list[User], reminder_type: str):
    """尝试通过钉钉发送提醒消息（失败仅记录日志）"""
    if not settings.DINGTALK_APP_KEY:
        logger.info("钉钉未配置，跳过钉钉推送")
        return

    dingtalk_users = [u for u in users if u.dingtalk_user_id]
    if not dingtalk_users:
        logger.info("无钉钉绑定用户，跳过钉钉推送")
        return

    try:
        token_url = "https://oapi.dingtalk.com/gettoken"
        with httpx.Client(timeout=10) as client:
            resp = client.get(token_url, params={
                "appkey": settings.DINGTALK_APP_KEY,
                "appsecret": settings.DINGTALK_APP_SECRET,
            })
            token_data = resp.json()
            access_token = token_data.get("access_token")
            if not access_token:
                logger.error("获取钉钉 access_token 失败: %s", token_data)
                return

            user_id_list = ",".join(u.dingtalk_user_id for u in dingtalk_users)
            today_str = date.today().strftime("%Y-%m-%d")
            msg_content = (
                f"日报提醒：您今日（{today_str}）的日报尚未提交，请尽快填写。"
                if reminder_type == "first"
                else f"日报催交：您今日（{today_str}）的日报仍未提交，请立即填写！"
            )

            send_url = "https://oapi.dingtalk.com/topapi/message/corpconversation/asyncsend_v2"
            send_resp = client.post(
                send_url,
                params={"access_token": access_token},
                json={
                    "agent_id": settings.DINGTALK_AGENT_ID,
                    "userid_list": user_id_list,
                    "msg": {
                        "msgtype": "text",
                        "text": {"content": msg_content},
                    },
                },
            )
            send_data = send_resp.json()
            if send_data.get("errcode") == 0:
                logger.info("钉钉推送成功，用户数: %d", len(dingtalk_users))
            else:
                logger.error("钉钉推送失败: %s", send_data)
    except Exception:
        logger.exception("钉钉推送异常")


@celery_app.task(name="app.tasks.reminder.send_daily_reminder")
def send_daily_reminder(reminder_type: str = "first"):
    """发送日报提醒（站内通知 + 钉钉）"""
    logger.info("开始发送日报提醒: type=%s", reminder_type)

    with get_sync_db() as session:
        users = _get_unsubmitted_users(session)
        if not users:
            logger.info("所有用户今日已提交日报，无需提醒")
            return

        logger.info("未提交日报用户数: %d", len(users))
        _create_notifications(session, users, reminder_type)

    _send_dingtalk_notifications(users, reminder_type)
    logger.info("日报提醒完成: type=%s", reminder_type)
