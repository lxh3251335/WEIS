from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.models.report import ItemStatus, ReportStatus


class ReportItemCreate(BaseModel):
    tag_id: int | None = None
    tag_name: str | None = None  # 可以直接传名称，后端自动创建标签
    content: str
    hours: Decimal | None = None
    progress: int = 0  # 完成进度 0-100
    notes: str | None = None  # 情况说明
    status: ItemStatus = ItemStatus.IN_PROGRESS
    sort_order: int = 0
    task_id: int | None = None  # 关联任务ID
    sync_task_progress: bool = False  # 是否同步更新任务进度


class ReportItemOut(BaseModel):
    id: int
    tag_id: int | None
    tag_name: str | None = None
    content: str
    hours: Decimal | None
    progress: int = 0
    notes: str | None = None
    status: ItemStatus
    sort_order: int
    task_id: int | None = None
    task_title: str | None = None

    model_config = {"from_attributes": True}


class DailyReportCreate(BaseModel):
    report_date: date
    items: list[ReportItemCreate]
    tomorrow_plan: str | None = None
    plan_priority: str | None = None
    plan_regular: str | None = None
    plan_followup: str | None = None
    issues: str | None = None
    coordination: str | None = None
    remark: str | None = None
    status: ReportStatus = ReportStatus.SUBMITTED


class DailyReportUpdate(BaseModel):
    items: list[ReportItemCreate] | None = None
    tomorrow_plan: str | None = None
    plan_priority: str | None = None
    plan_regular: str | None = None
    plan_followup: str | None = None
    issues: str | None = None
    coordination: str | None = None
    remark: str | None = None
    status: ReportStatus | None = None


class AttachmentOut(BaseModel):
    id: int
    filename: str
    original_name: str
    file_size: int
    file_type: str
    file_url: str

    model_config = {"from_attributes": True}


class CommentOut(BaseModel):
    id: int
    user_id: int
    user_name: str | None = None
    user_avatar: str | None = None
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DailyReportOut(BaseModel):
    id: int
    user_id: int
    user_name: str | None = None
    user_avatar: str | None = None
    department_name: str | None = None
    team_name: str | None = None
    report_date: date
    items: list[ReportItemOut] = []
    tomorrow_plan: str | None
    plan_priority: str | None = None
    plan_regular: str | None = None
    plan_followup: str | None = None
    issues: str | None = None
    coordination: str | None
    remark: str | None
    status: ReportStatus
    submitted_at: datetime | None
    attachments: list[AttachmentOut] = []
    comments: list[CommentOut] = []
    like_count: int = 0
    is_liked: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DailyReportListOut(BaseModel):
    total: int
    items: list[DailyReportOut]


class CommentCreate(BaseModel):
    content: str


class WeeklyReportCreate(BaseModel):
    year: int
    week_number: int
    week_start: date | None = None
    week_end: date | None = None
    summary: str
    next_week_plan: str | None = None
    project_progress: str | None = None
    coordination: str | None = None
    reflection: str | None = None
    status: ReportStatus = ReportStatus.SUBMITTED


class WeeklyReportUpdate(BaseModel):
    summary: str | None = None
    next_week_plan: str | None = None
    project_progress: str | None = None
    coordination: str | None = None
    reflection: str | None = None
    status: ReportStatus | None = None


class WeeklyReportOut(BaseModel):
    id: int
    user_id: int
    user_name: str | None = None
    department_name: str | None = None
    team_name: str | None = None
    year: int
    week_number: int
    week_start: date
    week_end: date
    summary: str
    next_week_plan: str | None
    project_progress: str | None
    coordination: str | None
    reflection: str | None
    status: ReportStatus
    submitted_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WeeklyReportListOut(BaseModel):
    total: int
    items: list[WeeklyReportOut]


class MonthlyReportCreate(BaseModel):
    year: int
    month: int
    summary: str
    achievements: str | None = None
    next_month_plan: str | None = None
    issues: str | None = None
    growth: str | None = None
    status: ReportStatus = ReportStatus.SUBMITTED


class MonthlyReportUpdate(BaseModel):
    summary: str | None = None
    achievements: str | None = None
    next_month_plan: str | None = None
    issues: str | None = None
    growth: str | None = None
    status: ReportStatus | None = None


class MonthlyReportOut(BaseModel):
    id: int
    user_id: int
    user_name: str | None = None
    department_name: str | None = None
    team_name: str | None = None
    year: int
    month: int
    summary: str
    achievements: str | None
    next_month_plan: str | None
    issues: str | None
    growth: str | None
    status: ReportStatus
    submitted_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MonthlyReportListOut(BaseModel):
    total: int
    items: list[MonthlyReportOut]
