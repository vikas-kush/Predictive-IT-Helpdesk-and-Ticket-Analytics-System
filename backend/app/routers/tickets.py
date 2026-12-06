from app.schemas.ticket import (
    AuditLogResponse,
    CategoryResponse,
    CommentCreate,
    CommentResponse,
    TicketAgentUpdate,
    TicketCreate,
    TicketResponse,
)

from app.services.ticket_lifecycle import apply_status_transition

from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user, require_agent_or_admin
from app.models.audit_log import AuditLog
from app.models.category import Category
from app.models.comment import Comment
from app.models.ticket import Ticket
from app.models.user import User



router = APIRouter(prefix="/tickets", tags=["Tickets & Agent Desk"])


def _format_ticket(ticket: Ticket, db: Session) -> dict:
    category = db.query(Category).filter(Category.id == ticket.category_id).first()
    return {
        "id": ticket.id,
        "title": ticket.title,
        "description": ticket.description,
        "category_id": ticket.category_id,
        "category_name": category.name if category else "Uncategorized",
        "priority": ticket.priority,
        "status": ticket.status,
        "estimated_resolution_hours": ticket.estimated_resolution_hours,
        "sla_due_at": ticket.sla_due_at,
        "created_by": ticket.created_by,
        "assigned_to": ticket.assigned_to,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
    }


# 1. GET ALL CATEGORIES
@router.get("/categories", response_model=List[CategoryResponse])
def get_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Category).order_by(Category.id.asc()).all()


# 2. GET ALL AGENTS & ADMINS (For Agent Desk reassignment dropdown)
@router.get("/agents")
def get_available_agents(
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_agent_or_admin),
):
    agents = (
        db.query(User)
        .filter(User.role.in_(["agent", "admin"]), User.is_active == True)
        .order_by(User.full_name.asc())
        .all()
    )
    return [{"id": a.id, "full_name": a.full_name, "role": a.role} for a in agents]


# 3. SUBMIT A NEW TICKET (Customer Portal)
@router.post("/", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if ticket_data.category_id is not None:
        category = db.query(Category).filter(Category.id == ticket_data.category_id).first()
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected category does not exist",
            )

    new_ticket = Ticket(
        title=ticket_data.title.strip(),
        description=ticket_data.description.strip(),
        category_id=ticket_data.category_id,
        priority=ticket_data.priority,
        status="Open",
        created_by=current_user.id,
    )
    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)

    db.add(
        AuditLog(
            ticket_id=new_ticket.id,
            changed_by=current_user.id,
            action="Ticket Created",
            old_value=None,
            new_value="Open",
        )
    )
    db.commit()

    return _format_ticket(new_ticket, db)


# 4. GET "MY TICKETS" (Customer's own tickets)
@router.get("/my", response_model=List[TicketResponse])
def get_my_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tickets = (
        db.query(Ticket)
        .filter(Ticket.created_by == current_user.id)
        .order_by(Ticket.created_at.desc())
        .all()
    )
    return [_format_ticket(t, db) for t in tickets]


# 5. AGENT DESK: SEARCH & FILTER ALL TICKETS
@router.get("/", response_model=List[TicketResponse])
def search_and_filter_tickets(
    search: Optional[str] = Query(None, description="Search keyword in title or description"),
    status_filter: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = Query(None),
    category_id: Optional[int] = Query(None),
    assigned_to: Optional[int] = Query(None),
    unassigned_only: bool = Query(False),
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_agent_or_admin),
):
    query = db.query(Ticket)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(or_(Ticket.title.ilike(term), Ticket.description.ilike(term)))
    if status_filter:
        query = query.filter(Ticket.status == status_filter)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if category_id is not None:
        query = query.filter(Ticket.category_id == category_id)
    if unassigned_only:
        query = query.filter(Ticket.assigned_to.is_(None))
    elif assigned_to is not None:
        query = query.filter(Ticket.assigned_to == assigned_to)

    tickets = query.order_by(Ticket.created_at.desc()).all()
    return [_format_ticket(t, db) for t in tickets]


# 6. GET SINGLE TICKET DETAILS
@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket_detail(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if current_user.role == "customer" and ticket.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own tickets",
        )

    return _format_ticket(ticket, db)


# 7. AGENT DESK: UPDATE STATUS, PRIORITY, CATEGORY, OR REASSIGN
@router.patch("/{ticket_id}", response_model=TicketResponse)
def update_ticket_by_agent(
    ticket_id: int,
    update_data: TicketAgentUpdate,
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_agent_or_admin),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    logs_to_add = []

    if update_data.status is not None and update_data.status != ticket.status:
        apply_status_transition(ticket, update_data.status, staff_user.id, db)


    if update_data.priority is not None and update_data.priority != ticket.priority:
        logs_to_add.append(
            AuditLog(
                ticket_id=ticket.id,
                changed_by=staff_user.id,
                action="Priority Changed",
                old_value=ticket.priority,
                new_value=update_data.priority,
            )
        )
        ticket.priority = update_data.priority

    if update_data.category_id is not None and update_data.category_id != ticket.category_id:
        logs_to_add.append(
            AuditLog(
                ticket_id=ticket.id,
                changed_by=staff_user.id,
                action="Category Updated",
                old_value=str(ticket.category_id),
                new_value=str(update_data.category_id),
            )
        )
        ticket.category_id = update_data.category_id

    if update_data.assigned_to is not None and update_data.assigned_to != ticket.assigned_to:
        assignee = db.query(User).filter(User.id == update_data.assigned_to).first()
        if not assignee or assignee.role not in ("agent", "admin"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assigned user must be an active agent or admin",
            )
        logs_to_add.append(
            AuditLog(
                ticket_id=ticket.id,
                changed_by=staff_user.id,
                action="Ticket Reassigned",
                old_value=str(ticket.assigned_to) if ticket.assigned_to else "Unassigned",
                new_value=f"{assignee.full_name} (ID: {assignee.id})",
            )
        )
        ticket.assigned_to = assignee.id

    for log in logs_to_add:
        db.add(log)

    db.commit()
    db.refresh(ticket)
    return _format_ticket(ticket, db)


# 8. COMMENTS: ADD COMMENT TO A TICKET
@router.post("/{ticket_id}/comments", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
def add_ticket_comment(
    ticket_id: int,
    comment_data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if current_user.role == "customer" and ticket.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only comment on your own tickets",
        )

    # Customers cannot post internal staff-only notes
    is_internal = comment_data.is_internal if current_user.role in ("agent", "admin") else False

    new_comment = Comment(
        ticket_id=ticket.id,
        user_id=current_user.id,
        comment=comment_data.comment.strip(),
        is_internal=is_internal,
    )
    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)

    return {
        "id": new_comment.id,
        "ticket_id": new_comment.ticket_id,
        "user_id": new_comment.user_id,
        "author_name": current_user.full_name,
        "author_role": current_user.role,
        "comment": new_comment.comment,
        "is_internal": new_comment.is_internal,
        "created_at": new_comment.created_at,
    }


# 9. COMMENTS: LIST COMMENTS ON A TICKET
@router.get("/{ticket_id}/comments", response_model=List[CommentResponse])
def get_ticket_comments(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if current_user.role == "customer" and ticket.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    query = db.query(Comment).filter(Comment.ticket_id == ticket_id)
    # Hide internal agent notes from customers
    if current_user.role == "customer":
        query = query.filter(Comment.is_internal == False)

    comments = query.order_by(Comment.created_at.asc()).all()
    results = []
    for c in comments:
        author = db.query(User).filter(User.id == c.user_id).first()
        results.append(
            {
                "id": c.id,
                "ticket_id": c.ticket_id,
                "user_id": c.user_id,
                "author_name": author.full_name if author else "Unknown",
                "author_role": author.role if author else "user",
                "comment": c.comment,
                "is_internal": c.is_internal,
                "created_at": c.created_at,
            }
        )
    return results


# 10. AUDIT HISTORY: GET FULL CHANGE LOG FOR A TICKET
@router.get("/{ticket_id}/audit-logs", response_model=List[AuditLogResponse])
def get_ticket_audit_logs(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if current_user.role == "customer" and ticket.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    logs = (
        db.query(AuditLog)
        .filter(AuditLog.ticket_id == ticket_id)
        .order_by(AuditLog.created_at.asc())
        .all()
    )
    results = []
    for log in logs:
        actor = db.query(User).filter(User.id == log.changed_by).first()
        results.append(
            {
                "id": log.id,
                "ticket_id": log.ticket_id,
                "changed_by": log.changed_by,
                "actor_name": actor.full_name if actor else "System",
                "action": log.action,
                "old_value": log.old_value,
                "new_value": log.new_value,
                "created_at": log.created_at,
            }
        )
    return results

