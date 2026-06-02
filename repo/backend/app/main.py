from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import uuid
import os
import aiofiles
import logging

from .database import get_db, Base, engine
from .models import Session, Member, EmotionData, Transcription, Summary
from .schemas import (
    SessionCreate, SessionResponse,
    MemberCreate, MemberResponse,
    EmotionDataCreate, EmotionDataResponse,
    TranscriptionCreate, GroupEmotionResponse,
    SummaryResponse
)
from .voice_emotion_analyzer import VoiceEmotionAnalyzer
from .speaker_identifier import SpeakerIdentifier
from .emotion_fusion import EmotionFusion, GroupEmotionAggregator
from .summary_generator import SummaryGenerator
from .email_sender import EmailSender

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="团体心理辅导共情纪要系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

voice_analyzer = VoiceEmotionAnalyzer()
speaker_identifier = SpeakerIdentifier()
emotion_fusion = EmotionFusion()
summary_generator = SummaryGenerator()
email_sender = EmailSender()

active_connections: Dict[int, List[WebSocket]] = {}


@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    os.makedirs("data/audio", exist_ok=True)
    logger.info("Application started")


@app.on_event("shutdown")
async def shutdown():
    logger.info("Application shutdown")


@app.post("/sessions", response_model=SessionResponse)
async def create_session(
    session: SessionCreate,
    db: AsyncSession = Depends(get_db)
):
    db_session = Session(**session.model_dump())
    db.add(db_session)
    await db.commit()
    await db.refresh(db_session)
    active_connections[db_session.id] = []
    logger.info(f"Session created: {db_session.id}")
    return db_session


@app.get("/sessions", response_model=List[SessionResponse])
async def list_sessions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Session).order_by(Session.start_time.desc()))
    return result.scalars().all()


@app.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@app.post("/sessions/{session_id}/members", response_model=MemberResponse)
async def add_member(
    session_id: int,
    member: MemberCreate,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    db_member = Member(session_id=session_id, **member.model_dump())
    db.add(db_member)
    await db.commit()
    await db.refresh(db_member)
    return db_member


@app.get("/sessions/{session_id}/members", response_model=List[MemberResponse])
async def list_members(session_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Member).where(Member.session_id == session_id))
    return result.scalars().all()


@app.post("/sessions/{session_id}/emotion", response_model=EmotionDataResponse)
async def add_emotion_data(
    session_id: int,
    emotion_data: EmotionDataCreate,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    fused = await emotion_fusion.fuse_emotion(
        emotion_data.skin_conductance,
        emotion_data.hrv,
        emotion_data.voice_emotion
    )

    db_emotion = EmotionData(
        session_id=session_id,
        member_id=emotion_data.member_id,
        skin_conductance=emotion_data.skin_conductance,
        hrv=emotion_data.hrv,
        voice_emotion=emotion_data.voice_emotion,
        aggregated_emotion=fused["emotion"],
        emotion_score=fused["score"]
    )
    db.add(db_emotion)
    await db.commit()
    await db.refresh(db_emotion)

    await broadcast_emotion_update(session_id, db_emotion)

    return db_emotion


@app.get("/sessions/{session_id}/emotion", response_model=List[EmotionDataResponse])
async def get_emotion_data(
    session_id: int,
    limit: Optional[int] = 100,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(EmotionData)
        .where(EmotionData.session_id == session_id)
        .order_by(EmotionData.timestamp.desc())
        .limit(limit)
    )
    return result.scalars().all()


@app.get("/sessions/{session_id}/group-emotion", response_model=GroupEmotionResponse)
async def get_group_emotion(session_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(EmotionData)
        .where(EmotionData.session_id == session_id)
        .order_by(EmotionData.timestamp.desc())
        .limit(50)
    )
    emotions = result.scalars().all()

    member_emotion_list = []
    for e in emotions:
        member_emotion_list.append({
            "member_id": e.member_id,
            "emotion_score": e.emotion_score,
            "aggregated_emotion": e.aggregated_emotion,
        })

    group_data = GroupEmotionAggregator.aggregate_member_emotions(member_emotion_list)

    return GroupEmotionResponse(
        session_id=session_id,
        group_emotion_score=group_data["group_score"],
        dominant_emotion=group_data["dominant_emotion"],
        member_emotions=group_data["member_emotions"],
        timestamp=datetime.utcnow()
    )


@app.post("/sessions/{session_id}/audio")
async def upload_audio(
    session_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    file_extension = os.path.splitext(file.filename)[1]
    file_id = str(uuid.uuid4())
    file_path = f"data/audio/{file_id}{file_extension}"

    async with aiofiles.open(file_path, 'wb') as out_file:
        content = await file.read()
        await out_file.write(content)

    logger.info(f"Audio file saved: {file_path}")

    voice_analysis = await voice_analyzer.analyze_audio_file(file_path)
    speaker_segments = await speaker_identifier.diarize(file_path)

    result_data = {
        "file_id": file_id,
        "voice_emotion": voice_analysis["emotions"],
        "dominant_emotion": voice_analysis["dominant_emotion"],
        "speaker_segments": speaker_segments
    }

    return JSONResponse(content=result_data)


@app.post("/sessions/{session_id}/transcriptions")
async def add_transcription(
    session_id: int,
    transcriptions: List[TranscriptionCreate],
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    for t in transcriptions:
        db_trans = Transcription(session_id=session_id, **t.model_dump())
        db.add(db_trans)

    await db.commit()
    return {"status": "success", "count": len(transcriptions)}


@app.get("/sessions/{session_id}/transcriptions")
async def get_transcriptions(session_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Transcription)
        .where(Transcription.session_id == session_id)
        .order_by(Transcription.start_time)
    )
    return result.scalars().all()


@app.post("/sessions/{session_id}/finalize")
async def finalize_session(session_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    session.end_time = datetime.utcnow()
    session.status = "completed"
    await db.commit()

    result_members = await db.execute(select(Member).where(Member.session_id == session_id))
    members = result_members.scalars().all()

    result_trans = await db.execute(
        select(Transcription)
        .where(Transcription.session_id == session_id)
        .order_by(Transcription.start_time)
    )
    transcriptions = result_trans.scalars().all()

    result_emotions = await db.execute(
        select(EmotionData)
        .where(EmotionData.session_id == session_id)
    )
    emotion_data = result_emotions.scalars().all()

    duration = 0
    if session.start_time and session.end_time:
        duration = int((session.end_time - session.start_time).total_seconds() / 60)

    session_info = {
        "title": session.title,
        "facilitator": session.facilitator,
        "duration": duration
    }

    members_dict = [{"id": m.id, "name": m.name, "speaker_id": m.speaker_id} for m in members]
    trans_dict = [
        {"speaker_id": t.speaker_id, "start_time": t.start_time, "end_time": t.end_time, "text": t.text}
        for t in transcriptions
    ]
    emotion_dict = [
        {"member_id": e.member_id, "emotion_score": e.emotion_score, "aggregated_emotion": e.aggregated_emotion}
        for e in emotion_data
    ]

    summary_result = await summary_generator.generate_summary(
        session_info,
        trans_dict,
        emotion_dict,
        members_dict
    )

    db_summary = Summary(
        session_id=session_id,
        content=summary_result["content"],
        emotion_tags=summary_result["emotion_tags"]
    )
    db.add(db_summary)
    await db.commit()
    await db.refresh(db_summary)

    email_sent = await email_sender.send_summary(
        summary_result["content"],
        session_info,
        summary_result["emotion_tags"]
    )

    if email_sent:
        db_summary.sent_to_facilitator = datetime.utcnow()
        await db.commit()

    return {
        "summary_id": db_summary.id,
        "emotion_tags": summary_result["emotion_tags"],
        "email_sent": email_sent
    }


@app.get("/sessions/{session_id}/summary", response_model=Optional[SummaryResponse])
async def get_summary(session_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Summary)
        .where(Summary.session_id == session_id)
        .order_by(Summary.created_at.desc())
    )
    summary = result.scalar_one_or_none()
    return summary


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: int):
    await websocket.accept()
    if session_id not in active_connections:
        active_connections[session_id] = []
    active_connections[session_id].append(websocket)

    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "ping":
                await websocket.send_json({"type": "pong", "timestamp": datetime.utcnow().isoformat()})
    except WebSocketDisconnect:
        active_connections[session_id].remove(websocket)
        if not active_connections[session_id]:
            del active_connections[session_id]


async def broadcast_emotion_update(session_id: int, emotion_data: EmotionData):
    if session_id not in active_connections:
        return

    message = {
        "type": "emotion_update",
        "session_id": session_id,
        "member_id": emotion_data.member_id,
        "emotion": emotion_data.aggregated_emotion,
        "score": emotion_data.emotion_score,
        "timestamp": emotion_data.timestamp.isoformat()
    }

    for connection in active_connections[session_id]:
        try:
            await connection.send_json(message)
        except:
            pass


@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
