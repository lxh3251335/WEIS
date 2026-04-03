from datetime import date

from pydantic import BaseModel


class RankingItem(BaseModel):
    rank: int
    user_id: int
    user_name: str
    department_name: str | None = None
    team_name: str | None = None
    submitted_days: int
    required_days: int
    submit_rate: float
    streak_days: int = 0


class UnsubmittedItem(BaseModel):
    user_id: int
    user_name: str
    department_name: str | None = None
    team_name: str | None = None
    missing_dates: list[date] = []
    missing_count: int = 0


class SubmitOverview(BaseModel):
    today_submitted: int
    today_total: int
    today_rate: float
    month_rate: float


class TeamStats(BaseModel):
    team_id: int
    team_name: str
    department_name: str | None = ""
    total_members: int = 0
    submit_rate: float
    today_rate: float = 0
    month_rate: float = 0
