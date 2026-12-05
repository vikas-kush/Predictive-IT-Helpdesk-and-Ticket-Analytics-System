from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

# Create the SQLAlchemy engine connected to MySQL
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,  # Verifies connection is alive before every query
)

# Session factory for database transactions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for all SQLAlchemy ORM models
Base = declarative_base()


# Dependency injected into FastAPI routes to provide a safe DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
