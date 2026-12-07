"""Illustrations per chapter. Order: (1) Gemini image model if IMAGE_MODEL is set and your key allows it,
(2) otherwise the text model draws a flat-style SVG scene. Failures never stop a lecture."""
import asyncio, base64, hashlib, html, json, os, re
from html.parser import HTMLParser
from urllib.parse import urlparse
import xml.etree.ElementTree as ET
from pathlib import Path
import requests

BACKEND_DIR = Path(__file__).resolve().parent
ART = BACKEND_DIR / ".cache/illus"; ART.mkdir(parents=True, exist_ok=True)
COMMONS_CACHE = ART / "commons"; COMMONS_CACHE.mkdir(parents=True, exist_ok=True)
COMMONS_IMAGES = COMMONS_CACHE / "images"; COMMONS_IMAGES.mkdir(parents=True, exist_ok=True)
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
COMMONS_STOP = {
    "about", "after", "also", "among", "based", "being", "between", "compared", "comparison",
    "comprehensive", "data", "from", "history", "including", "into", "model", "models", "paper",
    "population", "result", "results", "study", "their", "these", "this", "through", "using", "were",
    "which", "with", "work", "analysis", "approach", "research", "authors", "show", "shows",
    "broader", "bigger", "picture", "competing", "models", "model", "overview", "findings",
}
IMAGE_MODEL = os.getenv("IMAGE_MODEL", "")  # e.g. gemini-2.5-flash-image (check your quota with probe_images.py)
STYLE = ("Flat vector editorial illustration, friendly and clean, soft rounded shapes, indigo, amber, teal and pink palette, "
         "light background, one clear focal subject, no text, no letters, no logos. Scene: ")
SVG_SYS = ("You are an illustrator. Reply with ONLY one SVG, no markdown and no explanation. viewBox=\"0 0 480 320\". " + STYLE.replace("Flat", "flat", 1) +
           "Use circles, rounded rectangles, paths and soft gradients. A rounded light background shape first, then the focal subject centered "
           "and large, then 3-6 supporting shapes. No <text>, no <image>, no scripts, no external links. At most 60 elements.")

class _TextOnly(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

def _plain(value):
    parser = _TextOnly()
    parser.feed(html.unescape(value or ""))
    return " ".join(" ".join(parser.parts).split())

def _safe_commons_url(value, hosts):
    parsed = urlparse(value or "")
    return parsed.scheme == "https" and parsed.hostname in hosts

def commons_subject_key(scene):
    words = re.findall(r"[A-Za-z0-9'-]{3,}", scene or "")
    normalized = " ".join(words).lower()
    if re.search(r"jewish|judaism|hebrew|torah|synagogue|menorah|khazar|judean", normalized):
        return "jewish-history"
    if re.search(r"mango|mangifera", normalized):
        return "mango-leaf-disease"
    terms = [w for w in words if w.lower() not in COMMONS_STOP and not w.isdigit()]
    return "-".join(w.lower() for w in terms[:4]) or "research-topic"

def _commons_queries(scene):
    key = commons_subject_key(scene)
    if key == "jewish-history":
        return key, [
            "Jewish people reading Hebrew religious work Pinsk",
            "Jewish history people historical photograph",
            "Jewish community archival photograph",
        ]
    if key == "mango-leaf-disease":
        return key, [
            "mango leaf disease",
            "mango leaves plant pathology",
            "Mangifera indica leaf disease",
        ]
    terms = key.split("-")
    return key, [" ".join(terms), " ".join(terms[:3]), " ".join(terms[:2])]

def cache_commons_image(art):
    """Download a Commons thumbnail once so slides do not depend on browser hotlink access."""
    url = art.get("url", "")
    if not _safe_commons_url(url, {"upload.wikimedia.org", "thumb.wikimedia.org"}):
        return None
    key = hashlib.sha256(url.encode()).hexdigest()[:24]
    try:
        response = requests.get(
            url,
            headers={"User-Agent": "PaperTalk/0.1 (research presentation; Commons image attribution displayed)"},
            timeout=(4, 12),
            stream=True,
        )
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
        extensions = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}
        extension = extensions.get(content_type)
        if not extension:
            return None
        path = COMMONS_IMAGES / f"{key}{extension}"
        if not path.exists():
            data = bytearray()
            for chunk in response.iter_content(64 * 1024):
                data.extend(chunk)
                if len(data) > 8 * 1024 * 1024:
                    return None
            if not data:
                return None
            path.write_bytes(data)
        cached_art = {**art, "file": path.name}
        cached_art.pop("url", None)
        return cached_art
    except (requests.RequestException, OSError) as exc:
        print(f"[art] Commons image download unavailable ({type(exc).__name__})", flush=True)
        return None

def find_commons_image(scene):
    """Find a small set of freely licensed, attributable Commons images for a slide subject."""
    subject_key, queries = _commons_queries(scene)
    cache_file = COMMONS_CACHE / (hashlib.sha256(("v3:" + subject_key).encode()).hexdigest()[:24] + ".json")
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text())
            candidates = cached if isinstance(cached, list) else [cached]
            candidates = [item for item in candidates if isinstance(item, dict)
                          and _safe_commons_url(item.get("url"), {"upload.wikimedia.org", "thumb.wikimedia.org"})
                          and _safe_commons_url(item.get("source_url"), {"commons.wikimedia.org"})]
            if candidates:
                return candidates
        except (OSError, ValueError):
            pass

    allowed_hosts = {"upload.wikimedia.org", "thumb.wikimedia.org"}
    results = []
    for query in queries:
        try:
            response = requests.get(
                COMMONS_API,
                params={
                    "action": "query", "generator": "search", "gsrsearch": query,
                    "gsrnamespace": 6, "gsrlimit": 8, "prop": "imageinfo",
                    "iiprop": "url|extmetadata|mime", "iiurlwidth": 1000, "format": "json",
                },
                headers={"User-Agent": "PaperTalk/0.1 (research presentation; image attribution displayed)"},
                timeout=(4, 8),
            )
            response.raise_for_status()
            pages = response.json().get("query", {}).get("pages", {}).values()
        except (requests.RequestException, ValueError, TypeError) as exc:
            print(f"[art] Commons lookup unavailable for {query!r} ({type(exc).__name__})", flush=True)
            continue

        for page in sorted(pages, key=lambda item: item.get("index", 999)):
            info = (page.get("imageinfo") or [{}])[0]
            metadata = info.get("extmetadata") or {}
            license_name = _plain((metadata.get("LicenseShortName") or {}).get("value", ""))
            license_lower = license_name.lower()
            if not ("public domain" in license_lower or "cc0" in license_lower or re.search(r"\bcc\s*by(?:-sa)?\b", license_lower)):
                continue
            url = info.get("thumburl") or info.get("url", "")
            original_path = urlparse(info.get("url", "")).path.lower()
            mime = info.get("mime", "")
            if (mime and not mime.startswith("image/")) or (not mime and not original_path.endswith((".jpg", ".jpeg", ".png", ".webp", ".gif"))):
                continue
            source_url = info.get("descriptionurl", "")
            if not _safe_commons_url(url, allowed_hosts) or not _safe_commons_url(source_url, {"commons.wikimedia.org"}):
                continue
            if any(existing["url"] == url for existing in results):
                continue
            artist = _plain((metadata.get("Artist") or {}).get("value", "")) or "Unknown author"
            description = _plain((metadata.get("ImageDescription") or {}).get("value", ""))
            results.append({
                "kind": "commons",
                "url": url,
                "alt": (description or page.get("title", "Wikimedia Commons image"))[:240],
                "artist": artist[:180],
                "license": license_name,
                "license_url": _plain((metadata.get("LicenseUrl") or {}).get("value", "")),
                "source_url": source_url,
            })
    if results:
        try:
            cache_file.write_text(json.dumps(results))
        except OSError:
            pass
    return results or None

def clean_svg(txt):
    m = re.search(r"<svg\b.*?</svg>", txt or "", re.S | re.I)
    if not m:
        return None
    svg = m.group(0)
    if len(svg) > 24000 or re.search(r"<script|<foreignObject|<image|<iframe|\son\w+\s*=|javascript:|href\s*=\s*[\"']?\s*https?:|@import|url\(\s*[\"']?https?:", svg, re.I):
        return None
    if "xmlns=" not in svg[:300]:
        svg = svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    try:
        ET.fromstring(svg)
    except ET.ParseError:
        return None
    return svg

def png_from_gemini(scene):
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{IMAGE_MODEL}:generateContent",
                      headers={"x-goog-api-key": os.environ["LLM_API_KEY"], "Content-Type": "application/json"},
                      json={"contents": [{"parts": [{"text": STYLE + scene}]}], "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}}, timeout=90)
    r.raise_for_status()
    for p in r.json()["candidates"][0]["content"]["parts"]:
        d = p.get("inlineData") or p.get("inline_data")
        if d:
            return base64.b64decode(d["data"])
    return None

async def make_art(scene, llm, state):
    key = hashlib.sha256(scene.encode()).hexdigest()[:24]
    if (ART / f"{key}.png").exists():
        return {"kind": "png", "file": f"{key}.png"}
    if (ART / f"{key}.svg").exists():
        return {"kind": "svg", "svg": (ART / f"{key}.svg").read_text()}
    if state["png"]:
        try:
            data = await asyncio.to_thread(png_from_gemini, scene)
            if data:
                (ART / f"{key}.png").write_bytes(data)
                return {"kind": "png", "file": f"{key}.png"}
        except Exception as e:
            print(f"[art] image model unavailable ({type(e).__name__}); drawing SVG instead", flush=True)
            state["png"] = False
    try:
        svg = clean_svg(await llm(SVG_SYS, scene, max_tokens=3500))
    except Exception as e:
        print(f"[art] skipped one illustration: {str(e)[:80]}", flush=True)
        return None
    if svg:
        (ART / f"{key}.svg").write_text(svg)
        return {"kind": "svg", "svg": svg}
    return None

async def add_art(chapters, llm=None, progress=None, per_chapter=None):
    todo = []
    for ch in chapters:
        chapter_count = 0
        for s in ch["segments"]:
            sc = " ".join([str(ch.get("title") or ""), str(s.get("headline") or ""), str(s.get("narration") or "")]).strip()
            if sc and s.get("kind") != "story" and not s.get("captions") and not s.get("diagram") and (per_chapter is None or chapter_count < per_chapter):
                todo.append((s, sc))
                chapter_count += 1
    state, done, used, query_cache = {"png": bool(IMAGE_MODEL and os.getenv("LLM_API_KEY"))}, [0], set(), {}
    for s, sc in todo:
        cache_key = commons_subject_key(sc)
        if cache_key not in query_cache:
            query_cache[cache_key] = await asyncio.to_thread(find_commons_image, sc)
        candidates = query_cache[cache_key] or []
        art = next((candidate for candidate in candidates if candidate["url"] not in used), None)
        if art:
            used.add(art["url"])
            art = await asyncio.to_thread(cache_commons_image, art)
        if not art and llm and IMAGE_MODEL and os.getenv("ILLUSTRATIONS", "1") != "0":
            art = await make_art(sc, llm, state)
        if art:
            s["art"] = art
        done[0] += 1
        if progress:
            progress(done[0] / max(len(todo), 1))