"""
任务管理数据模型
支持周会任务系统、待办清单、任务分配与进度跟踪
"""
from datetime import datetime, date
from enum import Enum
from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime, 
    ForeignKey, Enum as SQLEnum, Boolean, JSON
)
from sqlalchemy.orm import relationship
from app.core.database import Base


class TaskStatus(str, Enum):
    """任务状态"""
    TODO = "todo"           # 待办
    IN_PROGRESS = "in_progress"  # 进行中
    BLOCKED = "blocked"     # 阻塞
    DONE = "done"           # 已完成
    CANCELLED = "cancelled" # 已取消


class TaskPriority(str, Enum):
    """任务优先级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TaskSource(str, Enum):
    """任务来源"""
    MEETING = "meeting"     # 周会
    MANUAL = "manual"       # 手动创建
    DAILY = "daily"         # 日报生成
    IMPORT = "import"       # 导入


class Task(Base):
    """任务主表"""
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, comment="任务标题")
    description = Column(Text, nullable=True, comment="任务描述")
    
    # 状态与优先级
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.TODO, comment="任务状态")
    priority = Column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM, comment="优先级")
    progress = Column(Integer, default=0, comment="完成进度 0-100")
    
    # 时间相关
    due_date = Column(Date, nullable=True, comment="截止日期")
    start_date = Column(Date, nullable=True, comment="开始日期")
    completed_at = Column(DateTime, nullable=True, comment="完成时间")
    
    # 任务来源
    source = Column(SQLEnum(TaskSource), default=TaskSource.MANUAL, comment="任务来源")
    source_id = Column(Integer, nullable=True, comment="来源ID(如周会ID)")
    
    # 关联关系
    creator_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="创建人")
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="总负责人(主任务)")
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="执行人(子任务)")
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True, comment="所属团队")
    parent_id = Column(Integer, ForeignKey("tasks.id"), nullable=True, comment="父任务ID")
    
    # 主任务标记
    is_parent = Column(Boolean, default=False, comment="是否为主任务(有子任务)")
    
    # 扩展字段
    tags = Column(JSON, default=list, comment="标签列表")
    estimated_hours = Column(Integer, nullable=True, comment="预估工时(小时)")
    actual_hours = Column(Integer, nullable=True, comment="实际工时(小时)")
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    creator = relationship("User", foreign_keys=[creator_id], backref="created_tasks")
    owner = relationship("User", foreign_keys=[owner_id], backref="owned_tasks")
    assignee = relationship("User", foreign_keys=[assignee_id], backref="assigned_tasks")
    team = relationship("Team", backref="tasks")
    parent = relationship("Task", remote_side=[id], backref="subtasks")
    comments = relationship("TaskComment", back_populates="task", cascade="all, delete-orphan")
    
    @property
    def subtask_count(self):
        """子任务数量"""
        return len(self.subtasks) if self.subtasks else 0
    
    @property
    def completed_subtask_count(self):
        """已完成子任务数量"""
        if not self.subtasks:
            return 0
        return sum(1 for t in self.subtasks if t.status == TaskStatus.DONE)


class TaskComment(Base):
    """任务评论/进度更新"""
    __tablename__ = "task_comments"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False, comment="评论内容")
    
    # 进度更新相关
    progress_before = Column(Integer, nullable=True, comment="更新前进度")
    progress_after = Column(Integer, nullable=True, comment="更新后进度")
    status_before = Column(String(20), nullable=True, comment="更新前状态")
    status_after = Column(String(20), nullable=True, comment="更新后状态")
    
    created_at = Column(DateTime, default=datetime.now)
    
    # 关系
    task = relationship("Task", back_populates="comments")
    user = relationship("User", backref="task_comments")


class DailyReportTask(Base):
    """日报-任务关联表"""
    __tablename__ = "daily_report_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    daily_report_id = Column(Integer, ForeignKey("daily_reports.id"), nullable=False)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    work_hours = Column(Integer, default=0, comment="该日投入工时(小时)")
    progress_update = Column(Integer, nullable=True, comment="本次进度更新")
    note = Column(Text, nullable=True, comment="进度说明")
    created_at = Column(DateTime, default=datetime.now)
    
    # 关系
    daily_report = relationship("DailyReport", backref="task_links")
    task = relationship("Task", backref="daily_links")
