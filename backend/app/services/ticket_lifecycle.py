from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog
from app.models.ticket import Ticket

# Valid state-machine transitions for IT support tickets
ALLOWED_TRANSITIONS: dict[str, list[str]] = {
    "Open": ["In Progress", "On Hold", "Resolved"],
    "In Progress": ["On Hold", "Resolved", "Open"],
    "On Hold": ["In Progress", "Resolved"],
    "Resolved": ["Closed", "In Progress"],  # Can be closed or reopened
    "Closed": ["In Progress"],              # Admin/Agent can reopen if needed
}


def validate_status_transition(current_status: str, new_status: str) -> None:
    if current_status == new_status:
        return
    allowed_next = ALLOWED_TRANSITIONS.get(current_status, [])
    if new_status not in allowed_next:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Invalid status transition from '{current_status}' to '{new_status}'. "
                f"Allowed next states: {', '.join(allowed_next)}"
            ),
        )


def apply_status_transition(
    ticket: Ticket,
    new_status: str,
    changed_by_user_id: int,
    db: Session,
) -> None:
    old_status = ticket.status
    if old_status == new_status:
        return

    # 1. Enforce valid lifecycle transition
    validate_status_transition(old_status, new_status)

    now = datetime.now(timezone.utc)

    # 2. Handle SLA Pause & Resume logic (for Week 12 & 14 countdown timers)
    if new_status == "On Hold" and ticket.paused_at is None:
        ticket.paused_at = now
    elif old_status == "On Hold" and new_status != "On Hold" and ticket.paused_at is not None:
        paused_start = ticket.paused_at
        if paused_start.tzinfo is None:
            paused_start = paused_start.replace(tzinfo=timezone.utc)
        paused_duration = int((now - paused_start).total_seconds())
        ticket.total_paused_seconds = (ticket.total_paused_seconds or 0) + max(paused_duration, 0)
        ticket.paused_at = None

    # 3. Track resolution timestamp
    if new_status == "Resolved":
        ticket.resolved_at = now
    elif old_status in ("Resolved", "Closed") and new_status == "In Progress":
        # Ticket reopened
        ticket.resolved_at = None

    # 4. Update status and write immutable audit log
    ticket.status = new_status
    db.add(
        AuditLog(
            ticket_id=ticket.id,
            changed_by=changed_by_user_id,
            action="Status Transition",
            old_value=old_status,
            new_value=new_status,
        )
    )
