---
title: PaperTalk Backend
emoji: 📄
colorFrom: indigo
colorTo: blue
sdk: gradio
python_version: "3.12"
app_file: app.py
---

# PaperTalk

PaperTalk turns a research paper into a chaptered, cited lecture. Upload a PDF or paste an arXiv link, choose a lecture length, and follow the explanation alongside the original paper. The presentation view adds visual summaries, claim-to-evidence links, and paper-grounded questions.

## How it works

The React and Vite frontend sends the paper to a FastAPI backend. The backend parses the PDF with GROBID when available and otherwise falls back to PyMuPDF, then uses an OpenAI-compatible language model to plan, write, and fact-check the lecture. It returns citations and page references so readers can inspect the source.

## Local development

1. Install the Python packages from `backend/requirements.txt`.
2. Set `LLM_API_KEY` in your environment. Optional provider settings are documented in `.env.example`.
3. Start the backend from `backend/` with `uvicorn app:app --reload --port 8000`.
4. In another terminal, run `npm install` and `npm run dev` from `frontend/`.

For a public deployment on Render, see [DEPLOYING.md](DEPLOYING.md).
