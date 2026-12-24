import os
import datetime as dt
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://app:app@localhost:5432/videogen")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class VideoJob(Base):
    __tablename__ = "video_jobs"

    id = Column(String, primary_key=True)
    user_id = Column(String, index=True, nullable=False)
    prompt = Column(Text, nullable=False)
    aspect_ratio = Column(String, default="9:16")
    duration = Column(Integer, default=5)
    provider = Column(String, default="mock")
    status = Column(String, default="queued")  # queued | processing | completed | failed
    estimated_cost = Column(Float, default=0.0)
    video_path = Column(String, nullable=True)
    thumbnail_path = Column(String, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)
