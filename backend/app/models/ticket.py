from sqlalchemy import Boolean, Column, Enum, Float, ForeignKey, Integer, String, Text, TIMESTAMP
from sqlalchemy.sql import func
from app.database import Base


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    priority = Column(
        Enum("Low", "Medium", "High", "Critical", name="ticket_priorities"),
        nullable=False,
        default="Medium",
    )
    status = Column(
        Enum("Open", "In Progress", "On Hold", "Resolved", "Closed", name="ticket_statuses"),
        nullable=False,
        default="Open",
    )

    # ML Predictions (Weeks 9–11)
    predicted_category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    estimated_resolution_hours = Column(Float, nullable=True)

    # SLA Tracking & Pauses (Weeks 12 & 14)
    sla_policy_id = Column(Integer, ForeignKey("sla_policies.id", ondelete="SET NULL"), nullable=True)
    sla_due_at = Column(TIMESTAMP, nullable=True)
    paused_at = Column(TIMESTAMP, nullable=True)
    total_paused_seconds = Column(Integer, nullable=False, default=0)
    sla_breached = Column(Boolean, nullable=False, default=False)

    # Ownership & Timestamps
    created_by = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    resolved_at = Column(TIMESTAMP, nullable=True)
