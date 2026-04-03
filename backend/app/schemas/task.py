"""
任务管理 Pydantic Schemas
"""
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field
from app.models.task import TaskStatus, TaskPriority, TaskSource


# ============ 任务基础 ============

class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    progress: int = Field(default=0, ge=0, le=100)
    due_date: Optional[date] = None
    start_date: Optional[date] = None
    owner_id: Optional[int] = None
    assignee_id: Optional[int] = None
    team_id: Optional[int] = None
    parent_id: Optional[int] = None
    tags: List[str] = []
    estimated_hours: Optional[int] = None


class TaskCreate(TaskBase):
    source: TaskSource = TaskSource.MANUAL
    source_id: Optional[int] = None
    is_parent: bool = False


class SubtaskCreate(BaseModel):
    """子任务创建"""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    assignee_id: Optional[int] = None
    due_date: Optional[date] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    estimated_hours: Optional[int] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    progress: Optional[int] = Field(None, ge=0, le=100)
    due_date: Optional[date] = None
    start_date: Optional[date] = None
    owner_id: Optional[int] = None
    assignee_id: Optional[int] = None
    team_id: Optional[int] = None
    tags: Optional[List[str]] = None
    estimated_hours: Optional[int] = None
    actual_hours: Optional[int] = None
    is_parent: Optional[bool] = None


class SubtaskOut(BaseModel):
    """子任务输出"""
    id: int
    title: str
    status: TaskStatus
    priority: TaskPriority
    progress: int
    due_date: Optional[date]
    assignee_id: Optional[int]
    assignee_name: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class TaskOut(TaskBase):
    id: int
    source: TaskSource
    source_id: Optional[int]
    creator_id: int
    actual_hours: Optional[int]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    is_parent: bool = False
    
    # 关联信息
    creator_name: Optional[str] = None
    owner_name: Optional[str] = None
    assignee_name: Optional[str] = None
    team_name: Optional[str] = None
    subtask_count: int = 0
    completed_subtask_count: int = 0
    comment_count: int = 0
    subtasks: List[SubtaskOut] = []
    
    class Config:
        from_attributes = True


class TaskBrief(BaseModel):
    """任务简要信息，用于列表展示"""
    id: int
    title: str
    status: TaskStatus
    priority: TaskPriority
    progress: int
    due_date: Optional[date]
    owner_id: Optional[int]
    owner_name: Optional[str] = None
    assignee_id: Optional[int]
    assignee_name: Optional[str] = None
    tags: List[str]
    is_parent: bool = False
    parent_id: Optional[int] = None
    subtask_count: int = 0
    completed_subtask_count: int = 0
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ 任务评论 ============

class TaskCommentCreate(BaseModel):
    content: str = Field(..., min_length=1)
    progress_update: Optional[int] = Field(None, ge=0, le=100)
    status_update: Optional[TaskStatus] = None


class TaskCommentOut(BaseModel):
    id: int
    task_id: int
    user_id: int
    user_name: Optional[str] = None
    content: str
    progress_before: Optional[int]
    progress_after: Optional[int]
    status_before: Optional[str]
    status_after: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ 日报任务关联 ============

class DailyReportTaskCreate(BaseModel):
    task_id: int
    work_hours: int = Field(default=0, ge=0)
    progress_update: Optional[int] = Field(None, ge=0, le=100)
    note: Optional[str] = None


class DailyReportTaskOut(BaseModel):
    id: int
    daily_report_id: int
    task_id: int
    task_title: Optional[str] = None
    work_hours: int
    progress_update: Optional[int]
    note: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ 任务统计 ============

class TaskStats(BaseModel):
    total: int = 0
    todo: int = 0
    in_progress: int = 0
    blocked: int = 0
    done: int = 0
    cancelled: int = 0
    overdue: int = 0


class TaskKanbanColumn(BaseModel):
    status: TaskStatus
    label: str
    tasks: List[TaskBrief]
    count: int


class TaskKanbanBoard(BaseModel):
    columns: List[TaskKanbanColumn]
    stats: TaskStats
