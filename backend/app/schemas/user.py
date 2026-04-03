from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models.user import UserRole


class UserRegister(BaseModel):
    email: EmailStr
    name: str
    password: str
    phone: str | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    phone: str | None
    avatar: str | None
    role: UserRole
    team_id: int | None
    team_name: str | None = None
    department_name: str | None = None
    dingtalk_user_id: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    avatar: str | None = None
    dingtalk_user_id: str | None = None


class UserAdminUpdate(BaseModel):
    name: str | None = None
    role: UserRole | None = None
    team_id: int | None = None
    is_active: bool | None = None


class UserAdminCreate(BaseModel):
    """管理员创建用户"""
    email: EmailStr
    name: str
    password: str
    phone: str | None = None
    role: UserRole = UserRole.EMPLOYEE
    team_id: int | None = None


class PasswordChange(BaseModel):
    old_password: str
    new_password: str
