from app.core.config import settings
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# Initialize Database Engine
engine = create_engine(
    settings.database_url, pool_pre_ping=True, echo=settings.environment == "development",
)

# Initialize Session
session_local = sessionmaker(
    bind=engine, autoflush=False, autocommit=False
)

# Base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass


# Get DB instance
def get_db():
    db = session_local()
    try:
        yield db
    except Exception:
        raise 
    finally:
        db.close()

