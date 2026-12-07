"""GROBID-based parsing. Returns the same schema as the PyMuPDF fallback, plus `section` per paragraph."""
import hashlib, json, os
import xml.etree.ElementTree as ET
from pathlib import Path
import fitz, requests

GROBID = os.getenv("GROBID_URL", "http://localhost:8070")
T = "{http://www.tei-c.org/ns/1.0}"

def _txt(el): return " ".join("".join(el.itertext()).split())
def _page(el):
    c = el.get("coords")
    return int(c.split(",")[0]) if c else 0

def _bbox(el):
    c = el.get("coords")
    if not c:
        return None
    first = c.split(";")[0].split(",")[0]
    pts = [[float(v) for v in seg.split(",")[1:5]] for seg in c.split(";") if seg.split(",")[0] == first]
    return [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] + p[2] for p in pts), max(p[1] + p[3] for p in pts)]

def grobid_alive():
    try:
        return requests.get(f"{GROBID}/api/isalive", timeout=3).ok
    except requests.RequestException:
        return False

def tei_to_doc(xml: bytes, key: str):
    root = ET.fromstring(xml)
    paras, assets = [], {}
    def add(kind, text, el, section):
        if len(text) < 25 and kind == "text":
            return None
        pid = f"{key}:s{len(paras)}"
        paras.append({"id": pid, "page": _page(el), "kind": kind, "text": text, "section": section, "bbox": _bbox(el)})
        return pid
    ab = root.find(f".//{T}profileDesc/{T}abstract")
    if ab is not None:
        add("text", _txt(ab), ab, "Abstract")
    body = root.find(f".//{T}text/{T}body")
    for div in (body.findall(f"{T}div") if body is not None else []):
        head = div.find(f"{T}head")
        section = _txt(head) if head is not None else ""
        for el in div:
            tag = el.tag.replace(T, "")
            if tag == "p":
                add("text", _txt(el), el, section)
            elif tag == "formula":
                add("equation", _txt(el), el, section)
            elif tag == "figure":
                label = el.find(f"{T}label")
                kind = "Table" if el.get("type") == "table" else "Figure"
                desc = el.find(f"{T}figDesc")
                text = _txt(desc) if desc is not None else _txt(el)
                pid = add("caption", text, el, section)
                if pid and label is not None:
                    assets[f"{kind} {_txt(label)}"] = {"page": _page(el), "para": pid}
    return {"key": key, "paras": paras, "assets": assets, "parser": "grobid"}

def parse_grobid(path, key, cache: Path):
    h = hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]
    cf = cache / f"{h}.{key}.grobid.json"
    if cf.exists():
        return json.loads(cf.read_text())
    if not grobid_alive():
        return None
    form = [("teiCoordinates", c) for c in ("p", "figure", "formula")]
    with open(path, "rb") as f:
        r = requests.post(f"{GROBID}/api/processFulltextDocument", files={"input": f}, data=form, timeout=300)
    r.raise_for_status()
    doc = tei_to_doc(r.content, key)
    fd = fitz.open(path)
    for a in doc["assets"].values():  # page render as fallback visual (crop to bbox later)
        if a["page"]:
            img = cache / f"{h}_p{a['page']}.png"
            if not img.exists():
                fd[a["page"] - 1].get_pixmap(dpi=130).save(img)
            a["image"] = str(img)
    doc["pages"] = len(fd)
    cf.write_text(json.dumps(doc))
    return doc