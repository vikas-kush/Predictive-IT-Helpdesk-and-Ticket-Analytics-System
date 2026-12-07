from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.audit_log import AuditLog
from app.models.category import Category
from app.models.sla_policy import SLAPolicy
from app.models.user import User
from app.schemas.admin import (
    AdminUserOut,
    AdminUserUpdate,
    CategoryCreate,
    CategoryOut,
    SLAPolicyOut,
    SLAPolicyUpsert,
)


router = APIRouter(prefix="/admin", tags=["Admin Management"])


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )
    return current_user


admin_only = Depends(get_current_admin)


@router.get("/users", response_model=list[AdminUserOut])
def list_all_users(
    db: Session = Depends(get_db),
    current_admin: User = admin_only,
):
    return db.query(User).order_by(User.id.asc()).all()


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user_role_or_status(
    user_id: int,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    current_admin: User = admin_only,
):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found.")

    if target_user.id == current_admin.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own admin account.")

    old_state = f"role={target_user.role}, active={target_user.is_active}"
    target_user.role = payload.role
    target_user.is_active = payload.is_active

    db.add(
        AuditLog(
            actor_id=current_admin.id,
            action="USER_UPDATED",
            target_type="user",
            target_id=target_user.id,
            details=f"{old_state} -> role={payload.role}, active={payload.is_active}",
        )
    )
    db.commit()
    db.refresh(target_user)
    return target_user


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    current_admin: User = admin_only,
):
    existing = db.query(Category).filter(Category.name.ilike(payload.name.strip())).first()
    if existing:
        raise HTTPException(status_code=400, detail="Category already exists.")

    cat = Category(name=payload.name.strip(), description=payload.description)
    db.add(cat)
    db.flush()

    db.add(
        AuditLog(
            actor_id=current_admin.id,
            action="CATEGORY_CREATED",
            target_type="category",
            target_id=cat.id,
            details=f"Created category '{cat.name}'",
        )
    )
    db.commit()
    db.refresh(cat)
    return cat


def _policy_to_out(p: SLAPolicy) -> SLAPolicyOut:
    resp = (
        getattr(p, "target_response_hours", None)
        if hasattr(p, "target_response_hours")
        else getattr(p, "response_time_hours", getattr(p, "response_hours", 0))
    )
    res = (
        getattr(p, "target_resolution_hours", None)
        if hasattr(p, "target_resolution_hours")
        else getattr(p, "resolution_time_hours", getattr(p, "resolution_hours", 0))
    )
    warn = getattr(p, "warning_threshold_percent", 75)
    return SLAPolicyOut(
        id=p.id,
        priority=p.priority,
        target_response_hours=resp,
        target_resolution_hours=res,
        warning_threshold_percent=warn,
    )


@router.get("/sla-policies", response_model=list[SLAPolicyOut])
def list_sla_policies(
    db: Session = Depends(get_db),
    current_admin: User = admin_only,
):
    policies = db.query(SLAPolicy).order_by(SLAPolicy.id.asc()).all()
    return [_policy_to_out(p) for p in policies]


@router.put("/sla-policies", response_model=SLAPolicyOut)
def upsert_sla_policy(
    payload: SLAPolicyUpsert,
    db: Session = Depends(get_db),
    current_admin: User = admin_only,
):
    policy = db.query(SLAPolicy).filter(SLAPolicy.priority == payload.priority).first()
    if not policy:
        policy = SLAPolicy(priority=payload.priority)
        db.add(policy)
        action = "SLA_POLICY_CREATED"
    else:
        action = "SLA_POLICY_UPDATED"

    for col in ("target_response_hours", "response_time_hours", "response_hours"):
        if hasattr(policy, col):
            setattr(policy, col, payload.target_response_hours)
            break

    for col in ("target_resolution_hours", "resolution_time_hours", "resolution_hours"):
        if hasattr(policy, col):
            setattr(policy, col, payload.target_resolution_hours)
            break

    if hasattr(policy, "warning_threshold_percent"):
        policy.warning_threshold_percent = payload.warning_threshold_percent

    db.flush()
    db.add(
        AuditLog(
            actor_id=current_admin.id,
            action=action,
            target_type="sla_policy",
            target_id=policy.id,
            details=f"{policy.priority}: resp={payload.target_response_hours}h, res={payload.target_resolution_hours}h",
        )
    )
    db.commit()
    db.refresh(policy)
    return _policy_to_out(policy)
