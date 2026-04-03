import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api import auth, organization, daily_report, weekly_report, monthly_report, stats, tags, upload, notification, admin, analysis, system_config, export, task
from app.core.config import settings
from app.core.database import async_session, engine, Base
from app.core.exceptions import (
    AppException, app_exception_handler,
    integrity_error_handler,
)
from app.core.security import hash_password
from app.models.user import User, UserRole


async def init_admin():
    """首次启动时创建管理员账号"""
    async with async_session() as session:
        result = await session.execute(select(User).where(User.email == settings.ADMIN_EMAIL))
        if not result.scalar_one_or_none():
            admin_user = User(
                email=settings.ADMIN_EMAIL,
                name="系统管理员",
                hashed_password=hash_password(settings.ADMIN_PASSWORD),
                role=UserRole.ADMIN,
            )
            session.add(admin_user)
            await session.commit()


async def init_db():
    """自动创建所有表（如果不存在）"""
    import app.models  # noqa: ensure all models loaded
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await init_admin()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(IntegrityError, integrity_error_handler)

cors_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth.router, prefix="/api")
app.include_router(organization.router, prefix="/api")
app.include_router(daily_report.router, prefix="/api")
app.include_router(weekly_report.router, prefix="/api")
app.include_router(monthly_report.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(tags.router, prefix="/api")
app.include_router(upload.router, prefix="/api")
app.include_router(notification.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(analysis.router, prefix="/api")
app.include_router(system_config.router, prefix="/api")
app.include_router(export.router, prefix="/api")
app.include_router(task.router, prefix="/api")


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME}
