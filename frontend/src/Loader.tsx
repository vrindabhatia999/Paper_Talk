import { useEffect, useState } from "react";

const STEPS: [string, number][] = [
  ["Reading", 0],
  ["Planning", 12],
  ["Writing", 15],
  ["Fact-checking", 60],
  ["Illustrating", 86],
  ["Finishing", 99],
];
const TIPS = [
  "Every sentence is checked against the paper, and cited by page.",
  "Click any slide's source badge to see the exact paragraph it came from.",
  "Long papers are condensed to their key ideas to fit 12 minutes.",
  "Green means the paper supports the claim. Amber and red mean check it yourself.",
  "Story sentences (hooks and analogies) carry no facts, so they are not fact-checked.",
];

export default function Loader({
  pct,
  msg,
  started,
}: {
  pct: number;
  msg: string;
  started: number;
}) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  const sec = Math.max(0, Math.floor((now - started) / 1000));
  const active = STEPS.reduce((a, [, at], i) => (pct >= at ? i : a), 0);
  return (
    <div className="ld" role="status" aria-live="polite">
      <div className="ld-head">
        <span className="ld-spin" />
        <b>{msg || "Working"}</b>
        <span className="ld-pct">{Math.round(pct)}%</span>
      </div>
      <div className="ld-track">
        <i style={{ width: `${Math.max(3, pct)}%` }} />
      </div>
      <ol className="ld-steps">
        {STEPS.map(([label], i) => (
          <li
            key={label}
            className={i < active ? "done" : i === active ? "now" : ""}
          >
            {i < active ? "✓ " : ""}
            {label}
          </li>
        ))}
      </ol>
      <p className="ld-tip">
        💡 {TIPS[Math.floor(sec / 6) % TIPS.length]}{" "}
        <span>
          · {Math.floor(sec / 60)}:{String(sec % 60).padStart(2, "0")}
        </span>
      </p>
    </div>
  );
}
