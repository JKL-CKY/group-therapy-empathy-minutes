from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any


class SessionCreate(BaseModel):
    title: str
    facilitator: str


class SessionResponse(BaseModel):
    id: int
    title: str
    facilitator: str
    start_time: datetime
    status: str

    class Config:
        from_attributes = True


class MemberCreate(BaseModel):
    name: str
    speaker_id: Optional[str] = None


class MemberResponse(BaseModel):
    id: int
    name: str
    speaker_id: Optional[str]

    class Config:
        from_attributes = True


class EmotionDataCreate(BaseModel):
    member_id: Optional[int] = None
    skin_conductance: Optional[float] = None
    hrv: Optional[float] = None
    voice_emotion: Optional[Dict[str, float]] = None
    aggregated_emotion: Optional[str] = None
    emotion_score: Optional[float] = None


class EmotionDataResponse(BaseModel):
    id: int
    session_id: int
    member_id: Optional[int]
    timestamp: datetime
    skin_conductance: Optional[float]
    hrv: Optional[float]
    voice_emotion: Optional[Dict[str, float]]
    aggregated_emotion: Optional[str]
    emotion_score: Optional[float]

    class Config:
        from_attributes = True


class TranscriptionCreate(BaseModel):
    speaker_id: str
    start_time: float
    end_time: float
    text: str
    emotion: Optional[str] = None


class GroupEmotionUpdate(BaseModel):
    session_id: int
    emotions: List[EmotionDataCreate]


class GroupEmotionResponse(BaseModel):
    session_id: int
    group_emotion_score: float
    dominant_emotion: str
    member_emotions: Dict[str, Dict[str, Any]]
    timestamp: datetime


class SummaryResponse(BaseModel):
    id: int
    session_id: int
    content: str
    emotion_tags: List[str]
    created_at: datetime
