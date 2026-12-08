"""FastAPI backend. Run: uvicorn app:app --reload --port 8000"""
import asyncio
import os
import re
import uuid
from urllib.parse import urlparse
from pathlib import Path
import fitz
import requests
from pydantic import BaseModel
from fastapi import BackgroundTasks, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
import gradio as gr
from illustrate import ART, COMMONS_IMAGES
from paperlecture import answer_from_paper, make_comparison, make_lecture

app = gr.Server(title="PaperTalk")
cors_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "*").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=cors_origins, allow_methods=["*"], allow_headers=["*"])
UP = Path(os.getenv("UPLOAD_DIR", "uploads")); UP.mkdir(parents=True, exist_ok=True)
JOBS: dict[str, dict] = {}  # MVP only: move to Postgres/Redis + a real worker queue
JOB_SOURCES: dict[str, list[dict]] = {}
MAX_BYTES = 50 * 1024 * 1024
JOB_TIMEOUT_SECONDS = float(os.getenv("JOB_TIMEOUT_SECONDS", "600"))

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

def _job_error_payload(exc: Exception):
    msg = str(exc) or exc.__class__.__name__
    lower = msg.lower()
    retryable = any(
        token in lower
        for token in [
            "quota",
            "rate limit",
            "429",
            "overloaded",
            "timed out",
            "timeout",
            "connection",
            "temporarily unavailable",
            "retry",
            "try again",
        ]
    )

    if "quota" in lower or "rate limit" in lower or "429" in lower:
        friendly = "The AI model is currently rate-limited or quota is exhausted. Please wait a few minutes and try again, or switch to another model/provider."
    elif "timeout" in lower or "timed out" in lower or "connection" in lower:
        friendly = "The model request timed out or the connection dropped. Please try again in a moment."
    else:
        friendly = msg

    return {
        "status": "error",
        "error": friendly,
        "error_type": exc.__class__.__name__,
        "retryable": retryable,
    }


async def run(job, coro):
    try:
        JOBS[job] = {"status": "running", "progress": 0, "message": "Starting"}
        result = await asyncio.wait_for(coro, timeout=JOB_TIMEOUT_SECONDS)
        if isinstance(result, dict):
            JOB_SOURCES[job] = result.pop("source_paragraphs", [])
        JOBS[job] = {"status": "done", "result": result}
    except asyncio.TimeoutError:
        JOBS[job] = {
            "status": "error",
            "error": "The request timed out while generating the lecture. The model may be rate-limited or the paper is too large. Please try again later or switch model/provider.",
            "error_type": "TimeoutError",
            "retryable": True,
        }
    except Exception as e:
        JOBS[job] = _job_error_payload(e)
        print(f"[job:{job}] background job failed: {type(e).__name__}: {e}", flush=True)

async def save(f: UploadFile, dest: Path):
    data = await f.read()
    if not (f.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "PDF files only")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File too large (50 MB max)")
    dest.write_bytes(data)

@app.post("/api/lectures")
async def create_lecture(bg: BackgroundTasks, file: UploadFile = File(...), minutes: int = 12):
    job = uuid.uuid4().hex[:10]
    await save(file, UP / f"{job}.pdf")
    JOBS[job] = {"status": "running", "progress": 0, "message": "Uploading"}
    def cb(pct, msg):
        JOBS[job] = {"status": "running", "progress": pct, "message": msg}
    bg.add_task(run, job, make_lecture(str(UP / f"{job}.pdf"), minutes, on_progress=cb))
    return {"id": job}

@app.post("/api/compare")
async def create_comparison(bg: BackgroundTasks, files: list[UploadFile] = File(...)):
    if not 2 <= len(files) <= 3:
        raise HTTPException(400, "Upload 2-3 PDFs")
    job = uuid.uuid4().hex[:10]
    paths = []
    for i, f in enumerate(files, 1):
        await save(f, UP / f"{job}_{i}.pdf"); paths.append(str(UP / f"{job}_{i}.pdf"))
    JOBS[job] = {"status": "running"}
    bg.add_task(run, job, make_comparison(paths))
    return {"id": job}

class QuestionIn(BaseModel):
    question: str

@app.post("/api/lectures/{job}/ask")
async def ask_about_paper(job: str, body: QuestionIn):
    if job not in JOBS:
        raise HTTPException(404, "Lecture not found")
    if JOBS[job].get("status") != "done":
        raise HTTPException(409, "Wait until the lecture has finished generating")
    question = body.question.strip()
    if not question:
        raise HTTPException(400, "Enter a question")
    if len(question) > 1000:
        raise HTTPException(413, "Question must be 1000 characters or fewer")
    try:
        return await answer_from_paper(JOB_SOURCES.get(job, []), question)
    except Exception as exc:
        raise HTTPException(503, str(exc) or "Could not answer from the paper") from exc

@app.get("/api/lectures/{job}/pdf")
def get_pdf(job: str):
    if job not in JOBS or not (UP / f"{job}.pdf").exists():
        raise HTTPException(404)
    return FileResponse(UP / f"{job}.pdf", media_type="application/pdf")

@app.get("/api/lectures/{job}/page/{n}.png")
def page_png(job: str, n: int, box: list[str] = Query(default=[])):
    """Page n as an image, with the cited source paragraphs highlighted (box=x0,y0,x1,y1 in PDF points)."""
    pdf = UP / f"{job}.pdf"
    if job not in JOBS or not pdf.exists():
        raise HTTPException(404)
    doc = fitz.open(pdf)
    if not 1 <= n <= len(doc):
        raise HTTPException(404)
    page = doc[n - 1]
    for b in box[:8]:
        try:
            x0, y0, x1, y1 = (float(v) for v in b.split(","))
        except ValueError:
            continue
        page.draw_rect(fitz.Rect(x0, y0, x1, y1), color=(0.95, 0.6, 0.05), fill=(1, 0.88, 0.2), fill_opacity=0.35, width=1.2)
    return Response(page.get_pixmap(dpi=110).tobytes("png"), media_type="image/png")

ARXIV_ID = r"(?:\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?"

def arxiv_pdf_url(text: str):
    """Accepts arxiv.org/abs/ID, arxiv.org/pdf/ID(.pdf) or a bare ID. Only arXiv is allowed (no arbitrary URLs)."""
    t = text.strip()
    if re.fullmatch(ARXIV_ID, t):
        return f"https://arxiv.org/pdf/{t}"
    m = re.match(rf"(?:https?://)?(?:www\.|export\.)?arxiv\.org/(?:abs|pdf)/({ARXIV_ID})(?:\.pdf)?/?(?:[?#].*)?$", t)
    return f"https://arxiv.org/pdf/{m.group(1)}" if m else None

def fetch_pdf(url: str, dest: Path):
    try:
        r = requests.get(url, timeout=(10, 40), stream=True, headers={"User-Agent": "PaperTalk/0.1 (study tool)"})
    except requests.RequestException:
        raise HTTPException(502, "Could not reach arXiv. Check the link and your internet.")
    host = urlparse(r.url).hostname or ""
    if not (host == "arxiv.org" or host.endswith(".arxiv.org")):
        raise HTTPException(400, "Unexpected redirect")
    if r.status_code != 200:
        raise HTTPException(502, f"arXiv returned status {r.status_code}. Check the paper ID.")
    data = b""
    for chunk in r.iter_content(1 << 16):
        data += chunk
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "PDF too large (50 MB max)")
    if not data.startswith(b"%PDF"):
        raise HTTPException(422, "That link did not return a PDF")
    dest.write_bytes(data)

class UrlIn(BaseModel):
    url: str
    minutes: int = 12

@app.post("/api/lectures/from-url")
def create_from_url(bg: BackgroundTasks, body: UrlIn):
    pdf_url = arxiv_pdf_url(body.url)
    if not pdf_url:
        raise HTTPException(400, "Paste an arXiv link (arxiv.org/abs/... or arxiv.org/pdf/...) or an ID like 2401.12345")
    job = uuid.uuid4().hex[:10]
    fetch_pdf(pdf_url, UP / f"{job}.pdf")
    JOBS[job] = {"status": "running", "progress": 0, "message": "Downloaded from arXiv"}
    def cb(pct, msg):
        JOBS[job] = {"status": "running", "progress": pct, "message": msg}
    bg.add_task(run, job, make_lecture(str(UP / f"{job}.pdf"), body.minutes, on_progress=cb))
    return {"id": job, "source": pdf_url}

@app.get("/api/lectures/{job}")
def get_job(job: str):
    if job not in JOBS:
        raise HTTPException(404)
    return JOBS[job]

@app.get("/api/art/{name}")
def art(name: str):
    if not re.fullmatch(r"[0-9a-f]{24}\.(?:png|jpe?g|webp|gif)", name):
        raise HTTPException(404)
    f = COMMONS_IMAGES / name
    if not f.exists():
        f = ART / name
    if not f.exists():
        raise HTTPException(404)
    media_type = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}[f.suffix.lower()]
    return FileResponse(f, media_type=media_type)

def figure_region(page, cap, kind):
    """Find the real figure/table next to its caption: image and drawing boxes above (figure) or below (table) it."""
    x0, y0, x1, y1 = cap
    pw, ph = page.rect.width, page.rect.height
    if y1 - y0 > 120:  # parser already gave the whole figure area
        return fitz.Rect(cap) & page.rect
    cx0, cx1 = max(0, x0 - 4), min(pw, x1 + 4)
    items = [fitz.Rect(i["bbox"]) for i in page.get_image_info()] + [d["rect"] for d in page.get_drawings() if d["rect"].width > 6 and d["rect"].height > 6]
    def near(r):
        if r.x1 <= cx0 or r.x0 >= cx1:
            return False
        return (r.y1 <= y0 + 3 and r.y0 >= y0 - 420) if kind == "figure" else (r.y0 >= y1 - 3 and r.y1 <= y1 + 420)
    hits = [r for r in items if near(r)]
    if hits:
        box = fitz.Rect(hits[0])
        for r in hits[1:]:
            box.include_rect(r)
        box.include_rect(fitz.Rect(cap))
    else:  # text-only tables, or art we could not detect: take a generous window
        box = fitz.Rect(cx0, max(0, y0 - 300), cx1, y1) if kind == "figure" else fitz.Rect(cx0, y0, cx1, min(ph, y1 + 260))
    return (box + (-6, -6, 6, 6)) & page.rect

@app.get("/api/lectures/{job}/figure/{n}.png")
def figure_png(job: str, n: int, cap: str, kind: str = "figure"):
    pdf = UP / f"{job}.pdf"
    if job not in JOBS or not pdf.exists():
        raise HTTPException(404)
    doc = fitz.open(pdf)
    if not 1 <= n <= len(doc):
        raise HTTPException(404)
    try:
        box = [float(v) for v in cap.split(",")]
        assert len(box) == 4
    except (ValueError, AssertionError):
        raise HTTPException(400, "cap must be x0,y0,x1,y1")
    region = figure_region(doc[n - 1], box, "table" if kind == "table" else "figure")
    return Response(doc[n - 1].get_pixmap(clip=region, dpi=150).tobytes("png"), media_type="image/png")

# Serve the Vite build from this service so browser requests to /api stay same-origin.
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend_dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="frontend-assets")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        candidate = (FRONTEND_DIST / path).resolve()
        if candidate.is_relative_to(FRONTEND_DIST.resolve()) and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/", include_in_schema=False)
    def api_home():
        return {"service": "PaperTalk API", "status": "ok"}
