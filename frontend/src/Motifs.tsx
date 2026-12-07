// Subject scenes handle concrete topics; the motif switch remains a fallback for abstract ideas.
const NET = [
  [70, 150, 230],
  [45, 105, 165, 225, 275],
  [110, 190],
];
const XS = [90, 200, 310];

export function hasSubjectScene(text: string) {
  const topic = text.toLowerCase();
  return (
    (/mango|mangifera/.test(topic) &&
      /leaf|leaves|disease|spot|blight|pathogen|fung/.test(topic)) ||
    /jewish|judaism|hebrew|torah|synagogue|menorah|sabbath|passover/.test(
      topic,
    ) ||
    /edinburgh|new town|historic|historical|nineteenth.century|highland|urban|settling|settlement/.test(
      topic,
    ) ||
    /publishing|publisher|novel|literature|author|writer|manuscript|book|chapter/.test(
      topic,
    ) ||
    /family|families|community|migration|immigra|population|household|people/.test(
      topic,
    ) ||
    /crop|agricultur|farm|plant|leaf|seed|harvest|soil|field/.test(topic) ||
    /health|medical|patient|clinic|hospital|disease|diagnos|treatment|doctor/.test(
      topic,
    )
  );
}

function subjectScene(text: string) {
  const topic = text.toLowerCase();
  if (
    /mango|mangifera/.test(topic) &&
    /leaf|leaves|disease|spot|blight|pathogen|fung/.test(topic)
  ) {
    return (
      <>
        <path d="M196 265V142m0 67-62-44m62 20 73-58" className="mline" />
        <path
          d="M139 171C71 167 60 113 76 72c54 4 91 33 87 85-6 10-14 14-24 14ZM272 128c2-60 49-91 96-82 1 49-31 81-96 82ZM199 211c-58-4-79-46-69-81 48 4 73 32 69 81Z"
          className="mleaf"
        />
        <path
          d="M83 83q45 25 77 79m132-43q33-37 66-59m-150 91q-40-26-68-47"
          className="ml thin"
        />
        <g fill="#f59e8b" stroke="#7f1d1d" strokeWidth="3">
          <circle cx="115" cy="112" r="8" />
          <circle cx="142" cy="139" r="6" />
          <circle cx="311" cy="96" r="9" />
          <circle cx="338" cy="72" r="5" />
          <circle cx="151" cy="188" r="7" />
        </g>
        <circle
          cx="200"
          cy="264"
          r="28"
          fill="#f6c453"
          stroke="#5d8b41"
          strokeWidth="8"
        />
        <path d="M200 236v-9" className="ml" />
        <circle cx="200" cy="265" r="65" fill="none" className="ml thin" />
      </>
    );
  }
  if (
    /jewish|judaism|hebrew|torah|synagogue|menorah|sabbath|passover/.test(topic)
  ) {
    const religiousPractice =
      /torah|synagogue|menorah|sabbath|passover|ritual|worship|prayer/.test(
        topic,
      );
    if (religiousPractice) {
      return (
        <>
          <path d="M48 266h304M72 266V117l128-70 128 70v149" className="mf" />
          <path d="M62 120h276M83 119h234" className="mline" />
          <path
            d="M164 174q36-29 72 0v55q-36-25-72 0zM236 174q-36-29-72 0"
            className="mglass"
          />
          <path d="M200 176v48m-24-38 24 11 24-11" className="ml thin" />
          <path
            d="M322 226v-57m-31 18q0-24 31-24 31 0 31 24m-55-1q0-18 24-18 24 0 24 18m-46 6q0-12 22-12 22 0 22 12M278 226h88m-75 0-9 13m68-13 9 13"
            fill="none"
            stroke="var(--ac)"
            strokeWidth="7"
            strokeLinecap="round"
          />
          <path
            d="M200 88 209 104l18 3-13 13 3 18-17-9-17 9 3-18-13-13 18-3z"
            fill="var(--ac)"
            opacity=".8"
          />
        </>
      );
    }
    return (
      <>
        <path d="M52 244h296M68 244V125l132-78 132 78v119" className="mf" />
        <path d="M53 128h294M84 126h232" className="mline" />
        {[112, 200, 288].map((x) => (
          <g key={x}>
            <path
              d={`M${x - 19} 244v-66q0-19 19-19t19 19v66`}
              className="mglass"
            />
            <circle cx={x} cy="131" r="11" fill="var(--ac)" />
          </g>
        ))}
        <path d="M103 273h194M200 56v-20m-11 0h22" className="ml" />
        <rect
          x="77"
          y="267"
          width="246"
          height="13"
          rx="6"
          fill="var(--ac)"
          opacity=".6"
        />
      </>
    );
  }
  if (
    /edinburgh|new town|historic|historical|nineteenth.century|highland|urban|settling|settlement/.test(
      topic,
    )
  ) {
    return (
      <>
        <path d="M45 255h310M65 255V128l135-80 135 80v127" className="mf" />
        <path d="M48 128h304M72 127h256" className="mline" />
        {[95, 165, 235, 305].map((x) => (
          <g key={x}>
            <rect
              x={x - 17}
              y="151"
              width="34"
              height="42"
              rx="13"
              className="mglass"
            />
            <path d={`M${x} 151v42`} className="ml thin" />
            <rect
              x={x - 17}
              y="207"
              width="34"
              height="38"
              rx="14"
              className="mf"
            />
          </g>
        ))}
        <path d="M35 255h330" className="mline" />
        <circle cx="145" cy="221" r="9" fill="var(--ac)" />
        <path d="M145 231v24m0-14-10 9m10-9 10 9" className="mline" />
        <circle cx="178" cy="226" r="8" fill="#fff" />
        <path d="M178 235v20m0-12-9 8m9-8 9 8" className="ml" />
      </>
    );
  }
  if (
    /publishing|publisher|novel|literature|author|writer|manuscript|book|chapter/.test(
      topic,
    )
  ) {
    return (
      <>
        <path d="M52 82q72-28 148 5v175q-76-33-148-5z" className="mglass" />
        <path d="M348 82q-72-28-148 5v175q76-33 148-5z" className="mf" />
        <path
          d="M75 116q53-15 99 4M75 145q53-15 99 4M75 174q53-15 99 4M325 116q-53-15-99 4M325 145q-53-15-99 4M325 174q-53-15-99 4"
          className="ml thin"
        />
        <path d="m300 36 24 12-73 133-26 15 2-31z" fill="var(--ac)" />
        <path d="m225 165 26 16-26 16z" className="mf" />
        <path d="M282 57l23 13" className="ml" />
      </>
    );
  }
  if (
    /family|families|community|migration|immigra|population|household|people/.test(
      topic,
    )
  ) {
    return (
      <>
        <path d="M50 168 200 62l150 106v119H50z" className="mf" />
        <path d="M35 171 200 50l165 121" className="mline" />
        <rect
          x="165"
          y="198"
          width="70"
          height="89"
          rx="30"
          className="mglass"
        />
        <circle cx="120" cy="182" r="23" fill="var(--ac)" />
        <path d="M81 277v-35q0-34 39-34t39 34v35z" fill="var(--ac)" />
        <circle cx="280" cy="182" r="23" fill="#fda4af" />
        <path d="M241 277v-35q0-34 39-34t39 34v35z" fill="#fda4af" />
        <path d="M55 287h290" className="ml" />
      </>
    );
  }
  if (/crop|agricultur|farm|plant|leaf|seed|harvest|soil|field/.test(topic)) {
    return (
      <>
        <path d="M200 275V88" className="mline" />
        <path
          d="M198 205C92 207 79 135 91 91c72 2 113 41 107 114ZM202 169c6-81 70-111 119-101 0 62-42 105-119 101ZM199 235c-55-1-83-33-82-65 45-3 78 19 82 65ZM202 222c5-48 40-68 75-62-2 37-29 63-75 62Z"
          className="mleaf"
        />
        <path
          d="M105 117q45 29 89 83m105-92q-44 31-96 60m-71 21 68 39"
          className="ml thin"
        />
        <path d="M120 275h160" className="mline" />
      </>
    );
  }
  if (
    /health|medical|patient|clinic|hospital|disease|diagnos|treatment|doctor/.test(
      topic,
    )
  ) {
    return (
      <>
        <path
          d="M200 54c-22-29-73-20-73 22 0 45 73 105 73 105s73-60 73-105c0-42-51-51-73-22Z"
          className="mglass"
        />
        <path d="M200 79v57m-28-29h56" className="mline" />
        <path d="M57 225h72l18-29 28 57 23-45 19 17h126" className="ml" />
        <circle cx="200" cy="226" r="83" fill="none" className="ml thin" />
      </>
    );
  }
  return null;
}

export default function Motif({
  name,
  text = "",
}: {
  name: string;
  text?: string;
}) {
  const art =
    subjectScene(text) ??
    (() => {
      switch (name) {
        case "scan":
          return (
            <>
              <rect
                x="90"
                y="30"
                width="190"
                height="240"
                rx="18"
                className="mf"
              />
              <path
                d="M120 80h110M120 112h130M120 144h90M120 176h120M120 208h70"
                className="ml"
              />
              <circle
                cx="125"
                cy="55"
                r="7"
                className="m-pulse"
                fill="var(--ac)"
              />
              <g className="m-float">
                <circle cx="258" cy="168" r="52" className="mglass" />
                <path d="M296 206l42 42" className="mhandle" />
              </g>
            </>
          );
        case "network":
          return (
            <>
              {NET.slice(0, -1).flatMap((ys, i) =>
                ys.flatMap((y1) =>
                  NET[i + 1].map((y2) => (
                    <line
                      key={`${i}-${y1}-${y2}`}
                      x1={XS[i]}
                      y1={y1}
                      x2={XS[i + 1]}
                      y2={y2}
                      className="ml thin"
                    />
                  )),
                ),
              )}
              {NET.flatMap((ys, i) =>
                ys.map((y, j) => (
                  <circle
                    key={`n${i}-${j}`}
                    cx={XS[i]}
                    cy={y}
                    r="15"
                    className="m-pulse"
                    style={{
                      animationDelay: `${(i * 3 + j) * 0.25}s`,
                      fill: i === 2 ? "var(--ac)" : "rgba(255,255,255,.85)",
                    }}
                  />
                )),
              )}
            </>
          );
        case "chart":
          return (
            <>
              <path d="M50 250h300" className="ml" />
              {[60, 95, 80, 140, 185].map((h, i) => (
                <rect
                  key={i}
                  x={70 + i * 56}
                  y={250 - h}
                  width="38"
                  height={h}
                  rx="8"
                  className="m-grow"
                  style={{
                    animationDelay: `${i * 0.18}s`,
                    fill: i === 4 ? "var(--ac)" : "rgba(255,255,255,.28)",
                  }}
                />
              ))}
              <polyline
                points="89,170 145,140 201,150 257,105 313,62"
                className="mline"
              />
              {[
                [89, 170],
                [145, 140],
                [201, 150],
                [257, 105],
                [313, 62],
              ].map(([x, y], i) => (
                <circle key={i} cx={x} cy={y} r="7" fill="#fff" />
              ))}
            </>
          );
        case "gears":
          return (
            <>
              <g className="m-spin" style={{ transformOrigin: "145px 160px" }}>
                <circle cx="145" cy="160" r="62" className="mteeth" />
                <circle cx="145" cy="160" r="48" className="mf" />
                <circle cx="145" cy="160" r="16" fill="var(--ac)" />
              </g>
              <g
                className="m-spin rev"
                style={{ transformOrigin: "262px 100px" }}
              >
                <circle cx="262" cy="100" r="42" className="mteeth" />
                <circle cx="262" cy="100" r="31" className="mf" />
                <circle cx="262" cy="100" r="11" fill="var(--ac)" />
              </g>
            </>
          );
        case "idea":
          return (
            <>
              {Array.from({ length: 8 }, (_, i) => (
                <path
                  key={i}
                  d="M200 28v-18"
                  className="ml m-pulse"
                  style={{
                    transform: `rotate(${i * 45 - 157}deg)`,
                    transformOrigin: "200px 130px",
                    animationDelay: `${i * 0.15}s`,
                  }}
                />
              ))}
              <circle cx="200" cy="130" r="64" className="mglass" />
              <path d="M176 135l24 24 24-24M200 159v36" className="mline" />
              <rect
                x="172"
                y="198"
                width="56"
                height="22"
                rx="8"
                className="mf"
              />
              <rect
                x="180"
                y="224"
                width="40"
                height="16"
                rx="8"
                className="mf"
              />
            </>
          );
        case "target":
          return (
            <>
              {[110, 78, 46].map((r, i) => (
                <circle
                  key={r}
                  cx="190"
                  cy="160"
                  r={r}
                  className={i % 2 ? "mf" : "mglass"}
                />
              ))}
              <circle
                cx="190"
                cy="160"
                r="14"
                className="m-pulse"
                fill="var(--ac)"
              />
              <path
                d="M335 35L196 154M335 35l-6 34M335 35l-34 6"
                className="mline"
              />
            </>
          );
        case "doc":
          return (
            <>
              <rect
                x="120"
                y="45"
                width="190"
                height="230"
                rx="16"
                className="mf"
                style={{ opacity: 0.5 }}
                transform="rotate(7 215 160)"
              />
              <rect
                x="95"
                y="35"
                width="190"
                height="230"
                rx="16"
                className="mf"
              />
              <path
                d="M125 80h100M125 112h130M125 176h100M125 208h120"
                className="ml"
              />
              <rect
                x="120"
                y="136"
                width="140"
                height="22"
                rx="6"
                className="m-pulse"
                fill="var(--ac)"
                style={{ opacity: 0.55 }}
              />
            </>
          );
        case "leaf":
          return (
            <>
              <path
                d="M200 30C305 75 325 190 200 270 75 190 95 75 200 30Z"
                className="mleaf"
              />
              <path
                d="M200 55V280M200 120l-48-28M200 160l60-34M200 200l-55-30M200 235l42-24"
                className="ml thin"
              />
              <circle
                cx="168"
                cy="140"
                r="10"
                className="m-pulse"
                fill="#fb7185"
              />
              <circle
                cx="236"
                cy="190"
                r="8"
                className="m-pulse"
                fill="#fb7185"
                style={{ animationDelay: ".4s" }}
              />
            </>
          );
        default:
          return (
            <>
              {[0, 60, 120].map((a) => (
                <ellipse
                  key={a}
                  cx="200"
                  cy="150"
                  rx="130"
                  ry="46"
                  className="ml thin"
                  transform={`rotate(${a} 200 150)`}
                />
              ))}
              <circle cx="200" cy="150" r="40" className="mglass" />
              <circle cx="200" cy="150" r="14" fill="var(--ac)" />
              <g className="m-spin" style={{ transformOrigin: "200px 150px" }}>
                <circle cx="330" cy="150" r="11" fill="#fff" />
                <circle cx="70" cy="150" r="8" fill="var(--ac)" />
              </g>
            </>
          );
      }
    })();
  return (
    <svg className="motif" viewBox="0 0 400 300" role="img" aria-hidden="true">
      {art}
    </svg>
  );
}
