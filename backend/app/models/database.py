"""
SQLModel database models for the Enterprise AI Engine
"""

from datetime import datetime
from typing import Optional, Dict, Any, Generator
from sqlmodel import SQLModel, Field, Column, Session, create_engine
from sqlalchemy import JSON
from sqlalchemy.pool import QueuePool
import uuid

from app.config import get_settings


def generate_uuid() -> str:
    """Generate a UUID string"""
    return str(uuid.uuid4())


# Database engine singleton
_engine = None


def get_engine():
    """Get database engine singleton"""
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_engine(
            settings.database_url,
            echo=False,
            pool_size=5,
            max_overflow=10,
            pool_timeout=30,
            pool_recycle=1800,
            poolclass=QueuePool
        )
    return _engine


def get_session() -> Generator[Session, None, None]:
    """Get database session for dependency injection"""
    engine = get_engine()
    with Session(engine) as session:
        yield session


class RequestLog(SQLModel, table=True):
    """Log of all incoming requests for audit purposes"""
    __tablename__ = "request_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    request_id: str = Field(default_factory=generate_uuid, index=True)
    request_text: str
    current_stage: Optional[str] = None
    context: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    source_ip: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AIDecision(SQLModel, table=True):
    """Store AI decisions for audit and learning"""
    __tablename__ = "ai_decisions"

    id: Optional[int] = Field(default=None, primary_key=True)
    request_id: str = Field(index=True)

    # AI Predictions
    department: str = Field(index=True)
    department_confidence: float
    intent: str
    intent_confidence: float
    recommended_action: str
    action_confidence: float

    # Overall metrics
    overall_confidence: float
    requires_human_approval: bool = Field(default=False, index=True)
    explanation: str

    # Confidence breakdown
    confidence_breakdown: Optional[Dict[str, float]] = Field(
        default=None, sa_column=Column(JSON)
    )
    alternative_actions: Optional[list] = Field(
        default=None, sa_column=Column(JSON)
    )

    # Processing metadata
    processing_time_ms: float
    model_version: str = Field(default="1.0.0")

    # Human review
    human_reviewed: bool = Field(default=False)
    human_approved: Optional[bool] = None
    human_feedback: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class DepartmentConfig(SQLModel, table=True):
    """Department-specific configuration"""
    __tablename__ = "department_configs"

    id: Optional[int] = Field(default=None, primary_key=True)
    department: str = Field(unique=True, index=True)
    description: str
    enabled: bool = Field(default=True)

    # Thresholds
    confidence_threshold: float = Field(default=0.7)
    auto_approve_threshold: float = Field(default=0.9)

    # Configuration
    intents: list = Field(default=[], sa_column=Column(JSON))
    action_templates: Dict[str, list] = Field(default={}, sa_column=Column(JSON))
    custom_rules: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class NormalizationLog(SQLModel, table=True):
    """Log of data normalization operations"""
    __tablename__ = "normalization_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    batch_id: str = Field(default_factory=generate_uuid, index=True)

    total_records: int
    normalized_records: int
    duplicates_removed: int
    missing_values_handled: int

    # Details
    normalization_actions: list = Field(default=[], sa_column=Column(JSON))
    summary: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))

    created_at: datetime = Field(default_factory=datetime.utcnow)


# Database initialization function
def init_db():
    """Initialize database tables"""
    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    print("Database tables created successfully")
    return engine


def check_db_connection() -> bool:
    """Check if database connection is working"""
    try:
        from sqlalchemy import text
        engine = get_engine()
        with Session(engine) as session:
            session.exec(text("SELECT 1"))
        return True
    except Exception as e:
        print(f"Database connection error: {e}")
        return False
