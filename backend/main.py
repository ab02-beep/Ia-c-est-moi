import os
import uuid
import datetime as dt
from pathlib import Path
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from redis import Redis
from rq import Queue
from sqlalchemy import func
from dotenv import load_dotenv

from db import init_db, SessionLocal, VideoJob
from moderation import check_prompt, estimate_cost
from worker import process_video_job

load_dotenv()
init_db()

app = FastAPI(title="AI Video Generator API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

redis_conn = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
queue = Queue("video", connection=redis_conn)

API_KEY = os.getenv("API_KEY", "dev-secret-key")
DAILY_BUDGET_EUR = float(os.getenv("DAILY_BUDGET_EUR", "20.0"))

def verify_api_key(x_api_key: str = Header(default="")):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Clé API invalide")

class VideoRequest(BaseModel):
    prompt: str
    duration: int = Field(default=5, ge=3, le=10)
    aspect_ratio: str = Field(default="9:16", pattern="^(9:16|16:9)$")
    provider: str = Field(default="mock")
    user_id: str = Field(default="demo-user")

@app.post("/generate", dependencies=[Depends(verify_api_key)])
def create_job(req: VideoRequest):
    ok, reason = check_prompt(req.prompt)
    if not ok:
        raise HTTPException(status_code=400, detail=reason)

    cost = estimate_cost(req.provider, req.duration)
    db = SessionLocal()
    try:
        today = dt.datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        spent = db.query(func.coalesce(func.sum(VideoJob.estimated_cost), 0.0)).filter(
            VideoJob.created_at >= today
        ).scalar()
        if spent + cost > DAILY_BUDGET_EUR:
            raise HTTPException(status_code=429, detail="Plafond de budget journalier atteint.")

        job_id = str(uuid.uuid4())
        job = VideoJob(
            id=job_id,
            user_id=req.user_id,
            prompt=req.prompt,
            duration=req.duration,
            aspect_ratio=req.aspect_ratio,
            provider=req.provider,
            estimated_cost=cost,
            status="queued",
        )
        db.add(job)
        db.commit()
    finally:
        db.close()

    queue.enqueue(process_video_job, job_id, job_timeout=300)
    return {"job_id": job_id, "status": "queued", "estimated_cost": cost}

@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    db = SessionLocal()
    try:
        job = db.get(VideoJob, job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job introuvable")
        return {
            "job_id": job.id,
            "status": job.status,
            "prompt": job.prompt,
            "video_url": f"/media/{job.id}.mp4" if job.status == "completed" else None,
            "thumbnail_url": f"/media/{job.id}.jpg" if job.status == "completed" else None,
            "error": job.error,
        }
    finally:
        db.close()

@app.get("/media/{filename}")
def get_media(filename: str):
    path = Path(os.getenv("STORAGE_DIR", "./storage")) / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Fichier introuvable")
    return FileResponse(path)
