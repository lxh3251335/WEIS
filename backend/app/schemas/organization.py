from datetime import datetime

from pydantic import BaseModel


class DepartmentCreate(BaseModel):
    name: str
    description: str | None = None
    manager_id: int | None = None


class DepartmentUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    manager_id: int | None = None


class DepartmentOut(BaseModel):
    id: int
    name: str
    description: str | None
    manager_id: int | None
    manager_name: str | None = None
    team_count: int = 0
    member_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class TeamCreate(BaseModel):
    name: str
    department_id: int
    leader_id: int | None = None


class TeamUpdate(BaseModel):
    name: str | None = None
    department_id: int | None = None
    leader_id: int | None = None


class TeamOut(BaseModel):
    id: int
    name: str
    department_id: int
    department_name: str | None = None
    leader_id: int | None
    leader_name: str | None = None
    member_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}
