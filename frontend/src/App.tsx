import { useEffect, useState } from "react";
import Presenter from "./Presenter";
import Loader from "./Loader";

const API = import.meta.env.VITE_API_BASE ?? "https://vrindabhatia999-paprt-talk.hf.space/api";
type Verdict = "supported" | "partial" | "unsupported" | "story";
type Seg = {
  headline?: string;
  narration: string;
  cites: string[];
  pages: number[];
  verdict: Verdict;
  bad_numbers: string[];
};
type EvidenceMatch = {
  label: string;
  kind: "figure" | "table";
  page: number;
  caption: string;
  score: number;
};
type EvidenceClaim = {
  claim: string;
  source: "Abstract" | "Contribution";
  source_page: number | null;
  evidence: EvidenceMatch[];
  found: boolean;
};
type Chapter = { title: string; segments: Seg[] };
type Lecture = {
  condensed?: boolean;
  chapters: Chapter[];
  parser: string;
  evidence_map?: EvidenceClaim[];
  faithfulness: { segments: number; fully_supported: number; flagged: number };
};
type Status = "idle" | "running" | "done" | "error";
const LABEL: Record<Verdict, string> = {
  supported: "Supported",
  partial: "Partly supported",
  unsupported: "Unsupported",
  story: "Story",
};

export default function App() {
  const [id, setId] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState("");
  const [data, setData] = useState<Lecture | null>(null);
  const [page, setPage] = useState(1);
  const [active, setActive] = useState("");
  const [minutes, setMinutes] = useState(12);
  const [fileName, setFileName] = useState("");
  const [presenting, setPresenting] = useState(false);
  const [prog, setProg] = useState({ pct: 0, msg: "Uploading" });
  const [started, setStarted] = useState(0);

  async function begin(name: string, req: () => Promise<Response>) {
    setFileName(name);
    setStatus("running");
    setData(null);
    setError("");
    setId(null);
    setActive("");
    setProg({ pct: 0, msg: "Uploading" });
    setStarted(Date.now());
    try {
      const r = await req();
      if (!r.ok) {
        const body: { detail?: string } = await r.json().catch(() => ({}));
        throw new Error(body.detail ?? `Upload failed (${r.status})`);
      }
      setId((await r.json()).id);
    } catch (e) {
      setStatus("error");
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  const [link, setLink] = useState("");
  const upload = (f: File) => {
    const fd = new FormData();
    fd.append("file", f);
    return begin(f.name, () =>
      fetch(`${API}/lectures?minutes=${minutes}`, { method: "POST", body: fd }),
    );
  };
  const fromLink = () => {
    const url = link.trim();
    if (url)
      begin(url, () =>
        fetch(`${API}/lectures/from-url`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url, minutes }),
        }),
      );
  };

  useEffect(() => {
    if (!id) return;
    const t = setInterval(async () => {
      try {
        const j = await (await fetch(`${API}/lectures/${id}`)).json();
        if (j.status === "running") {
          setProg({ pct: j.progress ?? 0, msg: j.message ?? "" });
          return;
        }
        clearInterval(t);
        setStatus(j.status);
        if (j.result) setData(j.result);
        if (j.error) setError(j.error);
      } catch {
        clearInterval(t);
        setStatus("error");
        setError("Lost connection to the backend.");
      }
    }, 3000);
    return () => clearInterval(t);
  }, [id]);

  const spokenMin = data
    ? Math.max(
        1,
        Math.round(
          data.chapters.reduce(
            (n, c) =>
              n +
              c.segments.reduce(
                (m, s) => m + s.narration.split(/\s+/).length,
                0,
              ),
            0,
          ) / 150,
        ),
      )
    : 0;

  return (
    <div className="app">
      <header className="top">
        <h1>PaperTalk</h1>
        <p>
          Research papers explained chapter by chapter, with every claim cited.
        </p>
      </header>
      <div className="layout">
        <main className="panel">
          <label className="drop">
            <input
              type="file"
              accept="application/pdf"
              onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
            />
            <strong>{fileName || "Choose a research paper (PDF)"}</strong>
            <span>Up to 50 MB</span>
          </label>
          <div className="linkrow">
            <input
              value={link}
              onChange={(e) => setLink(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && fromLink()}
              placeholder="or paste an arXiv link or ID, e.g. arxiv.org/abs/2401.12345"
            />
            <button
              className="ghost"
              onClick={fromLink}
              disabled={status === "running"}
            >
              Create
            </button>
          </div>
          <div className="row">
            <label>
              Lecture length
              <select
                value={minutes}
                onChange={(e) => setMinutes(Number(e.target.value))}
              >
                {[5, 8, 12].map((m) => (
                  <option key={m} value={m}>
                    {m} min
                  </option>
                ))}
              </select>
            </label>
            <span className={`pill ${status}`}>{status}</span>
          </div>
          {status === "running" && (
            <Loader pct={prog.pct} msg={prog.msg} started={started} />
          )}
          {status === "error" && (
            <p className="err">{error || "Something went wrong."}</p>
          )}
          {data && (
            <>
              <button className="present" onClick={() => setPresenting(true)}>
                ▶ Present as story
              </button>
              {data.condensed && (
                <p className="note">
                  Long paper: condensed to its most important parts to fit the
                  12-minute limit.
                </p>
              )}
              <div className="stats">
                <div className="stat">
                  <b>
                    {data.faithfulness.fully_supported}/
                    {data.faithfulness.segments}
                  </b>
                  <span>Fully supported</span>
                </div>
                <div className="stat">
                  <b>{data.faithfulness.flagged}</b>
                  <span>Flagged</span>
                </div>
                <div className="stat">
                  <b>~{spokenMin} min</b>
                  <span>Spoken length</span>
                </div>
                <div className="stat">
                  <b>{data.parser}</b>
                  <span>Parser</span>
                </div>
              </div>
              {!!data.evidence_map?.length && (
                <section
                  className="evidence-map"
                  aria-labelledby="evidence-title"
                >
                  <h3 id="evidence-title">Claim-to-evidence map</h3>
                  <p className="note">
                    Caption matches are navigation clues, not proof that a
                    result establishes the claim.
                  </p>
                  {data.evidence_map.map((item, index) => (
                    <article
                      className="evidence-item"
                      key={`${item.source}-${item.source_page}-${index}`}
                    >
                      <button
                        className="evidence-claim"
                        onClick={() =>
                          item.source_page && setPage(item.source_page)
                        }
                      >
                        <span className="evidence-origin">
                          {item.source}
                          {item.source_page ? ` · p. ${item.source_page}` : ""}
                        </span>
                        <span>{item.claim}</span>
                      </button>
                      {item.found ? (
                        <div className="evidence-links">
                          {item.evidence.map((match, matchIndex) => (
                            <button
                              className="evidence-link"
                              key={`${match.page}-${match.label}-${matchIndex}`}
                              onClick={() => setPage(match.page)}
                              title={match.caption}
                            >
                              {match.label} · p. {match.page}
                            </button>
                          ))}
                        </div>
                      ) : (
                        <span className="evidence-missing">
                          No direct evidence found in a figure or table.
                        </span>
                      )}
                    </article>
                  ))}
                </section>
              )}
              {data.chapters.map((c, i) => (
                <section key={i}>
                  <h3>
                    {i + 1}. {c.title}
                  </h3>
                  {c.segments.map((s, j) => {
                    const key = `${i}-${j}`;
                    return (
                      <div
                        key={key}
                        className={`seg ${s.verdict} ${active === key ? "on" : ""}`}
                        onClick={() => {
                          setActive(key);
                          if (s.pages[0]) setPage(s.pages[0]);
                        }}
                      >
                        <p>{s.narration}</p>
                        <div className="meta">
                          <span className={`badge ${s.verdict}`}>
                            {LABEL[s.verdict]}
                          </span>
                          {s.pages.map((p) => (
                            <span key={p} className="chip">
                              p. {p}
                            </span>
                          ))}
                          {s.bad_numbers.length > 0 && (
                            <span className="chip">
                              unverified: {s.bad_numbers.join(", ")}
                            </span>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </section>
              ))}
            </>
          )}
        </main>
        <aside className="viewer">
          {id && status === "done" ? (
            <iframe
              key={page}
              title="Source paper"
              src={`${API}/lectures/${id}/pdf#page=${page}`}
            />
          ) : (
            <div className="empty">
              The source paper appears here. Click any sentence to jump to the
              page it cites.
            </div>
          )}
        </aside>
      </div>
      {presenting && data && id && (
        <Presenter
          chapters={data.chapters}
          pdfUrl={`${API}/lectures/${id}/pdf`}
          onClose={() => setPresenting(false)}
        />
      )}
    </div>
  );
}
