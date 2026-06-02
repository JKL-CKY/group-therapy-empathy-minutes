from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from .database import Base
from datetime import datetime


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    facilitator = Column(String(255), nullable=False)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    status = Column(String(50), default="in_progress")

    members = relationship("Member", back_populates="session")
    emotion_data = relationship("EmotionData", back_populates="session")
    transcriptions = relationship("Transcription", back_populates="session")


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    name = Column(String(255), nullable=False)
    speaker_id = Column(String(100), nullable=True)

    session = relationship("Session", back_populates="members")


class EmotionData(Base):
    __tablename__ = "emotion_data"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    member_id = Column(Integer, ForeignKey("members.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    skin_conductance = Column(Float)
    hrv = Column(Float)
    voice_emotion = Column(JSON)
    aggregated_emotion = Column(String(50))
    emotion_score = Column(Float)

    session = relationship("Session", back_populates="emotion_data")


class Transcription(Base):
    __tablename__ = "transcriptions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    speaker_id = Column(String(100))
    start_time = Column(Float)
    end_time = Column(Float)
    text = Column(String)
    emotion = Column(String(50))

    session = relationship("Session", back_populates="transcriptions")


class Summary(Base):
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    content = Column(String)
    emotion_tags = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_to_facilitator = Column(DateTime, nullable=True)
