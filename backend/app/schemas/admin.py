from pydantic import BaseModel, Field


class AdminUserUpdate(BaseModel):
    role: str = Field(..., pattern="^(customer|agent|admin)$")
    is_active: bool


class AdminUserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    department: str | None = None
    is_active: bool

    class Config:
        from_attributes = True


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=255)


class CategoryOut(BaseModel):
    id: int
    name: str
    description: str | None = None

    class Config:
        from_attributes = True


class SLAPolicyUpsert(BaseModel):
    priority: str = Field(..., pattern="^(Low|Medium|High|Critical)$")
    target_response_hours: float = Field(..., gt=0)
    target_resolution_hours: float = Field(..., gt=0)
    warning_threshold_percent: int = Field(default=75, ge=10, le=99)


class SLAPolicyOut(SLAPolicyUpsert):
    id: int

    class Config:
        from_attributes = True
