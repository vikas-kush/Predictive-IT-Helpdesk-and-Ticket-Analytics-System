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
