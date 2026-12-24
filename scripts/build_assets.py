#!/usr/bin/env python3
"""Build the static SVG artwork for the profile README.

Every image is drawn twice, once for GitHub's dark theme and once for the
light theme, and the README picks one with <picture>. Nothing here calls a
third-party image service, so the profile never shows a broken widget.

    python3 scripts/build_assets.py        # writes assets/*.svg

Edit the data in the DATA section and run it again.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets"

SANS = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace"

THEMES = {
    "dark": dict(
        bg="#0A0A0A", panel="#101010", panel2="#161616", line="#262626", line2="#1C1C1C",
        ink="#EDEDED", ink2="#B5B5AF", ink3="#7A7A72", ink4="#454540",
        accent="#E07856", lime="#C7F574", green="#6FDC8C", blue="#7AB8FF",
        gold="#E8C46B", violet="#C792EA",
    ),
    "light": dict(
        bg="#FBFAF7", panel="#FFFFFF", panel2="#F3F1EC", line="#E2DFD7", line2="#ECEAE4",
        ink="#171717", ink2="#45443F", ink3="#6F6E66", ink4="#B3B1A8",
        accent="#C45A36", lime="#5A8A0E", green="#23925A", blue="#2F6FD1",
        gold="#9A7210", violet="#8048B8",
    ),
}

# --------------------------------------------------------------------- DATA

PHRASES = [
    "production AI · RAG · voice agents",
    "java · spring boot · microservices",
    "team lead @ zerocode innovations",
]

HEADER_CHIPS = ["4+ yrs in production", "team lead", "java · spring boot", "rag · voice agents"]

STACK = [
    ("backend", "accent", ["Java", "Spring Boot", "Spring Security", "Hibernate / JPA", "Microservices",
                           "REST · OpenAPI", "Kafka", "FastAPI"]),
    ("ai", "lime", ["OpenAI API", "Gemini", "RAG pipelines", "pgvector", "Voice agents", "InsightFace",
                    "Prompt engineering"]),
    ("data", "blue", ["PostgreSQL", "MySQL", "SQL Server", "MongoDB", "Redis", "Elasticsearch", "Supabase"]),
    ("cloud · ops", "gold", ["AWS", "Azure", "Docker", "GitHub Actions", "Linux", "Nginx", "Maven"]),
    ("web · mobile", "violet", ["TypeScript", "React", "Node.js", "Angular", "Kotlin", "Jetpack Compose"]),
    ("quality", "green", ["JUnit", "Mockito", "pytest", "JMeter", "Postman", "Observability"]),
]

PROJECTS = [
    dict(
        slug="facefolders", num="01", kind="open source · python",
        title="facefolders",
        lines=["Sort trip photos into one folder per person, or",
               "find every photo of someone from one selfie.",
               "Offline and private. Copies, never moves."],
        tags=["Python", "InsightFace", "ONNX", "FastAPI", "CLI"],
        meta="MIT · CI on Linux, macOS, Windows",
    ),
    dict(
        slug="form-autofill", num="02", kind="ai · full stack",
        title="dynamic form autofill",
        lines=["Upload any form. Gemini reads the layout and",
               "turns it into a live digital form, then",
               "dictation fills the fields. Nothing hard-coded."],
        tags=["TypeScript", "React", "Node", "Gemini", "Zod"],
        meta="vision → JSON schema → dynamic UI",
    ),
    dict(
        slug="finance-app", num="03", kind="mobile · backend",
        title="personal finance app",
        lines=["Android app in Jetpack Compose (MVVM) on a",
               "Kotlin Spring Boot API: JWT auth, budgets,",
               "transactions and analytics."],
        tags=["Kotlin", "Compose", "Spring Boot", "JWT", "PostgreSQL"],
        meta="android + rest api · documented",
    ),
    dict(
        slug="auth-svc", num="04", kind="backend · security",
        title="auth-svc",
        lines=["Reusable Spring Boot 3 auth service: JWT access",
               "and refresh tokens, roles and fine-grained",
               "authorities, with a sample resource service."],
        tags=["Java 17", "Spring Security", "JWT", "MySQL", "Swagger"],
        meta="drop-in auth for microservices",
    ),
]

SOCIALS = [
    ("linkedin", "LinkedIn", "in/sujwalboppana"),
    ("portfolio", "Portfolio", "sujwalboppana.github.io"),
    ("email", "Email", "sujwalboppana2000@gmail.com"),
]

# ------------------------------------------------------------------ helpers


def x(s: str) -> str:
    return escape(s)


def mono_w(text: str, size: float) -> float:
    return len(text) * size * 0.6


def svg_open(w: int, h: int, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{x(title)}">\n<title>{x(title)}</title>\n')


def frame(w: int, h: int, t: dict, r: int = 18) -> str:
    return (f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="{r}" '
            f'fill="{t["bg"]}" stroke="{t["line"]}"/>\n')


def dots(w: int, h: int, t: dict, pid: str) -> str:
    return (f'<defs><pattern id="{pid}" width="22" height="22" patternUnits="userSpaceOnUse">'
            f'<circle cx="1" cy="1" r="1" fill="{t["ink4"]}" opacity="0.35"/></pattern></defs>\n'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="17" fill="url(#{pid})"/>\n')


def chip(cx: float, cy: float, text: str, t: dict, dot: str | None = None, size: float = 13,
         fill: str | None = None) -> tuple[str, float]:
    pad = 12
    dw = 14 if dot else 0
    w = mono_w(text, size) + pad * 2 + dw
    h = size + 15
    s = (f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="{h}" rx="7" '
         f'fill="{fill or t["panel2"]}" stroke="{t["line"]}"/>\n')
    if dot:
        s += f'<circle cx="{cx+pad+3:.1f}" cy="{cy+h/2:.1f}" r="3.5" fill="{t[dot]}"/>\n'
    s += (f'<text x="{cx+pad+dw:.1f}" y="{cy+h/2+size*0.35:.1f}" font-family="{MONO}" '
          f'font-size="{size}" fill="{t["ink2"]}">{x(text)}</text>\n')
    return s, w


def label(xx: float, yy: float, text: str, t: dict, size: float = 12, color: str = "ink3") -> str:
    return (f'<text x="{xx}" y="{yy}" font-family="{MONO}" font-size="{size}" letter-spacing="1.6" '
            f'fill="{t[color]}">{x(text)}</text>\n')


# ------------------------------------------------------------------- header


def typing(t: dict, x0: float, y0: float, size: float) -> str:
    """Cycle through PHRASES with a typed-out effect (SMIL, works in <img>)."""
    cw = size * 0.6
    per = 4.2            # seconds per phrase
    total = per * len(PHRASES)
    type_t, hold_t, del_t = 1.6, 1.9, 0.5
    out = [f'<text x="{x0}" y="{y0}" font-family="{MONO}" font-size="{size}" fill="{t["accent"]}">$</text>\n']
    tx = x0 + cw * 2
    cursor_x_vals, cursor_keys = [], []
    for i, phrase in enumerate(PHRASES):
        n = len(phrase)
        start = i * per
        vals, keys = ["0"], ["0"]
        # typing: one step per character
        for c in range(1, n + 1):
            vals.append(f"{c*cw:.1f}")
            keys.append(f"{(start + type_t * c / n) / total:.5f}")
        # hold, then delete
        keys.append(f"{(start + type_t + hold_t) / total:.5f}")
        vals.append(f"{n*cw:.1f}")
        keys.append(f"{(start + type_t + hold_t + del_t) / total:.5f}")
        vals.append("0")
        keys.append("1")
        vals.append("0")
        # first key must be 0; if start>0 the phrase sits at width 0 until it starts
        if start > 0:
            vals.insert(1, "0")
            keys.insert(1, f"{start/total:.5f}")
        cid = f"clip{i}{t['bg'][1:]}"
        base = f"{n*cw:.1f}" if i == 0 else "0"   # static fallback shows the first phrase
        out.append(f'<clipPath id="{cid}"><rect x="{tx}" y="{y0-size}" width="{base}" height="{size*1.5}">'
                   f'<animate attributeName="width" values="{";".join(vals)}" keyTimes="{";".join(keys)}" '
                   f'dur="{total}s" calcMode="discrete" repeatCount="indefinite"/></rect></clipPath>\n')
        out.append(f'<text x="{tx}" y="{y0}" font-family="{MONO}" font-size="{size}" fill="{t["ink"]}" '
                   f'clip-path="url(#{cid})">{x(phrase)}</text>\n')
        for v, k in zip(vals, keys):
            cursor_x_vals.append((float(k), tx + float(v)))
    # cursor follows the active phrase: take the max width at each key time
    cursor_x_vals.sort()
    merged: dict[float, float] = {}
    for k, v in cursor_x_vals:
        merged[k] = max(merged.get(k, tx), v)
    ks = sorted(merged)
    first_end = tx + len(PHRASES[0]) * cw
    out.append(f'<rect x="{first_end:.1f}" y="{y0-size+3}" width="{cw*0.62:.1f}" height="{size+2}" fill="{t["accent"]}">'
               f'<animate attributeName="x" values="{";".join(f"{merged[k]:.1f}" for k in ks)}" '
               f'keyTimes="{";".join(f"{k:.5f}" for k in ks)}" dur="{total}s" calcMode="discrete" '
               f'repeatCount="indefinite"/>'
               f'<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>\n')
    return "".join(out)


def flow_panel(t: dict, px: float, py: float, pw: float, ph: float) -> str:
    """A small live request-path diagram: client → gateway → services → stores/LLM."""
    s = [f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{t["panel"]}" stroke="{t["line"]}"/>\n']
    s.append(f'<line x1="{px}" y1="{py+40}" x2="{px+pw}" y2="{py+40}" stroke="{t["line2"]}"/>\n')
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        s.append(f'<circle cx="{px+20+i*16}" cy="{py+20}" r="5" fill="{c}" opacity="0.85"/>\n')
    s.append(f'<text x="{px+pw-18}" y="{py+24}" text-anchor="end" font-family="{MONO}" font-size="12" '
             f'fill="{t["ink3"]}">request path</text>\n')
    s.append(f'<circle cx="{px+pw-118}" cy="{py+20}" r="4" fill="{t["green"]}">'
             f'<animate attributeName="opacity" values="1;0.25;1" dur="1.8s" repeatCount="indefinite"/></circle>\n')

    def node(nx, ny, w, text, color="ink2", accent=False):
        stroke = t["accent"] if accent else t["line"]
        return (f'<rect x="{nx}" y="{ny}" width="{w}" height="34" rx="8" fill="{t["panel2"]}" stroke="{stroke}"/>\n'
                f'<text x="{nx+w/2}" y="{ny+21.5}" text-anchor="middle" font-family="{MONO}" font-size="12.5" '
                f'fill="{t[color]}">{x(text)}</text>\n')

    cx = px + pw / 2
    rows = [py + 62, py + 124, py + 186]
    s.append(node(cx - 70, rows[0], 140, "client · voice"))
    s.append(node(cx - 95, rows[1], 190, "spring boot services", "ink", accent=True))
    bw, gap = 112, 14
    xs = [cx - bw * 1.5 - gap, cx - bw / 2, cx + bw / 2 + gap]
    for bx, name in zip(xs, ["redis", "pgvector", "llm"]):
        s.append(node(bx, rows[2], bw, name))

    paths = [f"M{cx},{rows[0]+34} L{cx},{rows[1]}"]
    for bx in xs:
        mid = bx + bw / 2
        paths.append(f"M{cx},{rows[1]+34} C{cx},{rows[1]+52} {mid},{rows[2]-18} {mid},{rows[2]}")
    for i, d in enumerate(paths):
        s.append(f'<path d="{d}" fill="none" stroke="{t["ink4"]}" stroke-width="1.5" stroke-dasharray="4 5">'
                 f'<animate attributeName="stroke-dashoffset" values="18;0" dur="0.9s" repeatCount="indefinite"/></path>\n')
        s.append(f'<circle r="3.5" fill="{t["accent"]}"><animateMotion path="{d}" dur="1.8s" '
                 f'begin="{i*0.35:.2f}s" repeatCount="indefinite"/></circle>\n')
    s.append(f'<text x="{px+18}" y="{py+ph-16}" font-family="{MONO}" font-size="11.5" fill="{t["ink3"]}">'
             f'p95 budgets · retries · idempotency · tracing</text>\n')
    return "".join(s)


def header(t: dict, theme: str) -> str:
    W, H = 1280, 400
    s = [svg_open(W, H, "Sujwal Boppana — I build backend systems that hold up in production"), frame(W, H, t),
         dots(W, H, t, f"dots-{theme}")]
    s.append(f'<rect x="56" y="80" width="40" height="3" rx="1.5" fill="{t["accent"]}"/>\n')
    s.append(label(56, 64, "SUJWAL BOPPANA  ·  HYDERABAD, IN  ·  ENGINEERING & PRODUCT LEAD", t))
    s.append(f'<text x="54" y="132" font-family="{SANS}" font-size="46" font-weight="700" '
             f'letter-spacing="-1" fill="{t["ink"]}">I build backend systems</text>\n')
    s.append(f'<text x="54" y="188" font-family="{SANS}" font-size="46" font-weight="700" letter-spacing="-1" '
             f'fill="{t["ink"]}">that hold up <tspan fill="{t["accent"]}">in production.</tspan></text>\n')
    s.append(typing(t, 56, 244, 19))
    cx = 56
    for c in HEADER_CHIPS:
        part, w = chip(cx, 300, c, t, dot="accent" if c == HEADER_CHIPS[0] else None, size=13)
        s.append(part)
        cx += w + 10
    s.append(flow_panel(t, 800, 48, 432, 304))
    s.append("</svg>\n")
    return "".join(s)


# -------------------------------------------------------------------- stack


def stack(t: dict, theme: str) -> str:
    W = 1280
    row_h, top = 50, 64
    H = top + row_h * len(STACK) + 26
    s = [svg_open(W, H, "Tech stack"), frame(W, H, t)]
    s.append(label(40, 40, "§ STACK  ·  WHAT I SHIP WITH", t))
    for i, (cat, color, items) in enumerate(STACK):
        y = top + i * row_h
        s.append(f'<text x="40" y="{y+20}" font-family="{MONO}" font-size="12.5" letter-spacing="1.2" '
                 f'fill="{t["ink3"]}">{x(cat.upper())}</text>\n')
        cx = 200
        for item in items:
            part, w = chip(cx, y, item, t, dot=color, size=13)
            s.append(part)
            cx += w + 10
        if i < len(STACK) - 1:
            s.append(f'<line x1="40" y1="{y+row_h-8}" x2="{W-40}" y2="{y+row_h-8}" stroke="{t["line2"]}"/>\n')
    s.append("</svg>\n")
    return "".join(s)


# ----------------------------------------------------------------- projects


def project(t: dict, p: dict) -> str:
    W, H = 620, 300
    s = [svg_open(W, H, f'{p["title"]}: {" ".join(p["lines"])}'), frame(W, H, t, 16)]
    s.append(label(30, 42, f'{p["num"]}  ·  {p["kind"].upper()}', t, 11.5))
    s.append(f'<circle cx="{W-42}" cy="38" r="16" fill="{t["panel2"]}" stroke="{t["line"]}"/>\n'
             f'<path d="M{W-48},44 L{W-36},32 M{W-45},32 L{W-36},32 L{W-36},41" fill="none" '
             f'stroke="{t["accent"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>\n')
    s.append(f'<text x="28" y="92" font-family="{SANS}" font-size="30" font-weight="700" letter-spacing="-0.6" '
             f'fill="{t["ink"]}">{x(p["title"])}</text>\n')
    for i, line in enumerate(p["lines"]):
        s.append(f'<text x="30" y="{130+i*25}" font-family="{SANS}" font-size="16.5" '
                 f'fill="{t["ink2"]}">{x(line)}</text>\n')
    cx = 30
    for tag in p["tags"]:
        part, w = chip(cx, 216, tag, t, size=12)
        s.append(part)
        cx += w + 8
    s.append(f'<line x1="30" y1="260" x2="{W-30}" y2="260" stroke="{t["line2"]}"/>\n')
    s.append(f'<text x="30" y="282" font-family="{MONO}" font-size="12" fill="{t["ink3"]}">'
             f'<tspan fill="{t["green"]}">●</tspan>  {x(p["meta"])}</text>\n')
    s.append("</svg>\n")
    return "".join(s)


# ------------------------------------------------------------------ socials


def social(t: dict, kind: str, name: str, handle: str) -> str:
    size = 13
    w = int(mono_w(name.upper(), 12) * 1.15 + mono_w(handle, size) + 104)
    H = 44
    s = [svg_open(w, H, f"{name}: {handle}"),
         f'<rect x="0.5" y="0.5" width="{w-1}" height="{H-1}" rx="10" fill="{t["panel"]}" stroke="{t["line"]}"/>\n']
    ic = t["accent"]
    if kind == "linkedin":
        s.append(f'<rect x="14" y="13" width="18" height="18" rx="4" fill="{ic}"/>'
                 f'<text x="23" y="27" text-anchor="middle" font-family="{SANS}" font-weight="700" font-size="12" '
                 f'fill="{t["bg"]}">in</text>\n')
    elif kind == "portfolio":
        s.append(f'<circle cx="23" cy="22" r="8.5" fill="none" stroke="{ic}" stroke-width="1.8"/>'
                 f'<ellipse cx="23" cy="22" rx="3.6" ry="8.5" fill="none" stroke="{ic}" stroke-width="1.4"/>'
                 f'<line x1="14.5" y1="22" x2="31.5" y2="22" stroke="{ic}" stroke-width="1.4"/>\n')
    else:
        s.append(f'<rect x="14" y="15" width="18" height="14" rx="2.5" fill="none" stroke="{ic}" stroke-width="1.8"/>'
                 f'<path d="M15,16.5 L23,23 L31,16.5" fill="none" stroke="{ic}" stroke-width="1.8" '
                 f'stroke-linejoin="round"/>\n')
    nx = 44
    s.append(f'<text x="{nx}" y="27" font-family="{MONO}" font-size="12" letter-spacing="1.4" '
             f'fill="{t["ink3"]}">{x(name.upper())}</text>\n')
    hx = nx + mono_w(name.upper(), 12) * 1.15 + 14
    s.append(f'<text x="{hx:.1f}" y="27.5" font-family="{MONO}" font-size="{size}" fill="{t["ink"]}">'
             f'{x(handle)}</text>\n')
    s.append(f'<text x="{w-16}" y="27.5" text-anchor="end" font-family="{MONO}" font-size="13" '
             f'fill="{t["accent"]}">↗</text>\n</svg>\n')
    return "".join(s)


# --------------------------------------------------------------------- main


def main() -> None:
    OUT.mkdir(exist_ok=True)
    written = []
    for theme, t in THEMES.items():
        files = {f"header-{theme}.svg": header(t, theme), f"stack-{theme}.svg": stack(t, theme)}
        for p in PROJECTS:
            files[f"project-{p['slug']}-{theme}.svg"] = project(t, p)
        for kind, name, handle in SOCIALS:
            files[f"social-{kind}-{theme}.svg"] = social(t, kind, name, handle)
        for name, body in files.items():
            (OUT / name).write_text(body, encoding="utf-8")
            written.append(name)
    print(f"wrote {len(written)} files to {OUT}")


if __name__ == "__main__":
    main()
