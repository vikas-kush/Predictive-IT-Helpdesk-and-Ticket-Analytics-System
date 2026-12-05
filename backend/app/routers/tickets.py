from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user
from app.models.audit_log import AuditLog
from app.models.category import Category
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.ticket import CategoryResponse, TicketCreate, TicketResponse

router = APIRouter(prefix="/tickets", tags=["Tickets (Customer Portal)"])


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


# 1. GET ALL CATEGORIES (For the ticket submission dropdown)
@router.get("/categories", response_model=List[CategoryResponse])
def get_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Category).order_by(Category.id.asc()).all()


# 2. SUBMIT A NEW TICKET (Customer Portal)
@router.post("/", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Validate category_id if provided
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

    # Record initial creation in audit_logs
    log = AuditLog(
        ticket_id=new_ticket.id,
        changed_by=current_user.id,
        action="Ticket Created",
        old_value=None,
        new_value="Open",
    )
    db.add(log)
    db.commit()

    return _format_ticket(new_ticket, db)


# 3. GET "MY TICKETS" (Tickets created by the logged-in customer)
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


# 4. GET SINGLE TICKET DETAILS (Owner, Agent, or Admin only)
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
