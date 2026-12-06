from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class CategoryResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# Customer ticket submission payload (with strict input validation)
class TicketCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=200, description="Short summary of the issue")
    description: str = Field(..., min_length=10, max_length=3000, description="Detailed explanation")
    category_id: Optional[int] = Field(None, description="Optional category ID (ML will auto-predict later)")
    priority: Literal["Low", "Medium", "High", "Critical"] = "Medium"


class TicketResponse(BaseModel):
    id: int
    title: str
    description: str
    category_id: Optional[int]
    category_name: Optional[str] = None
    priority: str
    status: str
    estimated_resolution_hours: Optional[float] = None
    sla_due_at: Optional[datetime] = None
    created_by: int
    assigned_to: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# Agent / Admin ticket update (status, priority, category, or reassignment)
class TicketAgentUpdate(BaseModel):
    status: Optional[Literal["Open", "In Progress", "On Hold", "Resolved", "Closed"]] = None
    priority: Optional[Literal["Low", "Medium", "High", "Critical"]] = None
    category_id: Optional[int] = None
    assigned_to: Optional[int] = None


# Comment creation schema
class CommentCreate(BaseModel):
    comment: str = Field(..., min_length=1, max_length=2000)
    is_internal: bool = False


# Comment response schema
class CommentResponse(BaseModel):
    id: int
    ticket_id: int
    user_id: int
    author_name: str
    author_role: str
    comment: str
    is_internal: bool
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

# AuditLogResponse - added during week6
class AuditLogResponse(BaseModel):
    id: int
    ticket_id: int
    changed_by: int
    actor_name: str
    action: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

