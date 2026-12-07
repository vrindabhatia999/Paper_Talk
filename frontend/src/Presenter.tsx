import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type CSSProperties,
  type FormEvent,
  type MouseEvent as ReactMouseEvent,
  type ReactNode,
} from "react";
import Motif, { hasSubjectScene } from "./Motifs";

type PNode = {
  icon?: string;
  label: string;
  note?: string;
  value?: number | null;
};
type Cap = { page: number; bbox: number[]; kind: string };
type Box = { page: number; bbox: number[] };
type PaperAnswer = {
  found: boolean;
  answer: string;
  citations: { id: string; page: number; bbox?: number[]; text: string }[];
};
type SlideArt = {
  kind: string;
  svg?: string;
  file?: string;
  url?: string;
  alt?: string;
  artist?: string;
  license?: string;
  license_url?: string;
  source_url?: string;
};
export type PSeg = {
  narration: string;
  headline?: string;
  pages: number[];
  verdict: string;
  motif?: string;
  slide?: { icon?: string; bullets?: string[]; big?: string | null };
  boxes?: Box[];
  diagram?: { kind: string; nodes: PNode[] } | null;
  captions?: Cap[];
  art?: SlideArt | null;
};
export type PChapter = { title: string; segments: PSeg[] };
const LABEL: Record<string, string> = {
  supported: "Supported by paper",
  partial: "Partly supported",
  unsupported: "Unsupported",
  story: "Story",
};
const MOTIFS = [
  "scan",
  "network",
  "chart",
  "gears",
  "idea",
  "target",
  "doc",
  "leaf",
  "orbit",
];
const HINTS: [string, RegExp][] = [
  ["leaf", /leaf|plant|crop|agricultur|disease/i],
  ["network", /neural|network|layer|deep learning|cnn|transformer/i],
  ["chart", /accuracy|result|improv|score|outperform|%/i],
  ["scan", /detect|identif|image|classif|segment/i],
  ["gears", /pipeline|algorithm|process|filter|optimi|step/i],
  ["idea", /propos|novel|introduc|idea|insight/i],
  ["target", /goal|aim|objective|focus/i],
  ["doc", /paper|literature|review|survey|related/i],
];
const pickMotif = (s: PSeg, chapterTitle = "", idx = 0) => {
  const text =
    `${chapterTitle} ${s.headline ?? ""} ${s.narration}`.toLowerCase();
  const scored = MOTIFS.map((m) => ({ m, score: 0 }));
  for (const [motif, rx] of HINTS) {
    if (rx.test(text)) {
      const entry = scored.find((x) => x.m === motif);
      if (entry) entry.score += 3;
    }
  }

  const chapterBoosts: Record<string, number> = {
    method: 2,
    system: 2,
    model: 2,
    results: 2,
    benchmark: 2,
    experiment: 2,
    problem: 1,
    limitation: 1,
    review: 1,
    dataset: 1,
  };

  for (const [key, boost] of Object.entries(chapterBoosts)) {
    if (text.includes(key)) {
      const entry = scored.find((x) => x.m === "gears" || x.m === "chart");
      if (entry) entry.score += boost;
    }
  }

  const best = scored.sort((a, b) => b.score - a.score)[0];
  if (best && best.score > 0) return best.m;

  const fallback =
    MOTIFS[(idx + text.length + chapterTitle.length) % MOTIFS.length];
  return fallback;
};

const THEMES = [
  ["#1e1b4b", "#4338ca", "#fde68a"],
  ["#042f2e", "#0f766e", "#fcd34d"],
  ["#3b0764", "#9333ea", "#fbcfe8"],
  ["#431407", "#c2410c", "#fef08a"],
  ["#052e16", "#15803d", "#bbf7d0"],
  ["#172554", "#2563eb", "#bae6fd"],
];

function CountUp({ text }: { text: string }) {
  const m = text.match(/\d+(?:\.\d+)?/);
  const [v, setV] = useState(0);
  useEffect(() => {
    if (!m) return;
    const end = parseFloat(m[0]);
    const t0 = performance.now();
    let raf = 0;
    const tick = (t: number) => {
      const k = Math.min(1, (t - t0) / 1200);
      setV(end * (1 - Math.pow(1 - k, 3)));
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [text]);
  if (!m) return <>{text}</>;
  const dec = (m[0].split(".")[1] ?? "").length;
  return (
    <>
      {text.slice(0, m.index)}
      {v.toFixed(dec)}
      {text.slice((m.index ?? 0) + m[0].length)}
    </>
  );
}

function Avatar({ talking }: { talking: boolean }) {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!talking) {
      setOpen(false);
      return;
    }
    const t = setInterval(() => setOpen((o) => !o), 140);
    return () => clearInterval(t);
  }, [talking]);
  return (
    <svg
      viewBox="0 0 200 240"
      className={`avatar ${talking ? "talking" : ""}`}
      role="img"
      aria-label="Presenter avatar"
    >
      <defs>
        <linearGradient id="shirtg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#818cf8" />
          <stop offset="1" stopColor="#4338ca" />
        </linearGradient>
      </defs>
      <path d="M20 240c0-48 32-72 80-72s80 24 80 72z" fill="url(#shirtg)" />
      <path d="M78 170l22 26 22-26z" fill="#fff" />
      <path d="M100 196v44" stroke="#c7d2fe" strokeWidth="3" />
      <rect x="88" y="150" width="24" height="28" rx="8" fill="#f2c9a0" />
      <ellipse cx="48" cy="106" rx="7" ry="11" fill="#e9b98c" />
      <ellipse cx="152" cy="106" rx="7" ry="11" fill="#e9b98c" />
      <ellipse cx="100" cy="100" rx="52" ry="58" fill="#f2c9a0" />
      <circle cx="68" cy="124" r="8" fill="#f4a3a3" opacity=".35" />
      <circle cx="132" cy="124" r="8" fill="#f4a3a3" opacity=".35" />
      <path
        d="M46 92c-4-52 40-70 62-62 30-4 52 22 46 62-14-22-34-30-54-30s-40 8-54 30z"
        fill="#3b2a20"
      />
      <g className="eyes">
        <ellipse cx="80" cy="102" rx="6" ry="7" fill="#222" />
        <ellipse cx="120" cy="102" rx="6" ry="7" fill="#222" />
      </g>
      <g fill="none" stroke="#222" strokeWidth="3">
        <circle cx="80" cy="102" r="15" />
        <circle cx="120" cy="102" r="15" />
        <path d="M95 102h10" />
      </g>
      <path
        className="brows"
        d="M68 82q12-8 24 0M108 82q12-8 24 0"
        stroke="#3b2a20"
        strokeWidth="4"
        fill="none"
        strokeLinecap="round"
      />
      <ellipse
        cx="100"
        cy="134"
        rx={open ? 13 : 11}
        ry={open ? 9 : 2.5}
        fill="#8b2b2b"
      />
    </svg>
  );
}

function Diagram({ d }: { d: { kind: string; nodes: PNode[] } }) {
  const [sel, setSel] = useState<number | null>(null);
  const max = Math.max(...d.nodes.map((n) => n.value ?? 0), 1);
  return (
    <div className="diagram">
      <div className="nodes">
        {d.nodes.map((n, i) => (
          <button
            key={i}
            className={`node ${sel === i ? "sel" : ""}`}
            style={{ animationDelay: `${0.3 + i * 0.35}s` }}
            onClick={() => setSel(sel === i ? null : i)}
            onMouseEnter={() => setSel(i)}
          >
            <span className="ni">{n.icon || "•"}</span>
            <b>{n.label}</b>
            {d.kind === "compare" && n.value != null && (
              <span className="bar">
                <u
                  style={{ height: `${Math.max(8, (n.value / max) * 100)}%` }}
                />
                <em>{n.value}</em>
              </span>
            )}
            {d.kind === "flow" && i < d.nodes.length - 1 && (
              <span className="arrow">›</span>
            )}
          </button>
        ))}
      </div>
      <p className="note-line">
        {sel != null
          ? d.nodes[sel].note || d.nodes[sel].label
          : "Hover or tap a step to see what it means"}
      </p>
    </div>
  );
}

export default function Presenter({
  chapters,
  pdfUrl,
  onClose,
}: {
  chapters: PChapter[];
  pdfUrl: string;
  onClose: () => void;
}) {
  const items = useMemo(
    () =>
      chapters.flatMap((c, ci) =>
        c.segments.map((s, si) => ({ ci, title: c.title, first: si === 0, s })),
      ),
    [chapters],
  );
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [rate, setRate] = useState(1);
  const [vr, setVr] = useState(false);
  const [zoom, setZoom] = useState<string | null>(null);
  const [artFailed, setArtFailed] = useState(false);
  const [askOpen, setAskOpen] = useState(false);
  const [question, setQuestion] = useState("");
  const [paperAnswer, setPaperAnswer] = useState<PaperAnswer | null>(null);
  const [askBusy, setAskBusy] = useState(false);
  const [charIdx, setCharIdx] = useState(0);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [voiceName, setVoiceName] = useState("");
  const stageRef = useRef<HTMLDivElement>(null);
  const synth =
    typeof window !== "undefined" ? window.speechSynthesis : undefined;
  const cur = items[idx];
  const base = pdfUrl.replace(/\/pdf$/, "");

  async function submitQuestion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const prompt = question.trim();
    if (!prompt || askBusy) return;
    setAskBusy(true);
    setPaperAnswer(null);
    try {
      const response = await fetch(`${base}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: prompt }),
      });
      const payload = await response.json();
      if (!response.ok)
        throw new Error(payload.detail || "Question request failed");
      setPaperAnswer(payload as PaperAnswer);
    } catch (error) {
      setPaperAnswer({
        found: false,
        answer:
          error instanceof Error
            ? error.message
            : "Could not reach the paper service.",
        citations: [],
      });
    } finally {
      setAskBusy(false);
    }
  }

  useEffect(() => {
    if (!synth) return;
    const load = () => {
      const v = synth
        .getVoices()
        .filter((x) => x.lang.toLowerCase().startsWith("en"));
      setVoices(v);
      setVoiceName(
        (c) =>
          c ||
          v.find((x) =>
            /samantha|google us english|google uk english female|karen|daniel/i.test(
              x.name,
            ),
          )?.name ||
          v[0]?.name ||
          "",
      );
    };
    load();
    synth.addEventListener("voiceschanged", load);
    return () => {
      synth.removeEventListener("voiceschanged", load);
      synth.cancel();
    };
  }, [synth]);

  useEffect(() => {
    if (!synth || !playing || !cur) return;
    let live = true;
    synth.cancel();
    const prefix = cur.first ? cur.title.length + 2 : 0;
    const u = new SpeechSynthesisUtterance(
      (cur.first ? `${cur.title}. ` : "") + cur.s.narration,
    );
    setCharIdx(0);
    u.onboundary = (e) => setCharIdx(Math.max(0, e.charIndex - prefix)); // follow the spoken word
    u.rate = rate;
    const v = voices.find((x) => x.name === voiceName);
    if (v) u.voice = v;
    u.onend = () => {
      if (live) {
        if (idx + 1 < items.length) setIdx(idx + 1);
        else setPlaying(false);
      }
    };
    u.onerror = () => {
      if (live) setPlaying(false);
    };
    synth.speak(u);
    return () => {
      live = false;
      synth.cancel();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idx, playing, rate, voiceName]);

  useEffect(() => {
    // keyboard: space = play/pause, arrows = slides, Esc = close zoom
    const k = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (
        tag === "SELECT" ||
        tag === "INPUT" ||
        tag === "TEXTAREA" ||
        (e.target as HTMLElement | null)?.isContentEditable
      )
        return;
      if (e.key === " ") {
        e.preventDefault();
        setPlaying((p) => !p);
      } else if (e.key === "ArrowRight")
        setIdx((i) => Math.min(items.length - 1, i + 1));
      else if (e.key === "ArrowLeft") setIdx((i) => Math.max(0, i - 1));
      else if (e.key === "Escape") {
        setZoom(null);
        setAskOpen(false);
      }
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [items.length]);

  useEffect(() => {
    setArtFailed(false);
  }, [idx]);

  if (!synth)
    return (
      <div className="stage">
        <div className="empty">
          This browser has no speech support. Try Chrome, Edge or Safari.
        </div>
      </div>
    );
  if (!cur) return null;

  const { s } = cur;
  const page = s.pages[0];
  const boxes = (s.boxes ?? [])
    .filter((b) => b.page === page)
    .map((b) => `box=${b.bbox.map((v) => v.toFixed(1)).join(",")}`);
  const pageUrl = page
    ? `${base}/page/${page}.png${boxes.length ? "?" + boxes.join("&") : ""}`
    : "";
  const fig = s.captions?.[0];
  const figUrl = fig
    ? `${base}/figure/${fig.page}.png?cap=${fig.bbox.map((v) => v.toFixed(1)).join(",")}&kind=${fig.kind}`
    : "";
  const artSrc = s.art
    ? s.art.kind === "svg" && s.art.svg
      ? `data:image/svg+xml;utf8,${encodeURIComponent(s.art.svg)}`
      : s.art.url
        ? s.art.url
        : s.art.file
          ? `${base.replace(/\/lectures\/[^/]+$/, "")}/art/${s.art.file}`
          : ""
    : "";
  const visualText = `${cur.title} ${s.headline ?? ""} ${s.narration}`;
  const nextSpace = s.narration.indexOf(" ", charIdx);
  const upto = !playing
    ? s.narration.length
    : charIdx === 0
      ? 0
      : nextSpace < 0
        ? s.narration.length
        : nextSpace;
  const bullets = (s.slide?.bullets ?? []).slice(0, 3);
  const big = s.slide?.big && /\d/.test(s.slide.big) ? s.slide.big : null;
  const th = THEMES[cur.ci % THEMES.length];
  const theme = {
    "--g1": th[0],
    "--g2": th[1],
    "--ac": th[2],
  } as CSSProperties;
  const look = (e: ReactMouseEvent<HTMLDivElement>) => {
    if (!vr) return;
    const r = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.setProperty(
      "--ry",
      `${(((e.clientX - r.left) / r.width - 0.5) * 10).toFixed(1)}deg`,
    );
    e.currentTarget.style.setProperty(
      "--rx",
      `${(-((e.clientY - r.top) / r.height - 0.5) * 7).toFixed(1)}deg`,
    );
  };

  const copy: ReactNode =
    big || bullets.length ? (
      <>
        {big ? (
          <div className="big">
            <CountUp text={big} />
          </div>
        ) : null}
        {bullets.length > 0 && (
          <ul>
            {bullets.map((b, i) => (
              <li key={i} style={{ animationDelay: `${0.4 + i * 0.9}s` }}>
                {b}
              </li>
            ))}
          </ul>
        )}
      </>
    ) : null;
  const visual: ReactNode =
    fig && !artFailed ? (
      <figure className="fig" onClick={() => setZoom(figUrl)}>
        <img
          src={figUrl}
          alt="Figure from the paper"
          onError={() => setArtFailed(true)}
        />
        <figcaption>From the paper · click to enlarge</figcaption>
      </figure>
    ) : s.diagram && s.diagram.nodes.length >= 2 ? (
      <Diagram key={idx} d={s.diagram} />
    ) : s.art?.kind === "commons" && artSrc && !artFailed ? (
      <figure className="external-art">
        <img
          className="artimg"
          src={artSrc}
          alt={s.art.alt || "Illustration related to this slide"}
          onError={() => setArtFailed(true)}
        />
        <figcaption>
          {s.art.artist && <span>{s.art.artist} · </span>}
          {s.art.license_url ? (
            <a href={s.art.license_url} target="_blank" rel="noreferrer">
              {s.art.license || "License"}
            </a>
          ) : (
            <span>{s.art.license || "Open license"}</span>
          )}
          {s.art.source_url && (
            <>
              <span> · </span>
              <a href={s.art.source_url} target="_blank" rel="noreferrer">
                Wikimedia Commons
              </a>
            </>
          )}
        </figcaption>
      </figure>
    ) : hasSubjectScene(visualText) ? (
      <Motif name={pickMotif(s, cur.title, idx)} text={visualText} />
    ) : artSrc && !artFailed ? (
      <img
        className="artimg"
        src={artSrc}
        alt=""
        onError={() => setArtFailed(true)}
      />
    ) : (
      <Motif name={pickMotif(s, cur.title, idx)} text={visualText} />
    );

  return (
    <div className="stage" ref={stageRef}>
      <div className="stage-top">
        <strong>PaperTalk presentation</strong>
        <span>
          <button className="ghost" onClick={() => setVr(!vr)}>
            {vr ? "Flat view" : "3D mode"}
          </button>{" "}
          <button
            className="ghost"
            onClick={() => stageRef.current?.requestFullscreen?.()}
          >
            Full screen
          </button>{" "}
          <button className="ghost" onClick={onClose}>
            Close
          </button>
        </span>
      </div>
      <div className="stage-main">
        <div
          className={`pt-deck ${vr ? "vr" : ""}`}
          style={theme}
          onMouseMove={look}
        >
          <div className="pt-bg">
            <i className="o1" />
            <i className="o2" />
            <i className="o3" />
            <div className="grid" />
          </div>
          <div className="pt-top">
            <div className="pt-steps">
              {chapters.map((_, ci) => (
                <i
                  key={ci}
                  className={ci < cur.ci ? "done" : ci === cur.ci ? "now" : ""}
                />
              ))}
            </div>
            <span className="pt-kicker">
              {s.slide?.icon ? `${s.slide.icon}  ` : ""}
              {cur.ci + 1}/{chapters.length} · {cur.title}
            </span>
          </div>
          <div className="pt-slide" key={`slide-${idx}`}>
            <div className="pt-copy">
              <h2>{s.headline || cur.title}</h2>
              {copy}
            </div>
            <div className="pt-visual">
              {visual}
              {pageUrl && (
                <button
                  className="pt-src"
                  onClick={() => setZoom(pageUrl)}
                  title="See the highlighted source"
                >
                  📄 p.{page} · {LABEL[s.verdict] ?? s.verdict}
                </button>
              )}
            </div>
          </div>
          <div className={`pt-avatar ${playing ? "talk" : ""}`}>
            <Avatar talking={playing} />
          </div>
          <div className="pt-bubble" key={`bubble-${idx}`}>
            <p>
              <span className="said">{s.narration.slice(0, upto)}</span>
              <span className="rest">{s.narration.slice(upto)}</span>
            </p>
          </div>
          {cur.first && (
            <div className="card" key={`card-${idx}`}>
              <span>Chapter {cur.ci + 1}</span>
              {cur.title}
            </div>
          )}
        </div>
      </div>
      <div className="controls">
        <button className="ghost" onClick={() => setIdx(Math.max(0, idx - 1))}>
          Prev
        </button>
        <button className="play" onClick={() => setPlaying(!playing)}>
          {playing ? "Pause" : idx > 0 ? "Resume" : "Start story"}
        </button>
        <button
          className="ghost"
          onClick={() => setIdx(Math.min(items.length - 1, idx + 1))}
        >
          Next
        </button>
        <input
          type="range"
          min={0}
          max={items.length - 1}
          value={idx}
          onChange={(e) => setIdx(Number(e.target.value))}
        />
        <span className="count">
          {idx + 1}/{items.length}
        </span>
        <select value={rate} onChange={(e) => setRate(Number(e.target.value))}>
          {[0.8, 1, 1.15, 1.3].map((r) => (
            <option key={r} value={r}>
              {r}x
            </option>
          ))}
        </select>
        <select
          value={voiceName}
          onChange={(e) => setVoiceName(e.target.value)}
        >
          {voices.map((v) => (
            <option key={v.name} value={v.name}>
              {v.name}
            </option>
          ))}
        </select>
        <div className="chapters">
          {chapters.map((c, ci) => (
            <button
              key={ci}
              className={cur.ci === ci ? "on" : ""}
              title={c.title}
              onClick={() => setIdx(items.findIndex((x) => x.ci === ci))}
            >
              {ci + 1}
            </button>
          ))}
        </div>
        <small className="count">Space · ← →</small>
        <button
          className="ghost ask-trigger"
          onClick={() => {
            setPlaying(false);
            setQuestion("");
            setPaperAnswer(null);
            setAskOpen(true);
          }}
        >
          Ask paper
        </button>
      </div>
      {askOpen && (
        <div className="ask-overlay">
          <section
            className="ask-panel"
            role="dialog"
            aria-modal="true"
            aria-labelledby="ask-title"
          >
            <header className="ask-head">
              <div>
                <span className="ask-eyebrow">Grounded in this paper</span>
                <h2 id="ask-title">Ask during the presentation</h2>
              </div>
              <button
                className="ghost"
                onClick={() => setAskOpen(false)}
                aria-label="Close question panel"
              >
                Close
              </button>
            </header>
            <form className="ask-form" onSubmit={submitQuestion}>
              <textarea
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask about a method, result, limitation, or term..."
                maxLength={1000}
                autoFocus
              />
              <button
                className="play"
                type="submit"
                disabled={askBusy || !question.trim()}
              >
                {askBusy ? "Searching paper..." : "Ask"}
              </button>
            </form>
            {paperAnswer && (
              <div
                className={`ask-answer ${paperAnswer.found ? "found" : "not-found"}`}
                aria-live="polite"
              >
                <strong>
                  {paperAnswer.found
                    ? "Answer from the paper"
                    : "Not established by retrieved passages"}
                </strong>
                <p>{paperAnswer.answer}</p>
                {paperAnswer.citations.length > 0 && (
                  <div className="ask-citations">
                    {paperAnswer.citations.map((citation) => (
                      <button
                        className="ask-citation"
                        key={`${citation.id}-${citation.page}`}
                        title={citation.text}
                        onClick={() => {
                          const box =
                            citation.bbox?.length === 4
                              ? `?box=${citation.bbox.join(",")}`
                              : "";
                          setZoom(`${base}/page/${citation.page}.png${box}`);
                          setAskOpen(false);
                        }}
                      >
                        Open page {citation.page}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
            <p className="ask-footnote">
              Answers use retrieved passages only. If the paper does not
              establish an answer, the panel says so.
            </p>
          </section>
        </div>
      )}
      {zoom && (
        <div className="zoom" onClick={() => setZoom(null)}>
          <img src={zoom} alt="Enlarged view" />
        </div>
      )}
    </div>
  );
}
