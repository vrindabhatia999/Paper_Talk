"""Hugging Face Gradio Space entrypoint for the PaperTalk FastAPI backend."""
import os
import sys
from pathlib import Path

import gradio as gr
import uvicorn

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

from backend.app import app as api  # noqa: E402

with gr.Blocks(title="PaperTalk backend") as space:
    gr.Markdown("PaperTalk backend is running. Open the PaperTalk frontend to use the API.")

# ZeroGPU Spaces require the Gradio SDK. The workload itself stays CPU based;
# no function is decorated with spaces.GPU because PaperTalk calls an external LLM.
app = gr.mount_gradio_app(api, space, path="/_gradio")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "7860")))
