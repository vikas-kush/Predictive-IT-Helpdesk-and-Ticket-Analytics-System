from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.user import User
from app.schemas.user import (
    AdminUserUpdate,
    PasswordChange,
    UserProfileUpdate,
    UserResponse,
)
from app.security import hash_password, verify_password

router = APIRouter(prefix="/users", tags=["Users & Profiles"])


# 1. READ OWN PROFILE (Any logged-in user)
@router.get("/me", response_model=UserResponse)
def read_own_profile(current_user: User = Depends(get_current_user)):
    return current_user


# 2. UPDATE OWN PROFILE (Name & Department)
@router.put("/me", response_model=UserResponse)
def update_own_profile(
    profile_data: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if profile_data.full_name is not None:
        current_user.full_name = profile_data.full_name
    if profile_data.department is not None:
        current_user.department = profile_data.department

    db.commit()
    db.refresh(current_user)
    return current_user


# 3. CHANGE OWN PASSWORD
@router.put("/me/password")
def change_own_password(
    password_data: PasswordChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not verify_password(password_data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    current_user.password_hash = hash_password(password_data.new_password)
    db.commit()
    return {"message": "Password updated successfully"}


# 4. LIST ALL USERS (Admin only, with optional role filter)
@router.get("/", response_model=List[UserResponse])
def list_all_users(
    role: Optional[str] = Query(None, description="Filter by role: customer, agent, admin"),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    return query.order_by(User.id.asc()).all()


# 5. GET SPECIFIC USER BY ID (Admin only)
@router.get("/{user_id}", response_model=UserResponse)
def get_user_by_id(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


# 6. UPDATE USER ROLE / DEPARTMENT / ACTIVE STATUS (Admin only)
@router.patch("/{user_id}", response_model=UserResponse)
def admin_update_user(
    user_id: int,
    update_data: AdminUserUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if update_data.role is not None:
        user.role = update_data.role
    if update_data.department is not None:
        user.department = update_data.department
    if update_data.is_active is not None:
        user.is_active = update_data.is_active

    db.commit()
    db.refresh(user)
    return user


# 7. DELETE USER (Admin only, prevents deleting yourself)
@router.delete("/{user_id}", status_code=status.HTTP_200_OK)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admins cannot delete their own active account",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    db.delete(user)
    db.commit()
    return {"message": f"User '{user.email}' deleted successfully"}
