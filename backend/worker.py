import os
from pathlib import Path
from dotenv import load_dotenv
from db import SessionLocal, VideoJob
from providers import get_provider
from ffmpeg_utils import normalize_and_thumb

load_dotenv()
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", "./storage"))
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

def process_video_job(job_id: str):
    db = SessionLocal()
    job = db.get(VideoJob, job_id)
    if not job:
        db.close()
        return

    try:
        job.status = "processing"
        db.commit()

        raw_path = str(STORAGE_DIR / f"{job_id}_raw.mp4")
        final_path = str(STORAGE_DIR / f"{job_id}.mp4")
        thumb_path = str(STORAGE_DIR / f"{job_id}.jpg")

        provider = get_provider(job.provider)
        provider.generate(job.prompt, job.duration, job.aspect_ratio, raw_path)
        normalize_and_thumb(raw_path, final_path, thumb_path)

        if os.path.exists(raw_path):
            os.remove(raw_path)

        job.status = "completed"
        job.video_path = final_path
        job.thumbnail_path = thumb_path
        db.commit()
    except Exception as exc:
        job.status = "failed"
        job.error = str(exc)
        db.commit()
    finally:
        db.close()
