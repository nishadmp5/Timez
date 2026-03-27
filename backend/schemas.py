from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from models import RoleEnum

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: Optional[RoleEnum] = RoleEnum.employee

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: RoleEnum

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

class ProjectCreate(BaseModel):
    name: str
    client_name: Optional[str] = None
    status: Optional[str] = "active"

class ProjectResponse(BaseModel):
    id: int
    name: str
    client_name: Optional[str] = None
    status: str

    class Config:
        from_attributes = True

class TaskCreate(BaseModel):
    project_id: int
    assigned_to: Optional[int] = None
    title: str
    allotted_seconds: Optional[int] = 0
    status: Optional[str] = "pending"

class TaskResponse(BaseModel):
    id: int
    project_id: int
    assigned_to: Optional[int] = None
    title: str
    allotted_seconds: int
    status: str
    logged_time_seconds: Optional[int] = 0

    class Config:
        from_attributes = True

class TimeLogCreate(BaseModel):
    task_id: int
    start_time: datetime
    end_time: datetime

class TimeLogResponse(BaseModel):
    id: int
    task_id: int
    user_id: int
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: int

    class Config:
        from_attributes = True

class ActiveEmployeeLog(BaseModel):
    user_id: int
    email: str
    task_id: Optional[int] = None
    task_title: Optional[str] = None
    start_time: Optional[datetime] = None
    allotted_seconds: Optional[int] = None

class RealtimeResponse(BaseModel):
    total_hours_today: float
    employees: List[ActiveEmployeeLog]
