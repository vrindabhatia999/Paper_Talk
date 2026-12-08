"""Hugging Face ZeroGPU entrypoint for the PaperTalk API."""
import os
import sys
from pathlib import Path

import spaces

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

from backend.app import app as api  # noqa: E402


# Register a Gradio server-mode handler so ZeroGPU recognizes the Space.
# PaperTalk's own API routes remain ordinary FastAPI routes and do not use GPU.
@api.api(name="runtime_check", api_visibility="private")
@spaces.GPU(duration=1)
def _zerogpu_runtime_check():
    return "PaperTalk API is ready."


if __name__ == "__main__":
    api.launch(server_name="0.0.0.0", server_port=int(os.getenv("PORT", "7860")))
