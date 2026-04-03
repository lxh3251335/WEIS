from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class TaskTagStats(BaseModel):
    """任务标签统计项"""
    tag_id: int
    tag_name: str
    category_id: int | None = None
    category_name: str | None = None
    total_hours: float = 0
    work_days: int = 0
    participant_count: int = 0
    last_update_date: date | None = None
    has_completed: bool = False
    has_in_progress: bool = False


class TaskTagListResponse(BaseModel):
    items: list[TaskTagStats]
    total: int


class ParticipantDetail(BaseModel):
    """参与人员明细"""
    user_id: int
    user_name: str
    work_days: int = 0
    total_hours: float = 0
    first_date: date | None = None
    last_date: date | None = None


class TimelineItem(BaseModel):
    """时间线条目"""
    date: date
    user_name: str
    content: str
    hours: float | None = None
    status: str


class TaskTagDetail(BaseModel):
    """任务详情"""
    tag_id: int
    tag_name: str
    category_id: int | None = None
    category_name: str | None = None
    total_hours: float = 0
    work_days: int = 0
    participant_count: int = 0
    participants: list[ParticipantDetail] = []
    timeline: list[TimelineItem] = []


class PersonalTagDistribution(BaseModel):
    """个人标签时间分布"""
    tag_id: int | None = None
    tag_name: str
    total_hours: float = 0
    percentage: float = 0


class PersonalProfile(BaseModel):
    """个人工作画像"""
    user_id: int
    user_name: str
    month: str
    total_hours: float = 0
    work_days: int = 0
    tag_distribution: list[PersonalTagDistribution] = []


class TeamTaskItem(BaseModel):
    """团队进行中的任务"""
    tag_id: int
    tag_name: str
    participant_count: int = 0
    total_hours: float = 0


class TeamMemberHours(BaseModel):
    """团队成员工时"""
    user_id: int
    user_name: str
    total_hours: float = 0


class TeamAnalysis(BaseModel):
    """团队工作分析"""
    team_id: int
    team_name: str
    month: str
    active_tasks: list[TeamTaskItem] = []
    member_hours: list[TeamMemberHours] = []
