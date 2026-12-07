"""paperlecture: research PDF -> chaptered, cited, verified lecture plan (JSON).
Usage:
  python paperlecture.py lecture paper.pdf [minutes]
  python paperlecture.py compare a.pdf b.pdf [c.pdf]
Env: LLM_API_KEY, LLM_BASE_URL, LLM_MODEL (any OpenAI-compatible provider; default Gemini free tier), CONCURRENCY (default 2)
"""
import asyncio, hashlib, json, os, re, sys, time
from pathlib import Path
import fitz  # PyMuPDF
from openai import APIConnectionError, APITimeoutError, AsyncOpenAI, InternalServerError, RateLimitError
from illustrate import add_art
from parse import parse_grobid
from roles import heading_plan, tag_roles

MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash-lite")
LLM_REQUEST_TIMEOUT = float(os.getenv("LLM_REQUEST_TIMEOUT", "30"))
client = AsyncOpenAI(base_url=os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/"),
                     api_key=os.getenv("LLM_API_KEY", "ollama"), timeout=LLM_REQUEST_TIMEOUT, max_retries=0)
MIN_GAP = float(os.getenv("LLM_MIN_INTERVAL", "7"))  # seconds between call starts: keeps free tiers under their per-minute limit
_last, _gate = [0.0], asyncio.Lock()

async def pace():
    async with _gate:
        wait = _last[0] + MIN_GAP - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        _last[0] = time.monotonic()

REASONING = os.getenv("LLM_REASONING")  # optional: low | medium | high
FALLBACK = os.getenv("LLM_FALLBACK_MODEL", "gemini-2.5-flash")  # used after repeated overload errors; set empty to disable
sem = asyncio.Semaphore(int(os.getenv("CONCURRENCY", "2")))  # free tiers: keep low
CACHE, OUT = Path(".cache"), Path("out")
CACHE.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)

# ---------- LLM helpers ----------
def err_text(e):
    """Gemini wraps errors in a list the SDK can't parse, so read the raw response body for the real reason."""
    try:
        return (e.response.text or str(e)).replace("\n", " ")[:300]
    except Exception:
        return str(e)[:300]

async def llm(system, user, max_tokens=4000):
    extra = {"reasoning_effort": REASONING} if REASONING else {}
    for attempt in range(4):  # keep total retry window bounded so jobs do not sit in "running" forever
        model = FALLBACK if (attempt >= 1 and FALLBACK) else MODEL
        try:
            async with sem:
                await pace()
                print(f"[llm] calling {model} (~{len(user) // 4} input tokens)...", flush=True)
                r = await client.chat.completions.create(
                    model=model, max_tokens=max_tokens * 2,  # headroom for thinking tokens
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}], **extra)
            ch = r.choices[0]
            if ch.finish_reason == "length":
                print("[llm] output was cut off at the token limit", flush=True)
            return ch.message.content or ""
        except (RateLimitError, APITimeoutError, APIConnectionError, InternalServerError) as e:
            detail = err_text(e)
            flat = detail.lower().replace(" ", "").replace("_", "")
            if "limit:0" in flat:  # heuristic: this model has no free quota on this key
                raise RuntimeError("This model has no free quota on your key. Set LLM_MODEL to another model. Detail: " + detail)
            if "perday" in flat:  # heuristic: daily quota, waiting minutes won't help
                raise RuntimeError("Daily free quota looks used up. Try again tomorrow, or switch model/provider. Detail: " + detail)
            wait = min(2 * 2 ** attempt, 15)
            ra = getattr(getattr(e, "response", None), "headers", {}).get("retry-after", "")
            if ra.isdigit():
                wait = max(wait, min(int(ra), 15))
            print(f"[llm] {type(e).__name__} {getattr(e, 'status_code', '')}: {detail} | waiting {wait}s (attempt {attempt + 1}/4)", flush=True)
            if attempt == 3:
                raise RuntimeError("Gemini stayed overloaded or rate limited. Wait a few minutes and retry, or change LLM_MODEL.")
            await asyncio.sleep(wait)
        except Exception as e:
            detail = err_text(e)
            print(f"[llm] unexpected {type(e).__name__}: {detail}", flush=True)
            raise RuntimeError("The model request failed unexpectedly. Please try again or switch model/provider. Detail: " + detail)
    raise RuntimeError("Gemini stayed overloaded or rate limited. Wait a few minutes and retry, or change LLM_MODEL.")

LLM_CACHE = CACHE / "llm"; LLM_CACHE.mkdir(exist_ok=True)

async def ask_json(system, user, **kw):
    key = LLM_CACHE / (hashlib.sha256((system + "\x00" + user).encode()).hexdigest()[:24] + ".json")
    if key.exists():
        print("[llm] reused saved answer", flush=True)
        return json.loads(key.read_text())
    for _ in range(3):
        t = re.sub(r"^```(?:json)?|```$", "", (await llm(system, user, **kw)).strip(), flags=re.M).strip()
        try:
            out = json.loads(t)
            key.write_text(json.dumps(out))
            return out
        except json.JSONDecodeError:
            user += "\n\nReturn ONLY valid JSON."
    raise ValueError("model did not return valid JSON")

# ---------- 1. Parse (layout-aware enough for MVP) ----------
CAP = re.compile(r"^(Figure|Fig\.|Table)\s*(\d+)\s*[.:|]", re.I)
MATH = set("=∑∏∫≤≥≈×∈∇∂λθσμαβ")

def parse_pdf(path, key):
    h = hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]
    cf = CACHE / f"{h}.{key}.v2.json"
    if cf.exists():
        return json.loads(cf.read_text())
    doc, paras, assets, section = fitz.open(path), [], {}, ""
    section_heading = re.compile(r"^(?:\d+(?:\.\d+)*[.)]?\s+)?(abstract|introduction|background|related work|methods?|methodology|approach|experiments?|results?|discussion|limitations?|conclusion|references)\b", re.I)
    for pno, page in enumerate(doc, 1):
        saved = False
        for i, b in enumerate(page.get_text("blocks")):
            text = " ".join(b[4].split())
            if b[6] != 0:
                continue
            heading = section_heading.match(text)
            if heading and (len(text) < 100 or heading.group(1).lower() == "abstract"):
                section = heading.group(1).title()
                if len(text) < 60:
                    continue
            if len(text) < 25:
                continue
            m, kind = CAP.match(text), "text"
            if m:
                kind = "caption"
                name = f"{'Table' if m[1].lower() == 'table' else 'Figure'} {m[2]}"
                if not saved:  # page render = fallback visual; crop to figure bbox later
                    img = CACHE / f"{h}_p{pno}.png"
                    page.get_pixmap(dpi=130).save(img); saved = True
                assets[name] = {"page": pno, "image": str(CACHE / f"{h}_p{pno}.png"), "para": f"{key}:p{pno}.{i}"}
            elif len(text) < 220 and sum(c in MATH for c in text) >= 3:
                kind = "equation"
            paras.append({"id": f"{key}:p{pno}.{i}", "page": pno, "kind": kind, "text": text,
                          "section": section, "bbox": [round(v, 1) for v in b[:4]]})
    out = {"key": key, "pages": len(doc), "paras": paras, "assets": assets}
    cf.write_text(json.dumps(out)); return out

# ---------- 2. Chapters ----------
PLAN_SYS = """You plan a lecture on a research paper. Given paragraph ids with 90-char previews,
return JSON: [{"title","goal","start":<index>,"end":<index>}] using 0-based paragraph indexes (inclusive).
Use the paper's natural arc (Problem, Related Work, Method, Experiments, Limitations; adapt to the paper).
Max 8 chapters, contiguous, skip references and boilerplate appendices."""

SCRIPT_SYS = """You are a warm, engaging teacher telling the story of one chapter of a research paper to a masters student.
A cartoon avatar will speak your words aloud, so write for the ear. Use ONLY the provided paragraphs for facts.
Return a JSON list of segments:
{"kind": "claim" | "story", "chapter_title": str on the first segment only (else null), "headline": str (max 8 words, shown as a slide title), "narration": str (1-3 short sentences),
 "cites": [paragraph ids], "slide": {"icon": one emoji that fits the idea, "bullets": [up to 3 phrases, max 8 words each, taken from the cited text; none for story], "big": one key NUMBER with its unit copied exactly from the cited text (like 94.5%), or null}, "diagram": null OR {"kind": "flow" (3-5 ordered steps of a process) | "compare" (2-5 numbers to compare), "nodes": [{"icon": one emoji, "label": max 4 words, "note": max 12 words from the cited text, "value": a number copied from the cited text (compare only) or null}]}, "motif": the picture that best fits this idea, one of scan|network|chart|gears|idea|target|doc|leaf|orbit, "visual": {"type": "figure|table|equation|none", "ref": "Figure 3" | paragraph id | null}}
Storytelling rules:
- Open the chapter with a hook: a question, or the problem in plain words. Never say "Welcome to this chapter".
- Move like a story: what was wrong, what the authors tried, what happened, why it matters. Use short transitions ("So what did they do?").
- Speak directly to the listener. Sentences under 25 words. No markdown, bullets, brackets or symbols; say numbers and symbols as you would aloud.
- kind "story" is only for hooks, transitions and analogies: no facts or numbers about the paper, empty cites. An analogy must be a clearly marked comparison ("think of it like...").
- kind "claim" segments carry every factual statement: each must be supported by its cited ids, numbers copied exactly. When you cite a figure or table, say what to look at; for equations, walk through each symbol in plain language.
- Craft: tell it as a story with tension (what was broken, why it mattered, the turning point, the evidence, the catch). Name the chapter as a story beat in chapter_title (3-5 words, like "The Bottleneck", "A Cleverer Idea", "Does It Hold Up?").
- Headlines are punchy takeaways of at most 7 words, not topic labels ("Labeling data is the real bottleneck", not "Dataset Challenges").
- Be concrete: name the method, the dataset and the numbers. Never use filler like "in today's world" or "plays a crucial role".
- After each key idea or result add one short story sentence saying why a student should care. Vary the rhythm: short punchy sentences next to longer ones. At most one analogy per chapter.
- slide bullets are insights in your own words, not copied sentences. The final chapter ends with the three things to remember.
- Say explicitly when the paper does not establish something.
- End the chapter with one story sentence that leads into what comes next.
Target about {words} words total."""

async def script_chapter(ch, paras, words):
    ctx = "\n".join(f"[{p['id']}] ({p['kind']}{'|' + ','.join(p.get('roles', [])) if p.get('roles') else ''}) {p['text']}" for p in paras)
    segs = await ask_json(SCRIPT_SYS.replace("{words}", str(words)),
                          f"Chapter: {ch['title']}\nGoal: {ch['goal']}\n\n{ctx}", max_tokens=6000)
    return {"title": ch["title"], "goal": ch["goal"], "segments": segs}

# ---------- 3. Faithfulness: deterministic number check + LLM verifier ----------
NUM = re.compile(r"\d+(?:\.\d+)?%?")

def numeric_issues(narr, src):
    s = src.replace(",", "")
    return [n for n in NUM.findall(narr.replace(",", ""))
            if not (n.isdigit() and int(n) < 10) and n not in s]

VERIFY_SYS = """You are a strict fact-checker. For each numbered segment, judge whether the narration is fully
supported by its source text. Return JSON: [{"i":int,"verdict":"supported|partial|unsupported","fix":str|null}]
where fix is a minimally edited narration containing only supported claims (null if supported)."""

async def verify_chapter(chapter, pmap):
    items = []
    for i, s in enumerate(chapter["segments"]):
        src = "\n".join(pmap[c]["text"] for c in s.get("cites", []) if c in pmap)
        s["pages"] = sorted({pmap[c]["page"] for c in s.get("cites", []) if c in pmap})
        s["boxes"] = [{"page": pmap[c]["page"], "bbox": pmap[c]["bbox"]} for c in s.get("cites", []) if c in pmap and pmap[c].get("bbox")]
        s["captions"] = [{"page": pmap[c]["page"], "bbox": pmap[c]["bbox"], "kind": "table" if pmap[c]["text"].lower().startswith("table") else "figure"}
                         for c in s.get("cites", []) if c in pmap and pmap[c].get("kind") == "caption" and pmap[c].get("bbox")]
        s["_src"] = src
        items.append(f"#{i}\nNARRATION: {s['narration']}\nSOURCE: {src or '(none cited)'}")
    verdicts = {v["i"]: v for v in await ask_json(VERIFY_SYS, "\n\n".join(items), max_tokens=4000)}
    for i, s in enumerate(chapter["segments"]):
        v = verdicts.get(i, {"verdict": "unsupported", "fix": None})
        src = s.pop("_src")
        s["bad_numbers"] = numeric_issues(s["narration"], src)
        sl = s.get("slide") or {}  # slide text may only carry numbers found in the cited source
        sl["bullets"] = [x for x in (sl.get("bullets") or [])[:3] if not numeric_issues(x, src)]
        if sl.get("big") and (numeric_issues(str(sl["big"]), src) or not re.search(r"\d", str(sl["big"]))):
            sl["big"] = None
        s["slide"] = sl
        dg, nodes = s.get("diagram"), []  # diagram text and values may only come from the cited source
        if isinstance(dg, dict) and isinstance(dg.get("nodes"), list):
            for nd in dg["nodes"][:5]:
                if not isinstance(nd, dict) or not nd.get("label") or numeric_issues(str(nd["label"]), src):
                    continue
                if numeric_issues(str(nd.get("note") or ""), src):
                    nd["note"] = ""
                val = nd.get("value")
                if val is not None and (not isinstance(val, (int, float)) or numeric_issues(str(val), src)):
                    nd["value"] = None
                nodes.append(nd)
            kind = "compare" if dg.get("kind") == "compare" and sum(n.get("value") is not None for n in nodes) >= 2 else "flow"
        s["diagram"] = {"kind": kind, "nodes": nodes} if len(nodes) >= 2 else None
        if s.get("kind") == "story" and not s.get("cites") and not s["bad_numbers"]:
            s["verdict"] = "story"  # hook, transition or analogy: no factual claim to check
            continue
        s["verdict"] = v["verdict"]
        if v["verdict"] != "supported" and v.get("fix"):
            s["original"], s["narration"] = s["narration"], v["fix"]
        if not s.get("cites"):
            s["verdict"] = "unsupported"
    return chapter

def score(chapters):
    segs = [s for c in chapters for s in c["segments"] if s["verdict"] != "story" and not s.get("auto")]  # story lines have no claims; auto figure slides are copied captions
    ok = sum(s["verdict"] == "supported" and not s["bad_numbers"] for s in segs)
    return {"segments": len(segs), "fully_supported": ok, "flagged": len(segs) - ok}

def load(pdf, key):
    """GROBID if running, else PyMuPDF fallback; then ML role tagging."""
    return tag_roles(parse_grobid(pdf, key, CACHE) or parse_pdf(pdf, key))

# ---------- Single-paper lecture ----------
def limit_chapters(plan, max_ch):
    """Short lectures get fewer chapters: merge the smallest neighbours (fewer model calls too)."""
    plan = [dict(c) for c in plan]
    while len(plan) > max_ch:
        k = min(range(len(plan) - 1), key=lambda i: plan[i + 1]["end"] - plan[i]["start"])
        a, b = plan[k], plan.pop(k + 1)
        a["end"] = b["end"]
        if b["title"] != a["title"]:
            a["title"] += " & " + b["title"]; a["goal"] += " " + b["goal"]
    return plan

ROLE_W = {"contribution": 5, "result": 4, "limitation": 4, "problem": 3, "method": 3}

def budget_paras(paras, max_chars=24000):
    """Long papers: keep the most informative paragraphs (original order) so each chapter fits the model and the time limit."""
    if sum(len(p["text"]) for p in paras) <= max_chars:
        return paras, False
    def score(p):
        return sum(ROLE_W.get(r, 0) for r in p.get("roles", [])) + (6 if p["kind"] == "caption" else 0) + (3 if p["kind"] == "equation" else 0)
    keep, used = set(), 0
    for i in sorted(range(len(paras)), key=lambda i: (-score(paras[i]), i)):
        n = len(paras[i]["text"])
        if used + n <= max_chars:
            keep.add(i); used += n
    return [p for i, p in enumerate(paras) if i in keep], True

CAP_LABEL = re.compile(r"^(Figure|Fig\.|Table)\s*(\d+)\s*[.:|]?\s*", re.I)
WORD = re.compile(r"[a-z][a-z0-9-]{2,}", re.I)
STOP_WORDS = {
    "about", "above", "after", "also", "among", "because", "been", "being", "between",
    "could", "does", "each", "from", "have", "into", "more", "most", "other", "paper",
    "results", "such", "than", "that", "their", "them", "then", "there", "these", "they",
    "this", "those", "through", "using", "were", "what", "when", "where", "which", "while",
    "with", "would", "study", "approach", "method", "proposed", "based",
}

def content_terms(text):
    return {w.lower() for w in WORD.findall(text or "") if w.lower() not in STOP_WORDS}

def build_evidence_map(P, max_claims=12):
    """Link abstract/contribution claims to caption candidates without claiming the match proves them."""
    paras = P.get("paras", [])
    candidates = []
    for p in paras:
        if p.get("kind") != "text":
            continue
        section = (p.get("section") or "").lower()
        text = p.get("text", "").strip()
        is_abstract = "abstract" in section or text.lower().startswith("abstract ")
        is_contribution = "contribution" in p.get("roles", [])
        if not (is_abstract or is_contribution):
            continue
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text)
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 45:
                continue
            terms = content_terms(sentence)
            if len(terms) < 3:
                continue
            if any(content_terms(sentence) == content_terms(c["claim"]) for c in candidates):
                continue
            candidates.append({
                "claim": sentence[:360],
                "source": "Abstract" if is_abstract else "Contribution",
                "source_page": p.get("page"),
                "terms": terms,
            })

    captions = [p for p in paras if p.get("kind") == "caption" and p.get("bbox")]
    out = []
    for candidate in candidates[:max_claims]:
        matches = []
        for caption in captions:
            label_match = CAP_LABEL.match(caption.get("text", ""))
            terms = content_terms(caption.get("text", ""))
            overlap = candidate["terms"] & terms
            if len(overlap) < 2:
                continue
            score = len(overlap) / max(1, min(len(candidate["terms"]), 12))
            matches.append({
                "label": label_match.group(0).rstrip(" .:") if label_match else "Figure or table",
                "kind": "table" if caption.get("text", "").lower().startswith("table") else "figure",
                "page": caption.get("page"),
                "bbox": caption["bbox"],
                "caption": caption.get("text", "")[:360],
                "score": round(score, 2),
                "paragraph_id": caption.get("id"),
            })
        matches.sort(key=lambda m: (m["score"], len(content_terms(m["caption"]))), reverse=True)
        out.append({
            "claim": candidate["claim"],
            "source": candidate["source"],
            "source_page": candidate["source_page"],
            "evidence": matches[:3],
            "found": bool(matches),
        })
    return out

def retrieve_passages(paras, question, limit=10):
    terms = content_terms(question)
    if not terms:
        return []
    ranked = []
    for p in paras:
        text = p.get("text", "")
        overlap = terms & content_terms(text)
        if overlap:
            ranked.append((len(overlap) + (2 if question.lower() in text.lower() else 0), p))
    ranked.sort(key=lambda item: (item[0], item[1].get("kind") == "caption"), reverse=True)
    return [p for _, p in ranked[:limit]]

ASK_SYS = """Answer the student's question using only the supplied passages from one research paper.
Return JSON: {\"found\": boolean, \"answer\": string, \"cites\": [paragraph ids]}.
If the passages do not directly answer the question, set found=false, give a brief explanation that the paper does not establish it, and cite any relevant passages only if useful.
For found=true, every factual sentence must be supported by supplied passages and cite the paragraph IDs that support it. Never use outside knowledge or invent a citation. Keep the answer concise."""

async def answer_from_paper(paras, question):
    passages = retrieve_passages(paras, question)
    if not passages:
        return {"found": False, "answer": "I could not find a relevant passage using those terms. Try rephrasing with terminology from the paper.", "citations": []}
    context = "\n\n".join(
        f"[{p['id']}] (page {p.get('page')}, {p.get('kind', 'text')}) {p.get('text', '')[:1800]}"
        for p in passages
    )
    result = await ask_json(ASK_SYS, f"QUESTION: {question}\n\nPAPER PASSAGES:\n{context}", max_tokens=900)
    if not isinstance(result, dict):
        return {"found": False, "answer": "The retrieved passages did not produce a usable answer.", "citations": []}
    valid = {p["id"]: p for p in passages}
    cited_ids = result.get("cites", [])
    ids = list(dict.fromkeys(i for i in cited_ids if isinstance(i, str) and i in valid)) if isinstance(cited_ids, list) else []
    found = bool(result.get("found")) and bool(ids)
    citations = [{"id": i, "page": valid[i].get("page"), "bbox": valid[i].get("bbox"), "text": valid[i].get("text", "")[:500]} for i in ids]
    answer = str(result.get("answer") or "")[:2000]
    if not found and not answer:
        answer = "The retrieved passages do not directly answer that question."
    return {"found": found, "answer": answer, "citations": citations}

def figure_slides(chapter_paras, chapter, limit=2):
    """Make sure the paper's own figures and tables appear: add a slide for captions no sentence cited."""
    used = {c for s in chapter["segments"] for c in s.get("cites", [])}
    out = []
    for p in chapter_paras:
        m = CAP_LABEL.match(p["text"])
        if len(out) >= limit:
            break
        if p["kind"] != "caption" or not p.get("bbox") or p["id"] in used or not m:
            continue
        label = f"{'Table' if m[1].lower() == 'table' else 'Figure'} {m[2]}"
        t = p["text"][m.end():]
        t = t if len(t) <= 240 else t[:240].rsplit(" ", 1)[0] + "..."
        out.append({"kind": "claim", "auto": True, "headline": label, "narration": f"Here is {label} from the paper. {t}",
                    "cites": [p["id"]], "pages": [p["page"]], "boxes": [{"page": p["page"], "bbox": p["bbox"]}],
                    "captions": [{"page": p["page"], "bbox": p["bbox"], "kind": "table" if label.startswith("Table") else "figure"}],
                    "slide": {"bullets": [], "big": None}, "diagram": None, "verdict": "supported", "bad_numbers": []})
    return out

MAX_MINUTES = 12

async def make_lecture(pdf, minutes=MAX_MINUTES, on_progress=None):
    minutes = max(3, min(int(minutes), MAX_MINUTES))  # hard cap: never longer than 12 minutes, whatever the paper length
    def prog(pct, msg):
        print(f"[{pct:3.0f}%] {msg}", flush=True)
        if on_progress:
            on_progress(pct, msg)
    prog(3, "Reading the paper")
    P = await asyncio.to_thread(load, pdf, "p1"); paras = P["paras"]; pmap = {p["id"]: p for p in paras}
    prog(12, "Planning the story")
    plan = heading_plan(paras, min_paras=8) or await ask_json(  # free when headings are clean; LLM only as fallback
        PLAN_SYS, "\n".join(f"{i}|{p['text'][:90]}" for i, p in enumerate(paras)), max_tokens=2500)
    plan = limit_chapters(plan, max(3, minutes // 3 + 1))  # 5 min -> 3 chapters, 12 min -> 5
    n, words, done, cut = len(plan), int(minutes * 150 / max(len(plan), 1)), [0], [False]
    async def write(c):
        ctx, was_cut = budget_paras(paras[c["start"]:c["end"] + 1])
        cut[0] = cut[0] or was_cut
        r = await script_chapter(c, ctx, words)
        beat = next((x.get("chapter_title") for x in r["segments"] if isinstance(x, dict) and x.get("chapter_title")), None)
        if beat:
            r["title"] = str(beat)[:60]  # chapter named as a story beat
        done[0] += 1; prog(15 + 45 * done[0] / n, f"Writing chapter {done[0]} of {n}")
        return r
    chapters = await asyncio.gather(*[write(c) for c in plan])
    done[0] = 0
    async def check(c):
        r = await verify_chapter(c, pmap)
        done[0] += 1; prog(60 + 25 * done[0] / n, f"Fact-checking chapter {done[0]} of {n}")
        return r
    chapters = await asyncio.gather(*[check(c) for c in chapters])
    for c, ch in zip(plan, chapters):
        ch["segments"] += figure_slides(paras[c["start"]:c["end"] + 1], ch)
    if os.getenv("ILLUSTRATIONS", "1") != "0":
        prog(86, "Finding relevant licensed illustrations")
        await add_art(chapters, llm, lambda f: prog(86 + 13 * f, "Finding relevant licensed illustrations"))
    prog(100, "Done")
    return {"mode": "lecture", "parser": P.get("parser", "pymupdf"), "condensed": cut[0], "max_minutes": MAX_MINUTES,
            "contributions": P["contributions"], "assets": P["assets"], "chapters": chapters,
            "evidence_map": build_evidence_map(P), "source_paragraphs": paras,
            "faithfulness": score(chapters)}

# ---------- 4. Compare 2-3 papers ----------
PROFILE_SYS = """Extract a profile of this paper. Return JSON with keys problem, method, data, results, limitations,
each a list of {"claim": str, "cites": [paragraph ids]}. Only claims directly supported by the text."""

COMPARE_SYS = """Write a comparison lecture across the papers from their profiles. Return JSON list of chapters:
[{"title","goal","segments":[{"narration","cites":[ids from ANY paper],"visual":{"type":"none","ref":null}}]}]
Cover problem framing, method differences, data/setup, results (note when numbers are not comparable),
limitations, and a closing 'when to use which'. Name papers by key (p1, p2...). Cite ids for every claim."""

async def make_comparison(pdfs):
    Ps = [load(f, f"p{i+1}") for i, f in enumerate(pdfs)]
    pmap = {p["id"]: p for P in Ps for p in P["paras"]}
    async def profile(P):
        txt = "\n".join(f"[{p['id']}] {p['text']}" for p in P["paras"])[:400_000]
        return {"paper": P["key"], **await ask_json(PROFILE_SYS, txt, max_tokens=4000)}
    profiles = await asyncio.gather(*[profile(P) for P in Ps])
    chapters = await ask_json(COMPARE_SYS, json.dumps(profiles), max_tokens=7000)
    chapters = await asyncio.gather(*[verify_chapter(c, pmap) for c in chapters])
    return {"mode": "compare", "assets": {P["key"]: P["assets"] for P in Ps},
            "chapters": chapters, "faithfulness": score(chapters)}

if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "lecture":
        res = asyncio.run(make_lecture(args[0], int(args[1]) if len(args) > 1 else 25))
    elif cmd == "compare":
        res = asyncio.run(make_comparison(args))
    else:
        sys.exit(__doc__)
    dest = OUT / f"{cmd}_{hashlib.md5(''.join(args).encode()).hexdigest()[:8]}.json"
    dest.write_text(json.dumps(res, indent=2, ensure_ascii=False))
    print(dest, res["faithfulness"])