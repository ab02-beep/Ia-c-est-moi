import os
import re
import uuid
import shutil
import subprocess
import datetime as dt
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Header, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

API_KEY = os.getenv("API_KEY", "dev-secret-key")
DAILY_BUDGET_EUR = float(os.getenv("DAILY_BUDGET_EUR", "20.0"))
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", "./storage"))
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

COST_PER_SECOND = {"mock": 0.0, "veo": 0.35, "runway": 0.25, "kling": 0.15}
BANNED_PATTERNS = [r"\b(violence extrême|deepfake non consenti|explosif)\b"]

JOBS: dict[str, dict] = {}

app = FastAPI(title="AI Video Generator MVP (Single File)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_api_key(x_api_key: str = Header(default="")):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Clé API invalide")


def check_prompt(prompt: str) -> tuple[bool, str]:
    text = prompt.strip()
    if len(text) < 5:
        return False, "Le prompt est trop court (minimum 5 caractères)."
    if len(text) > 1000:
        return False, "Le prompt est trop long (maximum 1000 caractères)."
    for pat in BANNED_PATTERNS:
        if re.search(pat, text, re.IGNORECASE):
            return False, "Le prompt enfreint les règles de modération."
    return True, ""


def spent_today_eur() -> float:
    today = dt.date.today()
    return round(
        sum(
            j["estimated_cost"]
            for j in JOBS.values()
            if j["created_date"] == today and j["status"] != "failed"
        ),
        2,
    )


def generate_mock_video(job_id: str, duration: int, aspect_ratio: str, out_mp4: Path) -> None:
    if shutil.which("ffmpeg"):
        size = "720x1280" if aspect_ratio == "9:16" else "1280x720"
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"testsrc=duration={duration}:size={size}:rate=24",
            "-f", "lavfi", "-i", f"sine=frequency=440:duration={duration}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-movflags", "+faststart", "-shortest",
            str(out_mp4),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        # Repli minimal si ffmpeg n'est pas installé dans l'environnement cloud
        out_mp4.write_bytes(b"MOCK_VIDEO_" + job_id.encode("utf-8"))


def run_job(job_id: str) -> None:
    job = JOBS.get(job_id)
    if not job:
        return
    job["status"] = "processing"
    try:
        provider = job["provider"]
        out_mp4 = STORAGE_DIR / f"{job_id}.mp4"
        if provider == "mock":
            generate_mock_video(job_id, job["duration"], job["aspect_ratio"], out_mp4)
        else:
            # TODO: brancher ici l'API vidéo choisie (Veo, Runway, Kling)
            raise NotImplementedError(f"Fournisseur non branché : {provider}")

        job["status"] = "completed"
        job["video_url"] = f"/media/{job_id}.mp4"
    except Exception as exc:
        job["status"] = "failed"
        job["error"] = str(exc)


class VideoRequest(BaseModel):
    prompt: str
    duration: int = Field(default=5, ge=3, le=10)
    aspect_ratio: str = Field(default="9:16", pattern="^(9:16|16:9)$")
    provider: str = Field(default="mock")
    user_id: str = Field(default="demo-user")


@app.get("/health")
def health():
    return {"ok": True, "ffmpeg": bool(shutil.which("ffmpeg"))}


@app.post("/generate", dependencies=[Depends(verify_api_key)])
def create_job(req: VideoRequest, background_tasks: BackgroundTasks):
    ok, reason = check_prompt(req.prompt)
    if not ok:
        raise HTTPException(status_code=400, detail=reason)

    cost = round(COST_PER_SECOND.get(req.provider, 0.25) * req.duration, 2)
    if spent_today_eur() + cost > DAILY_BUDGET_EUR:
        raise HTTPException(status_code=429, detail="Plafond de budget journalier atteint.")

    job_id = str(uuid.uuid4())
    JOBS[job_id] = {
        "job_id": job_id,
        "user_id": req.user_id,
        "prompt": req.prompt,
        "provider": req.provider,
        "duration": req.duration,
        "aspect_ratio": req.aspect_ratio,
        "estimated_cost": cost,
        "status": "queued",
        "video_url": None,
        "error": None,
        "created_date": dt.date.today(),
    }
    background_tasks.add_task(run_job, job_id)
    return {"job_id": job_id, "status": "queued", "estimated_cost": cost}


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job introuvable")
    return {k: v for k, v in job.items() if k != "created_date"}


@app.get("/media/{filename}")
def get_media(filename: str):
    safe_name = Path(filename).name
    path = STORAGE_DIR / safe_name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Fichier introuvable")
    return FileResponse(path, media_type="video/mp4")
