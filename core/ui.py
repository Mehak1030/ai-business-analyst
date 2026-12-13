"""
UI helpers: the dashboard's look and feel.
Dark "glass" theme, line icons (no emojis), animations and 3D visuals.
"""

import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st
import streamlit.components.v1 as components

# ---------- colour palette (names kept so the rest of the app keeps working) ----------
COLORS = {
    "lavender": "#8B7CF6",
    "pink": "#F472B6",
    "sky": "#22D3EE",
    "mint": "#34D399",
    "peach": "#FB923C",
    "butter": "#FBBF24",
    "ink": "#ECEAF8",
    "muted": "#9A97B8",
    "bg": "#07070F",
}
CHART_COLORS = [COLORS[c] for c in ["lavender", "sky", "pink", "mint", "peach", "butter"]]
GRADIENTS = {
    "lavender": "linear-gradient(135deg,#8B7CF6,#6366F1)",
    "pink": "linear-gradient(135deg,#F472B6,#DB2777)",
    "sky": "linear-gradient(135deg,#22D3EE,#3B82F6)",
    "mint": "linear-gradient(135deg,#34D399,#059669)",
    "peach": "linear-gradient(135deg,#FB923C,#EA580C)",
    "butter": "linear-gradient(135deg,#FBBF24,#D97706)",
}

# ---------- line icons (Lucide style, drawn as SVG) ----------
ICONS = {
    "wallet": '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
    "receipt": '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/><path d="M12 17.5v-11"/>',
    "cart": '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"/>',
    "trending": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "trending_down": '<polyline points="22 17 13.5 8.5 8.5 13.5 2 7"/><polyline points="16 17 22 17 22 11"/>',
    "sparkles": '<path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2Z"/><path d="M19 3v4M17 5h4"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "package": '<path d="m7.5 4.27 9 5.15"/><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "pie": '<path d="M21.21 15.89A10 10 0 1 1 8 2.83"/><path d="M22 12A10 10 0 0 0 12 2v10z"/>',
    "bot": '<path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2M20 14h2M15 13v2M9 13v2"/>',
    "camera": '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/>',
    "rocket": '<path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z"/><path d="m12 15-3-3a22 22 0 0 1 2-3.950A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"/><path d="M9 12H4s.55-3.03 2-4c1.62-1.08 5 0 5 0"/><path d="M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
    "check": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "x": '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6M9 9l6 6"/>',
    "bulb": '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6M10 22h4"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "percent": '<line x1="19" x2="5" y1="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
    "scale": '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10M12 3v18M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
    "lifebuoy": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="4"/><path d="m4.93 4.93 4.24 4.24M14.83 9.17l4.24-4.24M14.83 14.83l4.24 4.24M9.17 14.83l-4.24 4.24"/>',
    "file": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M16 13H8M16 17H8M10 9H8"/>',
    "wand": '<path d="m21.64 3.64-1.28-1.28a1.21 1.21 0 0 0-1.72 0L2.36 18.64a1.21 1.21 0 0 0 0 1.72l1.28 1.28a1.2 1.2 0 0 0 1.72 0L21.64 5.36a1.2 1.2 0 0 0 0-1.72"/><path d="m14 7 3 3M5 6v4M19 14v4M10 2v2M7 8H3M21 16h-4M11 3H9"/>',
    "compass": '<circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-2.12 6.36-6.36 2.12 2.12-6.36z"/>',
    "star": '<path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01z"/>',
    "flame": '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.07-2.14-.22-4.05 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.15.43-2.29 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
    "upload": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>',
    "layers": '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "coins": '<circle cx="8" cy="8" r="6"/><path d="M18.09 10.37A6 6 0 1 1 10.34 18"/><path d="M7 6h1v4"/>',
    "map": '<path d="M14.1 6.3 9 4 3 6.5v13.5l6-2.5 6 2.5 6-2.5V4z"/><path d="M9 4v13.5M15 6.5V20"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
}


def icon(name, size=20):
    """Returns an inline SVG icon. Unknown names fall back to a small dot."""
    body = ICONS.get(name, '<circle cx="12" cy="12" r="4"/>')
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')


# ---------- chart style (applies to every Plotly chart) ----------
pio.templates["glass"] = go.layout.Template(
    layout=go.Layout(
        font=dict(family="Inter, sans-serif", color="#CFCBE6", size=13),
        title=dict(font=dict(family="Space Grotesk, Inter, sans-serif", size=17, color="#F3F1FF"), x=0.02),
        colorway=CHART_COLORS,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(gridcolor="rgba(255,255,255,0.06)", zeroline=False, linecolor="rgba(255,255,255,0.1)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.06)", zeroline=False, linecolor="rgba(255,255,255,0.1)"),
        margin=dict(l=10, r=10, t=56, b=10),
        hoverlabel=dict(bgcolor="#1A1830", bordercolor="#8B7CF6", font=dict(family="Inter, sans-serif", color="white")),
        legend=dict(orientation="h", y=-0.15),
    )
)
pio.templates.default = "glass"

# ---------- page CSS ----------
CSS = """
<style>
.stApp { background: #07070F; }
.block-container { padding-top: 2rem; max-width: 1320px; position: relative; z-index: 1; }
header[data-testid="stHeader"] { background: transparent; }

/* moving light behind everything */
.stApp::before {
    content: ""; position: fixed; inset: -20%; z-index: 0; pointer-events: none;
    background:
        radial-gradient(40% 35% at 20% 20%, rgba(139,124,246,0.20), transparent 70%),
        radial-gradient(35% 30% at 80% 15%, rgba(34,211,238,0.14), transparent 70%),
        radial-gradient(40% 35% at 70% 85%, rgba(244,114,182,0.12), transparent 70%);
    animation: aurora 22s ease-in-out infinite alternate;
}
@keyframes aurora {
    0%   { transform: translate(0, 0) rotate(0deg); }
    50%  { transform: translate(-4%, 3%) rotate(6deg); }
    100% { transform: translate(3%, -2%) rotate(-4deg); }
}
/* faint grid lines for the "control room" feel */
.stApp::after {
    content: ""; position: fixed; inset: 0; z-index: 0; pointer-events: none;
    background-image: linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px),
                      linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px);
    background-size: 46px 46px;
    mask-image: radial-gradient(ellipse at 50% 0%, black 30%, transparent 75%);
}

/* animations */
@keyframes rise { from { opacity: 0; transform: translateY(18px) scale(.98); } to { opacity: 1; transform: none; } }
@keyframes spin3d { from { transform: rotateX(-24deg) rotateY(0deg); } to { transform: rotateX(-24deg) rotateY(360deg); } }
@keyframes float { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(52,211,153,.6); } 70% { box-shadow: 0 0 0 8px rgba(52,211,153,0); } 100% { box-shadow: 0 0 0 0 rgba(52,211,153,0); } }
@keyframes marquee { from { transform: translateX(0); } to { transform: translateX(-50%); } }

/* sidebar */
.agent-row { display: flex; align-items: center; gap: 10px; padding: 7px 10px; color: #CFCBE6; font-size: .86rem; transition: background .2s; }
.agent-row .ic { display: flex; }
.agent-row .dot { margin-left: auto; width: 7px; height: 7px; border-radius: 50%; background: #34D399; animation: pulse 2s infinite; }
.side-title { font-size: .72rem; text-transform: uppercase; font-weight: 600; margin: 6px 0 4px 2px; }

/* hero banner with a spinning 3D cube */
.hero { position: relative; overflow: hidden; margin-bottom: 14px; animation: rise .7s ease both; }
.hero .eyebrow { text-transform: uppercase; font-weight: 600; display: flex; align-items: center; gap: 8px; }
.hero .chip { display: inline-flex; align-items: center; gap: 6px; padding: 5px 13px; margin: 14px 8px 0 0; }
.scene { position: absolute; right: 60px; top: 50%; width: 92px; height: 92px; margin-top: -46px; perspective: 600px; animation: float 5s ease-in-out infinite; }
.cube { width: 100%; height: 100%; position: relative; transform-style: preserve-3d; animation: spin3d 14s linear infinite; }
.cube div { position: absolute; width: 92px; height: 92px; border: 1.5px solid; }
.cube .f1 { transform: translateZ(46px); } .cube .f2 { transform: rotateY(180deg) translateZ(46px); }
.cube .f3 { transform: rotateY(90deg) translateZ(46px); } .cube .f4 { transform: rotateY(-90deg) translateZ(46px); }
.cube .f5 { transform: rotateX(90deg) translateZ(46px); } .cube .f6 { transform: rotateX(-90deg) translateZ(46px); }
@media (max-width: 900px) { .scene { display: none; } }

/* scrolling ticker of agents under the hero */
.ticker { overflow: hidden; border-top: 1px solid; border-bottom: 1px solid; padding: 9px 0; margin-bottom: 22px;
          mask-image: linear-gradient(90deg, transparent, black 8%, black 92%, transparent); }
.ticker .track { display: flex; width: max-content; animation: marquee 30s linear infinite; }
.ticker span { text-transform: uppercase; padding: 0 22px; white-space: nowrap; }
.ticker span.sep { padding: 0; }

/* cards: animate in, 3D tilt on hover */
.kpi, .finding, .note, .rec, .step {
    animation: rise .6s cubic-bezier(.2,.8,.2,1) both;
    transition: transform .35s cubic-bezier(.2,.8,.2,1), box-shadow .35s, border-color .35s;
}
.kpi:hover, .rec:hover, .step:hover { transform: perspective(900px) rotateX(5deg) rotateY(-5deg) translateY(-6px); }
div[data-testid="stColumn"]:nth-child(2) .kpi { animation-delay: .08s; }
div[data-testid="stColumn"]:nth-child(3) .kpi { animation-delay: .16s; }
div[data-testid="stColumn"]:nth-child(4) .kpi { animation-delay: .24s; }

.kpi { padding: 18px 20px; height: 100%; position: relative; overflow: hidden; }
.kpi::after { content: ""; position: absolute; right: -40px; top: -40px; width: 120px; height: 120px; border-radius: 50%;
              background: var(--glow); filter: blur(30px); }
.kpi .icon { width: 42px; height: 42px; display: flex; align-items: center; justify-content: center; color: white; margin-bottom: 12px; }
.kpi .label { font-weight: 500; }
.kpi .sub { font-size: .76rem; }

.section { display: flex; align-items: center; gap: 10px; margin: 20px 0 12px 0; }
.section .ic { width: 30px; height: 30px; display: flex; align-items: center; justify-content: center; }
.section::after { content: ""; flex: 1; height: 1px; }

.finding { border-radius: 4px; padding: 13px 16px; margin-bottom: 10px; font-size: .92rem;
           display: flex; gap: 12px; align-items: flex-start; border-left: 3px solid var(--c) !important; }
.finding .ic { color: var(--c); flex-shrink: 0; margin-top: 1px; display: flex; }
.finding:hover { transform: translateX(4px); }

div[data-testid="stPlotlyChart"] { padding: 10px 8px; animation: rise .7s ease both; }
div[role="tablist"] { gap: 8px; border-bottom: none !important; box-shadow: none !important; }
div[role="tab"][data-testid="stTab"] { padding: 8px 18px; height: auto; transition: all .25s; }
.react-aria-SelectionIndicator { display: none !important; }
.stButton button:hover, .stDownloadButton button:hover { transform: translateY(-2px); }

.pill { display: inline-flex; align-items: center; gap: 6px; padding: 6px 13px; margin: 4px 6px 4px 0; font-weight: 500; }
.note { padding: 10px 15px; margin-bottom: 8px; font-size: .87rem; display: flex; gap: 10px; align-items: flex-start; }
.note .ic { flex-shrink: 0; display: flex; margin-top: 1px; }

.rec { padding: 20px 24px; margin-bottom: 14px; }
.rec .tag { display: inline-block; padding: 4px 12px; font-weight: 600; margin-right: 6px; }
.rec .title { margin: 12px 0 6px 0; }
.rec .action { font-size: .94rem; margin-bottom: 10px; }
.rec .lbl { display: flex; align-items: center; gap: 6px; font-size: .72rem; font-weight: 700; text-transform: uppercase; }
.rec ul { font-size: .87rem; margin: 6px 0 12px 0; }
.rec .boxes { display: flex; gap: 12px; flex-wrap: wrap; }
.rec .box { flex: 1; min-width: 240px; padding: 11px 14px; font-size: .87rem; }

.welcome { text-align: center; padding: 0 20px 30px 20px; }
.welcome p { font-size: 1.05rem; }
.steps { display: flex; gap: 16px; justify-content: center; margin-top: 26px; flex-wrap: wrap; }
.step { padding: 22px; width: 230px; text-align: left; }
.step .n { width: 44px; height: 44px; display: flex; align-items: center; justify-content: center; color: white; margin-bottom: 12px; }
.step span { font-size: .85rem; }
.steps .step:nth-child(2) { animation-delay: .12s; } .steps .step:nth-child(3) { animation-delay: .24s; }
div[data-testid="stChatMessage"] { animation: rise .5s ease both; }
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def _e(text):
    """Escape text so data values can never break the page HTML."""
    return html.escape(str(text))


def brand():
    st.markdown(f'<div class="brand">{icon("layers", 22)} AI BUSINESS ANALYST</div>', unsafe_allow_html=True)


def agents_panel(agents):
    """Sidebar list of agents with a live 'online' dot. agents = [(icon_name, label), ...]"""
    rows = "".join(f'<div class="agent-row"><span class="ic">{icon(i, 16)}</span>{_e(n)}<span class="dot"></span></div>'
                   for i, n in agents)
    st.markdown(f'<div class="side-title">Agents online</div>{rows}', unsafe_allow_html=True)


def hero(title, subtitle, chips=(), eyebrow="Live analysis"):
    chip_html = "".join(f'<span class="chip">{_e(c)}</span>' for c in chips)
    cube = '<div class="scene"><div class="cube">' + "".join(f'<div class="f{i}"></div>' for i in range(1, 7)) + "</div></div>"
    st.markdown(f'<div class="hero"><div class="eyebrow">{_e(eyebrow)}</div><h1>{_e(title)}</h1>'
                f'<p>{_e(subtitle)}</p>{chip_html}{cube}</div>', unsafe_allow_html=True)


def ticker(items):
    words = "".join(f'<span>{_e(w)}</span><span class="sep">&#10022;</span>' for w in items)
    st.markdown(f'<div class="ticker"><div class="track">{words}{words}</div></div>', unsafe_allow_html=True)


def kpi(column, icon_name, label, value, sub="", tint="lavender"):
    column.markdown(
        f'<div class="kpi" style="--glow:{COLORS[tint]}"><div class="icon" style="background:{GRADIENTS[tint]}">'
        f'{icon(icon_name, 21)}</div><div class="label">{_e(label)}</div><div class="value">{_e(value)}</div>'
        f'<div class="sub">{_e(sub)}</div></div>',
        unsafe_allow_html=True)


def section(title, icon_name="chart"):
    st.markdown(f'<div class="section"><span class="ic">{icon(icon_name, 16)}</span>{_e(title)}</div>',
                unsafe_allow_html=True)


def finding(text, color="lavender", icon_name="bulb"):
    st.markdown(f'<div class="finding" style="--c:{COLORS[color]}"><span class="ic">{icon(icon_name, 18)}</span>'
                f'<span>{_e(text)}</span></div>', unsafe_allow_html=True)


def pills(items, kind="ok"):
    sign = icon("check" if kind == "ok" else "x", 14)
    st.markdown("".join(f'<span class="pill {kind}">{sign}{_e(i)}</span>' for i in items), unsafe_allow_html=True)


def note(text, icon_name="list"):
    st.markdown(f'<div class="note"><span class="ic">{icon(icon_name, 16)}</span><span>{_e(text)}</span></div>',
                unsafe_allow_html=True)


def globe(height=380):
    """Placeholder: the real 3D globe is drawn by core/fonts.py."""
    st.write("")


def bar3d(df, x, y, z, title):
    """A rotatable 3D bar chart: one block per (x, y) pair, height = z."""
    xs, ys = list(df[x].astype(str).unique()), list(df[y].astype(str).unique())
    fig = go.Figure()
    for i, xv in enumerate(xs):
        color = CHART_COLORS[i % len(CHART_COLORS)]
        vx, vy, vz, I, J, K, text = [], [], [], [], [], [], []
        part = df[df[x].astype(str) == xv]
        for _, row in part.iterrows():
            j = ys.index(str(row[y]))
            h = float(row[z])
            base = len(vx)
            for dx, dy, dz in [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]:
                vx.append(i + 0.15 + dx * 0.7)
                vy.append(j + 0.15 + dy * 0.7)
                vz.append(dz * h)
                text.append(f"{xv} · {row[y]}<br>{z}: {h:,.0f}")
            for a, b, cc in [(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
                             (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]:
                I.append(base + a)
                J.append(base + b)
                K.append(base + cc)
        fig.add_trace(go.Mesh3d(x=vx, y=vy, z=vz, i=I, j=J, k=K, color=color, opacity=0.92, flatshading=True,
                                name=xv, showlegend=True, hovertext=text, hoverinfo="text",
                                lighting=dict(ambient=0.55, diffuse=0.8, specular=0.4, roughness=0.4)))
    axis = dict(backgroundcolor="rgba(0,0,0,0)", gridcolor="rgba(255,255,255,0.08)", showbackground=True,
                zerolinecolor="rgba(255,255,255,0.1)", color="#CFCBE6")
    fig.update_layout(
        title=title, height=560, margin=dict(l=0, r=0, t=56, b=0), legend=dict(orientation="h", y=0),
        scene=dict(
            xaxis=dict(axis, title="", tickvals=[i + 0.5 for i in range(len(xs))], ticktext=xs),
            yaxis=dict(axis, title="", tickvals=[j + 0.5 for j in range(len(ys))], ticktext=ys),
            zaxis=dict(axis, title=""),
            camera=dict(eye=dict(x=1.6, y=-1.6, z=1.05)), aspectmode="manual", aspectratio=dict(x=1.5, y=1.1, z=0.75)))
    return fig


def welcome():
    """Placeholder: the real welcome screen is drawn by core/fonts.py."""
    st.write("Upload a file in the sidebar to begin.")


def recommendation(rec):
    """A card for one recommendation: priority badge, action, evidence, impact and measure."""
    evidence = "".join(f"<li>{_e(item)}</li>" for item in rec["evidence"])
    st.markdown(
        f'<div class="rec"><span class="tag">{_e(rec["priority"])} priority</span>'
        f'<span class="tag">{_e(rec["area"])}</span>'
        f'<div class="title">{_e(rec["title"])}</div><div class="action">{_e(rec["action"])}</div>'
        f'<div class="lbl">{icon("database", 13)} Evidence from your data</div><ul>{evidence}</ul>'
        '<div class="boxes">'
        f'<div class="box"><div class="lbl">{icon("trending", 13)} Expected impact</div>{_e(rec["expected_impact"])}</div>'
        f'<div class="box"><div class="lbl">{icon("target", 13)} How to measure</div>{_e(rec["how_to_measure"])}</div>'
        '</div></div>',
        unsafe_allow_html=True)