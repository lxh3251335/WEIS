import enum
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ReportStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"


class ItemStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class DailyReport(Base):
    __tablename__ = "daily_reports"
    __table_args__ = (UniqueConstraint("user_id", "report_date", name="uq_user_daily"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    report_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    tomorrow_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    plan_priority: Mapped[str | None] = mapped_column(Text, nullable=True)
    plan_regular: Mapped[str | None] = mapped_column(Text, nullable=True)
    plan_followup: Mapped[str | None] = mapped_column(Text, nullable=True)
    issues: Mapped[str | None] = mapped_column(Text, nullable=True)
    coordination: Mapped[str | None] = mapped_column(Text, nullable=True)
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ReportStatus] = mapped_column(Enum(ReportStatus), default=ReportStatus.DRAFT, nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship("User", back_populates="daily_reports")
    items = relationship("ReportItem", back_populates="daily_report", cascade="all, delete-orphan")
    attachments = relationship(
        "Attachment",
        primaryjoin="and_(Attachment.report_type=='daily', foreign(Attachment.report_id)==DailyReport.id)",
        cascade="all, delete-orphan",
        viewonly=True,
    )
    comments = relationship(
        "Comment",
        primaryjoin="and_(Comment.report_type=='daily', foreign(Comment.report_id)==DailyReport.id)",
        cascade="all, delete-orphan",
        viewonly=True,
    )
    likes = relationship(
        "Like",
        primaryjoin="and_(Like.report_type=='daily', foreign(Like.report_id)==DailyReport.id)",
        cascade="all, delete-orphan",
        viewonly=True,
    )


class ReportItem(Base):
    __tablename__ = "report_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    daily_report_id: Mapped[int] = mapped_column(Integer, ForeignKey("daily_reports.id"), nullable=False)
    tag_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("task_tags.id"), nullable=True)
    task_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("tasks.id"), nullable=True)  # 关联任务
    content: Mapped[str] = mapped_column(Text, nullable=False)
    hours: Mapped[Decimal | None] = mapped_column(Numeric(4, 1), nullable=True)
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # 完成进度 0-100
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)  # 情况说明
    status: Mapped[ItemStatus] = mapped_column(Enum(ItemStatus), default=ItemStatus.IN_PROGRESS, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    daily_report = relationship("DailyReport", back_populates="items")
    tag = relationship("TaskTag", back_populates="report_items")
    task = relationship("Task", backref="report_items")


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"
    __table_args__ = (UniqueConstraint("user_id", "year", "week_number", name="uq_user_weekly"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    week_end: Mapped[date] = mapped_column(Date, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    next_week_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    project_progress: Mapped[str | None] = mapped_column(Text, nullable=True)
    coordination: Mapped[str | None] = mapped_column(Text, nullable=True)
    reflection: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ReportStatus] = mapped_column(Enum(ReportStatus), default=ReportStatus.DRAFT, nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship("User", back_populates="weekly_reports")


class MonthlyReport(Base):
    __tablename__ = "monthly_reports"
    __table_args__ = (UniqueConstraint("user_id", "year", "month", name="uq_user_monthly"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    achievements: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_month_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    issues: Mapped[str | None] = mapped_column(Text, nullable=True)
    growth: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ReportStatus] = mapped_column(Enum(ReportStatus), default=ReportStatus.DRAFT, nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship("User", back_populates="monthly_reports")
