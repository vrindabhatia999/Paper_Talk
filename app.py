"""Hugging Face Gradio Space entrypoint for the PaperTalk FastAPI backend."""
import os
import sys
from pathlib import Path

import gradio as gr
import spaces

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

from backend.app import app as api  # noqa: E402

# ZeroGPU requires at least one registered GPU-decorated Gradio event. Keep this
# hidden and unused by PaperTalk; normal API work stays on CPU.
with gr.Blocks() as zerogpu_compat:
    gpu_check = gr.Button("Runtime check", visible=False)
    gpu_result = gr.Textbox(visible=False)

    @spaces.GPU(duration=1)
    def _zerogpu_runtime_check():
        return "PaperTalk API is ready."

    gpu_check.click(_zerogpu_runtime_check, outputs=gpu_result, api_name="runtime_check")

app = gr.mount_gradio_app(api, zerogpu_compat, path="/_gradio")

if __name__ == "__main__":
    # Gradio Server is FastAPI-compatible and starts the Space's single server.
    # PaperTalk stays CPU-based and sends model requests to the configured LLM API.
    app.launch(server_name="0.0.0.0", server_port=int(os.getenv("PORT", "7860")))
