import subprocess

def normalize_and_thumb(src_mp4: str, out_mp4: str, out_jpg: str) -> None:
    # Normalisation H.264 / AAC pour compatibilité navigateur & mobile
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", src_mp4,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            out_mp4,
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    # Miniature à 1 seconde
    subprocess.run(
        ["ffmpeg", "-y", "-i", out_mp4, "-ss", "00:00:01", "-vframes", "1", out_jpg],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
