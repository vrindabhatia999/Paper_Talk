"""Hugging Face Gradio Space entrypoint for the PaperTalk FastAPI backend."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

from backend.app import app as api  # noqa: E402

if __name__ == "__main__":
    # Gradio Server is FastAPI-compatible and starts the Space's single server.
    # PaperTalk stays CPU-based and sends model requests to the configured LLM API.
    api.launch(server_name="0.0.0.0", server_port=int(os.getenv("PORT", "7860")))
