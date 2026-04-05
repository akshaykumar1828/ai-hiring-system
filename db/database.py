"""database.py — SQLAlchemy models + session"""

from sqlalchemy import (
    create_engine, Column, Integer, Float, String,
    Text, DateTime, Boolean, ForeignKey
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Candidate(Base):
    __tablename__ = "candidates"
    id                   = Column(Integer, primary_key=True, index=True)
    name                 = Column(String(200), nullable=False)
    email                = Column(String(200), unique=True, index=True)
    phone                = Column(String(20))
    college              = Column(String(200))
    cgpa                 = Column(Float)
    github               = Column(String(300))
    skills               = Column(Text)
    answer_1             = Column(Text)
    answer_2             = Column(Text)
    cover_letter         = Column(Text)
    applied_at           = Column(String(50))
    response_time_min    = Column(Integer)
    # Scores
    score_technical      = Column(Integer, default=0)
    score_answer_quality = Column(Integer, default=0)
    score_github         = Column(Integer, default=0)
    ai_penalty           = Column(Integer, default=0)
    red_flag_penalty     = Column(Integer, default=0)
    final_score          = Column(Float, default=0.0)
    tier                 = Column(String(50))
    tier_slug            = Column(String(30))
    tech_keywords        = Column(Text)
    ai_flags             = Column(Text)
    red_flags            = Column(Text)
    answer_quality_note  = Column(Text)
    # Anti-cheat
    ai_strike_count      = Column(Integer, default=0)
    copy_ring_flag       = Column(Boolean, default=False)
    eliminated           = Column(Boolean, default=False)
    elimination_reason   = Column(Text)
    # Email pipeline
    current_round        = Column(Integer, default=0)
    email_status         = Column(String(50), default="pending")
    last_emailed_at      = Column(DateTime)
    last_replied_at      = Column(DateTime)
    # Meta
    created_at           = Column(DateTime, default=datetime.utcnow)
    group_label          = Column(String(50))

    emails = relationship("EmailThread", back_populates="candidate", cascade="all, delete")
    logs   = relationship("InteractionLog", back_populates="candidate", cascade="all, delete")


class EmailThread(Base):
    __tablename__ = "email_threads"
    id              = Column(Integer, primary_key=True)
    candidate_id    = Column(Integer, ForeignKey("candidates.id"))
    gmail_thread_id = Column(String(200))
    gmail_msg_id    = Column(String(200))
    direction       = Column(String(10))   # sent / received
    subject         = Column(String(500))
    body            = Column(Text)
    round_number    = Column(Integer, default=1)
    sent_at         = Column(DateTime, default=datetime.utcnow)
    candidate       = relationship("Candidate", back_populates="emails")


class InteractionLog(Base):
    __tablename__ = "interaction_logs"
    id           = Column(Integer, primary_key=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=True)
    event_type   = Column(String(100))
    event_data   = Column(Text)
    created_at   = Column(DateTime, default=datetime.utcnow)
    candidate    = relationship("Candidate", back_populates="logs")


class Learning(Base):
    __tablename__ = "learnings"
    id            = Column(Integer, primary_key=True)
    trigger_count = Column(Integer)
    insight       = Column(Text)
    raw_stats     = Column(Text)
    created_at    = Column(DateTime, default=datetime.utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
    print("  ✅ Database ready")
