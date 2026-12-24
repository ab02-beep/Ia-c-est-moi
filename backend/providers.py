import os
import time
import subprocess
from abc import ABC, abstractmethod

class VideoProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, duration: int, aspect_ratio: str, out_path: str) -> None:
        pass

class MockProvider(VideoProvider):
    """Génère un vrai MP4 de test via FFmpeg sans dépenser de crédits API."""
    def generate(self, prompt: str, duration: int, aspect_ratio: str, out_path: str) -> None:
        time.sleep(2)  # simule la latence
        size = "720x1280" if aspect_ratio == "9:16" else "1280x720"
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"testsrc=duration={duration}:size={size}:rate=30",
            "-f", "lavfi", "-i", f"sine=frequency=440:duration={duration}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", out_path,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

class ExternalAPIProvider(VideoProvider):
    """Gabarit pour brancher Veo, Runway ou Kling via HTTP/SDK."""
    def __init__(self, name: str):
        self.name = name

    def generate(self, prompt: str, duration: int, aspect_ratio: str, out_path: str) -> None:
        # TODO: Appeler l'endpoint de création du job chez le fournisseur,
        # faire le polling jusqu'à completion, puis télécharger le MP4 dans out_path.
        raise NotImplementedError(f"Branchez le SDK/API pour {self.name}")

def get_provider(name: str | None = None) -> VideoProvider:
    selected = (name or os.getenv("PROVIDER", "mock")).lower()
    if selected == "mock":
        return MockProvider()
    return ExternalAPIProvider(selected)
