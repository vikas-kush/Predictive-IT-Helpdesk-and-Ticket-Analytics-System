from sqlalchemy import Column, Enum, Integer, TIMESTAMP
from sqlalchemy.sql import func
from app.database import Base


class SLAPolicy(Base):
    __tablename__ = "sla_policies"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    priority = Column(
        Enum("Low", "Medium", "High", "Critical", name="sla_priorities"),
        unique=True,
        nullable=False,
    )
    response_time_hours = Column(Integer, nullable=False)
    resolution_time_hours = Column(Integer, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
