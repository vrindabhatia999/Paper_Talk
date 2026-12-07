"""Classical-ML understanding layer: sentence roles + heading-based chaptering (no LLM calls)."""
import os, re

CUES = {
    "contribution": r"\bwe (propose|introduce|present|develop)\b|\bour (main )?contributions?\b|\bin this (paper|work)\b",
    "problem": r"\b(challenge|remains? (unclear|open)|lack of|limited by|bottleneck|problem of)\b",
    "method": r"\b(architecture|algorithm|objective|loss function|we (train|use|apply|compute|define))\b",
    "result": r"\b(outperform\w*|state-of-the-art|achieves?|improv\w+ (over|by)|accuracy|F1|BLEU)\b|\d+(\.\d+)?\s?%",
    "limitation": r"\b(limitations?|fails? to|future work|does not (generali[sz]e|scale)|weakness)\b",
}
CUES = {k: re.compile(v, re.I) for k, v in CUES.items()}
_clf = None

def _model():
    """Optional fine-tuned SciBERT classifier: set ROLE_MODEL=<hf id or local path> (labels = CUES keys)."""
    global _clf
    if _clf is None and os.getenv("ROLE_MODEL"):
        try:
            from transformers import pipeline
            _clf = pipeline("text-classification", model=os.environ["ROLE_MODEL"], truncation=True)
        except Exception:
            _clf = False
    return _clf if _clf is not False else None

def split_sents(t):
    return re.split(r"(?<=[.!?])\s+(?=[A-Z])", t)

def tag_roles(P):
    clf = _model()
    for p in P["paras"]:
        if p["kind"] != "text":
            p["roles"] = []
            continue
        sents = split_sents(p["text"])
        rules = {role for s in sents for role, rx in CUES.items() if rx.search(s)}
        if clf:  # model + rules: rules also rescue contribution/limitation, where the model is weakest
            try:
                roles = ({r["label"] for r in clf(sents)} - {"other"}) | (rules & {"contribution", "limitation"})
            except Exception:
                roles = rules
        else:
            roles = rules
        p["roles"] = sorted(roles)
    P["contributions"] = [p["id"] for p in P["paras"] if "contribution" in p["roles"]][:6]
    return P

CANON = [
    ("Related Work", r"related|prior work|literature"),
    ("Problem and Motivation", r"abstract|intro|background|motivation|problem|preliminar"),
    ("Method", r"method|approach|model|framework|architecture|algorithm|proposed"),
    ("Experiments", r"experiment|evaluat|result|setup|ablation|benchmark|analysis"),
    ("Limitations and Conclusion", r"limitation|discussion|conclu|future"),
]

def heading_plan(paras, min_chapters=3, min_paras=3):
    """Chapters from section headings. Returns None when structure is missing, so the LLM planner takes over."""
    if not any(p.get("section") for p in paras):
        return None
    labels, cur = [], CANON[1][0]
    for p in paras:
        for name, rx in CANON:
            if p.get("section") and re.search(rx, p["section"], re.I):
                cur = name
                break
        labels.append(cur)
    groups = []
    for i, lab in enumerate(labels):
        if groups and groups[-1]["title"] == lab:
            groups[-1]["end"] = i
        else:
            groups.append({"title": lab, "start": i, "end": i})
    merged = []
    for g in groups:  # absorb tiny groups into the previous chapter
        if merged and g["end"] - g["start"] + 1 < min_paras:
            merged[-1]["end"] = g["end"]
        else:
            merged.append(g)
    if len({g["title"] for g in merged}) < min_chapters:
        return None
    return [{**g, "goal": f"Explain the {g['title'].lower()} of the paper"} for g in merged]
