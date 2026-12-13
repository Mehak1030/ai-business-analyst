"""
Brand style layer, loaded on top of ui.py: "street / bold" look, in dark AND light mode.

Fonts:   Bebas Neue (tall condensed headings)  +  Permanent Marker (red hand-written accent word)
         Inter (body text, small caps labels)
Colours: dark mode = near-black, cream and red. Light mode = cream paper, black ink and red.

How light/dark works:
  Streamlit's own theme switch (also driven by the sun/moon buttons in the sidebar) sets
  `color-scheme` on the page. Every colour below uses CSS light-dark(light, dark), so the
  whole design flips instantly, with no rerun and nothing lost.
"""

import html

import plotly.io as pio
import streamlit as st
import streamlit.components.v1 as components

from core import ui

_ORIGINAL_BAR3D = ui.bar3d  # kept so the 3D chart can be restyled below

CREAM, RED, RED_DARK, GRAY, MID, SAND = "#F5F3EF", "#E0473A", "#922B21", "#1A1A1A", "#888888", "#C9A27E"

STYLE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Permanent+Marker&family=Inter:wght@400;500;600;700&display=swap');

/* ---------- colour tokens: light-dark(LIGHT, DARK) ---------- */
.stApp {
    --bg:     light-dark(#F5F3EF, #0A0A0A);
    --panel:  light-dark(#FFFFFF, #1A1A1A);
    --panel2: light-dark(#EEEAE3, #111111);
    --panel3: light-dark(#F8F6F2, #141414);
    --side:   light-dark(#ECE8E1, #0E0E0E);
    --line:   light-dark(#DDD8CF, #262626);
    --line2:  light-dark(#C9C3B8, #333333);
    --ink:    light-dark(#0A0A0A, #F5F3EF);
    --text:   light-dark(#2B2B2B, #D8D6D0);
    --mid:    light-dark(#6B6B6B, #888888);
    --faint:  light-dark(#8A857E, #6F6F6F);
    --red:    light-dark(#C0392B, #E0473A);
    --red-dark: #922B21;
    --grid:   light-dark(rgba(0,0,0,0.045), rgba(255,255,255,0.025));
    --bar:    light-dark(#1A1A1A, #F5F3EF);
    --glowbg: light-dark(rgba(192,57,43,0.10), rgba(192,57,43,0.16));
    background: var(--bg) !important;
    transition: background .4s;
}

html, body, [class*="css"], .stMarkdown, p, li, label, input, textarea, button { font-family: 'Inter', sans-serif !important; }
.stApp::before { background: radial-gradient(45% 40% at 50% 0%, var(--glowbg), transparent 70%) !important; }
.stApp::after { background-image: linear-gradient(var(--grid) 1px, transparent 1px), linear-gradient(90deg, var(--grid) 1px, transparent 1px) !important; }
section[data-testid="stSidebar"] { background: var(--side) !important; border-right: 1px solid var(--line) !important; }
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] { background: var(--panel3) !important; border: 1.5px dashed var(--line2) !important; border-radius: 4px !important; }

/* ---------- hero: two fonts, like a street poster ---------- */
.hero { background: radial-gradient(ellipse at 30% 80%, var(--glowbg), transparent 65%), var(--panel2) !important;
        border: 1px solid var(--line) !important; border-radius: 6px !important; box-shadow: none !important; padding: 34px 40px !important; }
.hero .eyebrow { color: var(--red) !important; font-size: .7rem !important; letter-spacing: 5px !important; }
.hero h1 { font-family: 'Bebas Neue', sans-serif !important; font-weight: 400 !important; font-size: 4.6rem !important;
           line-height: .9 !important; letter-spacing: 2px !important; color: var(--ink) !important;
           background: none !important; -webkit-background-clip: initial !important; animation: none !important;
           margin: 10px 0 0 0 !important; padding: 0 !important; }
.hero [data-testid="stHeaderActionElements"], .welcome [data-testid="stHeaderActionElements"] { display: none !important; }
.hero h1 .scratch { display: block; font-family: 'Permanent Marker', cursive; color: var(--red); font-size: 2.7rem;
                    transform: rotate(-2deg); transform-origin: left; line-height: 1.25; letter-spacing: 0; text-transform: lowercase;
                    animation: scrawl .9s .2s cubic-bezier(.2,.8,.2,1) both; }
@keyframes scrawl { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0 0 0 0); } }
.hero p { color: var(--mid) !important; letter-spacing: .4px; max-width: 520px; margin-top: 14px !important; }
.hero .chip { background: transparent !important; border: 1px solid var(--line2) !important; border-radius: 0 !important;
              text-transform: uppercase; letter-spacing: 2px; font-size: .68rem !important; color: var(--text) !important; }
.cube div { border-color: light-dark(rgba(10,10,10,.6), rgba(245,243,239,.7)) !important;
            background: linear-gradient(135deg, rgba(224,71,58,.35), rgba(146,43,33,.15)) !important;
            box-shadow: inset 0 0 22px rgba(224,71,58,.4) !important; }

/* ---------- marquee ticker ---------- */
.ticker { background: var(--panel); border-color: var(--line) !important; }
.ticker span { font-family: 'Bebas Neue', sans-serif !important; font-size: 1.15rem !important; letter-spacing: 4px !important; color: var(--mid) !important; }
.ticker span.sep { color: var(--red) !important; }

/* ---------- cards: flat, sharp, bold ---------- */
.kpi, .finding, .note, .rec, .step { background: var(--panel) !important; border: 1px solid var(--line) !important;
                                     border-radius: 4px !important; backdrop-filter: none !important; }
.kpi:hover, .rec:hover, .step:hover { border-color: var(--red) !important;
    box-shadow: 0 24px 50px light-dark(rgba(0,0,0,.12), rgba(0,0,0,.6)), 0 0 0 1px var(--red), 0 0 40px rgba(224,71,58,.15) !important; }
.kpi::after { opacity: .12 !important; }
.kpi .icon, .step .n { border-radius: 4px !important; box-shadow: none !important; }
.kpi .label { text-transform: uppercase; letter-spacing: 2px; font-size: .68rem !important; color: var(--mid) !important; }
.kpi .value { font-family: 'Bebas Neue', sans-serif !important; font-size: 2.5rem !important; font-weight: 400 !important;
              letter-spacing: 1.5px; line-height: 1.05 !important; color: var(--ink) !important; }
.kpi .sub { color: var(--faint) !important; }

.section { font-family: 'Bebas Neue', sans-serif !important; font-size: 1.9rem !important; font-weight: 400 !important;
           letter-spacing: 1.5px; color: var(--ink) !important; }
.section .ic { background: transparent !important; border: 1px solid var(--red) !important; color: var(--red) !important; border-radius: 4px !important; }
.section::after { background: linear-gradient(90deg, var(--red), transparent) !important; opacity: .5; }

.finding, .note { color: var(--text) !important; }
.note .ic { color: var(--red) !important; }
.pill { border-radius: 0 !important; text-transform: uppercase; letter-spacing: 1.5px; font-size: .68rem !important; }
.pill.ok { background: transparent !important; color: var(--ink) !important; border: 1px solid var(--line2) !important; }
.pill.no { background: rgba(224,71,58,.1) !important; color: var(--red) !important; border: 1px solid rgba(224,71,58,.45) !important; }

.rec .tag { border-radius: 0 !important; text-transform: uppercase; letter-spacing: 2px; font-size: .66rem !important; }
.rec .tag:first-child { background: rgba(224,71,58,.14) !important; color: var(--red) !important; }
.rec .tag + .tag { background: transparent !important; color: var(--text) !important; border: 1px solid var(--line2); }
.rec .title { font-family: 'Bebas Neue', sans-serif !important; font-size: 1.9rem !important; font-weight: 400 !important; letter-spacing: 1px; color: var(--ink) !important; }
.rec .action, .rec ul { color: var(--text) !important; }
.rec .lbl { letter-spacing: 2px !important; color: var(--mid) !important; }
.rec .box { background: var(--panel3) !important; border: 1px solid var(--line) !important; border-radius: 4px !important; color: var(--text) !important; }
.rec .box .lbl { color: var(--red) !important; }

/* ---------- tabs and buttons: like the shop's filter buttons ---------- */
div[role="tab"][data-testid="stTab"] { border-radius: 0 !important; background: transparent !important; border: 1px solid var(--line2) !important; }
div[role="tab"][data-testid="stTab"] p { text-transform: uppercase; letter-spacing: 2px; font-size: .74rem !important; font-weight: 600 !important; color: var(--mid) !important; }
div[role="tab"][data-testid="stTab"]:hover { border-color: var(--red) !important; }
div[role="tab"][aria-selected="true"] { background: var(--red) !important; border-color: var(--red) !important; box-shadow: 0 8px 26px rgba(224,71,58,.3) !important; }
div[role="tab"][aria-selected="true"] p { color: white !important; }
.stButton button, .stDownloadButton button { border-radius: 0 !important; }
.stButton button p, .stDownloadButton button p { text-transform: uppercase; letter-spacing: 2px; font-size: .74rem !important; font-weight: 600 !important; }
.stDownloadButton button p { letter-spacing: 1px !important; font-size: .7rem !important; white-space: nowrap; }
.stButton button:hover, .stDownloadButton button:hover { box-shadow: 0 10px 24px rgba(224,71,58,.25) !important; border-color: var(--red) !important; }
button[kind="primary"] { background: var(--red) !important; color: white !important; }
button[kind="primary"]:hover { background: var(--red-dark) !important; }
div[data-testid="stDataFrame"] { border-radius: 4px !important; border-color: var(--line) !important; }
div[data-testid="stChatMessage"] { border-radius: 4px !important; background: var(--panel2) !important; border-color: var(--line) !important; }

/* ---------- charts: frame + text follow the theme ---------- */
div[data-testid="stPlotlyChart"] { background: var(--panel2) !important; border: 1px solid var(--line) !important; border-radius: 4px !important; }
.js-plotly-plot .gtitle { font-family: 'Bebas Neue', sans-serif !important; font-size: 24px !important; letter-spacing: 1.5px; fill: var(--ink) !important; }
.js-plotly-plot .xtick text, .js-plotly-plot .ytick text, .js-plotly-plot .legendtext,
.js-plotly-plot .g-xtitle text, .js-plotly-plot .g-ytitle text, .js-plotly-plot .bartext,
.js-plotly-plot .slicetext, .js-plotly-plot .annotation-text { fill: var(--text) !important; }
.js-plotly-plot .gridlayer path { stroke: var(--line) !important; }
/* cream bars become black ink in light mode */
.js-plotly-plot path[style*="rgb(245, 243, 239)"] { fill: var(--bar) !important; }
/* hover tooltip: dark box, light text, in both themes */
.js-plotly-plot .hoverlayer .hovertext path { fill: #1A1A1A !important; stroke: #E0473A !important; }
.js-plotly-plot .hoverlayer .hovertext text, .js-plotly-plot .hoverlayer .hovertext tspan { fill: #F5F3EF !important; }

/* ---------- sidebar logo, theme switch and agents ---------- */
.zf-logo { font-family: 'Bebas Neue', sans-serif; font-size: 2.1rem; letter-spacing: 4px; color: var(--ink); line-height: 1; }
.zf-logo span { color: var(--red); }
.zf-tag { color: var(--mid); font-size: .62rem; letter-spacing: 3px; text-transform: uppercase; margin-top: 4px; }
.side-title { letter-spacing: 3px !important; color: var(--mid) !important; }
.agent-row { border-radius: 0 !important; color: var(--text) !important; }
.agent-row:hover { background: rgba(224,71,58,.1) !important; }
.agent-row .ic { color: var(--red) !important; }

/* ---------- welcome ---------- */
.welcome h2 { font-family: 'Bebas Neue', sans-serif !important; font-weight: 400 !important; font-size: 4.4rem !important;
              letter-spacing: 2px; line-height: .9; color: var(--ink) !important; }
.welcome h2 .scratch { display: block; font-family: 'Permanent Marker', cursive; color: var(--red); font-size: 2.5rem;
                       transform: rotate(-2deg); line-height: 1.3; letter-spacing: 0; animation: scrawl .9s .2s both; }
.welcome p, .step span { color: var(--mid) !important; }
.step b { font-family: 'Bebas Neue', sans-serif !important; font-size: 1.5rem; font-weight: 400; letter-spacing: 1.5px; color: var(--ink) !important; }

::selection { background: #C0392B; color: white; }
</style>
"""


def _e(text):
    return html.escape(str(text))


def hero(title, subtitle, chips=(), eyebrow="Live analysis"):
    """Poster-style headline: words in Bebas Neue, the last word scribbled in red marker."""
    words = str(title).split()
    big, scrawl = (" ".join(words[:-1]), words[-1]) if len(words) > 1 else (title, "")
    chip_html = "".join(f'<span class="chip">{_e(c)}</span>' for c in chips)
    cube = '<div class="scene"><div class="cube">' + "".join(f'<div class="f{i}"></div>' for i in range(1, 7)) + "</div></div>"
    st.markdown(
        f'<div class="hero"><div class="eyebrow">{_e(eyebrow)}</div>'
        f'<h1>{_e(big.upper())}<span class="scratch">{_e(scrawl.lower())}.</span></h1>'
        f'<p>{_e(subtitle)}</p>{chip_html}{cube}</div>',
        unsafe_allow_html=True)


def brand():
    st.markdown('<div class="zf-logo">AI<span>.</span>ANALYST</div>'
                '<div class="zf-tag">Multi-agent decision engine</div>', unsafe_allow_html=True)
    theme_switch()


def theme_switch():
    """Sun / moon buttons. They press Streamlit's own Light / Dark switch, so every widget changes too."""
    components.html("""
<style>
body{margin:0;font-family:Inter,Segoe UI,sans-serif}
.sw{display:flex;border:1px solid #8884;width:100%;box-sizing:border-box}
button{flex:1;display:flex;align-items:center;justify-content:center;gap:7px;padding:8px 0;border:0;cursor:pointer;
       background:transparent;color:#888;font:600 11px Inter,Segoe UI,sans-serif;letter-spacing:2px;text-transform:uppercase;transition:all .25s}
button.on{background:#E0473A;color:#fff}
svg{width:15px;height:15px}
</style>
<div class="sw">
 <button id="light"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>Light</button>
 <button id="dark"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>Dark</button>
</div>
<script>
const P = window.parent.document;
function current(){ try { return getComputedStyle(P.querySelector('.stApp')).colorScheme.includes('light') ? 'light' : 'dark'; } catch(e) { return 'dark'; } }
function paint(){ const c = current(); for (const id of ['light','dark']) document.getElementById(id).classList.toggle('on', id === c); }
function press(el){
  for (const t of ['pointerdown','mousedown','pointerup','mouseup']) el.dispatchEvent(new PointerEvent(t, {bubbles: true, cancelable: true, view: window.parent, pointerType: 'mouse', button: 0}));
  el.click();
}
function choose(mode){
  const name = mode === 'light' ? 'Light' : 'Dark';
  const find = () => P.querySelector('[data-testid="stMainMenuItem-theme-' + name + '"]');
  const button = P.querySelector('[data-testid="stMainMenuButton"]');
  if (!find() && button) press(button);
  let tries = 0;
  const wait = setInterval(() => {
    const item = find();
    if (item || ++tries > 30) {
      clearInterval(wait);
      if (item) press(item);
      setTimeout(() => { if (find() && button) press(button); paint(); }, 120);
    }
  }, 30);
}
document.getElementById('light').onclick = () => choose('light');
document.getElementById('dark').onclick = () => choose('dark');
paint(); setInterval(paint, 800);
</script>""", height=40)


def globe(height=380):
    """3D globe in the brand colours; it re-reads light/dark every frame."""
    components.html("""
<canvas id="g"></canvas>
<style>html,body{margin:0;background:transparent;overflow:hidden}canvas{display:block;width:100%;cursor:grab}</style>
<script>
const c=document.getElementById('g'),x=c.getContext('2d');let W,H,R,dpr=Math.min(devicePixelRatio||1,2);
function size(){W=c.clientWidth;H=""" + str(height) + """;c.style.height=H+'px';c.width=W*dpr;c.height=H*dpr;x.setTransform(dpr,0,0,dpr,0,0);R=Math.min(W,H)*0.36}
size();addEventListener('resize',size);
function light(){try{return getComputedStyle(window.parent.document.querySelector('.stApp')).colorScheme.includes('light')}catch(e){return false}}
const N=650,pts=[];for(let i=0;i<N;i++){const y=1-2*(i+.5)/N,r=Math.sqrt(1-y*y),t=i*2.39996;pts.push([Math.cos(t)*r,y,Math.sin(t)*r])}
const agents=['SUPERVISOR','DATA EXTRACTION','DATA QUALITY','SALES','PROFIT & STOCK','RECOMMENDATION','REVIEWER','FINANCIAL PLANNING'];
let rot=0,tilt=-0.35,spin=0.0035,drag=null;
c.onmousedown=e=>{drag=[e.clientX,e.clientY,rot,tilt];c.style.cursor='grabbing'};
onmouseup=()=>{drag=null;c.style.cursor='grab'};
onmousemove=e=>{if(drag){rot=drag[2]+(e.clientX-drag[0])*0.008;tilt=Math.max(-1.2,Math.min(1.2,drag[3]+(e.clientY-drag[1])*0.006))}};
function proj(p){let [a,b,d]=p;const cr=Math.cos(rot),sr=Math.sin(rot);[a,d]=[a*cr-d*sr,a*sr+d*cr];const ct=Math.cos(tilt),st=Math.sin(tilt);[b,d]=[b*ct-d*st,b*st+d*ct];const s=2.6/(2.6+d);return [W/2+a*R*s,H/2+b*R*s,d,s]}
function frame(t){x.clearRect(0,0,W,H);if(!drag)rot+=spin;
 const L=light(), ink=L?'10,10,10':'245,243,239';
 const g=x.createRadialGradient(W/2,H/2,R*.2,W/2,H/2,R*1.5);g.addColorStop(0,'rgba(192,57,43,'+(L?0.12:0.22)+')');g.addColorStop(1,'rgba(192,57,43,0)');x.fillStyle=g;x.fillRect(0,0,W,H);
 for(const p of pts){const [px,py,d,s]=proj(p);const front=d<0;x.fillStyle=front?(p[1]>0.2?'rgba(224,71,58,0.95)':'rgba('+ink+',0.85)'):'rgba('+ink+','+(L?0.12:0.13)+')';x.beginPath();x.arc(px,py,(front?1.7:1.1)*s,0,6.283);x.fill()}
 const nodes=agents.map((n,i)=>{const ang=i/agents.length*6.283+t*0.00025;const p=[Math.cos(ang)*1.45,Math.sin(ang*2)*0.18,Math.sin(ang)*1.45];return [n,...proj(p)]});
 const ctr=proj([0,0,0]);
 for(const [n,px,py,d,s] of nodes){x.strokeStyle=`rgba(224,71,58,${d<0?0.45:0.12})`;x.lineWidth=1;x.beginPath();x.moveTo(ctr[0],ctr[1]);x.lineTo(px,py);x.stroke()}
 nodes.sort((a,b)=>b[3]-a[3]);
 for(const [n,px,py,d,s] of nodes){const front=d<0;x.shadowColor='#E0473A';x.shadowBlur=front?18:4;x.fillStyle=front?'#E0473A':'rgba(224,71,58,0.4)';x.beginPath();x.arc(px,py,5*s,0,6.283);x.fill();x.shadowBlur=0;
  x.font=`${Math.round(17*s)}px "Bebas Neue",Inter,sans-serif`;x.fillStyle='rgba('+ink+','+(front?0.95:0.3)+')';x.textAlign='center';x.fillText(n,px,py-12*s)}
 requestAnimationFrame(frame)}
document.fonts&&document.fonts.load('17px "Bebas Neue"');
requestAnimationFrame(frame);
</script>
<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&display=swap" rel="stylesheet">""", height=height + 6)


def bar3d(df, x, y, z, title):
    """Same 3D chart as ui.bar3d, with axis text that is readable in light and dark mode."""
    fig = _ORIGINAL_BAR3D(df, x, y, z, title)
    grid = "rgba(128,128,128,0.25)"
    fig.update_scenes(xaxis_color=MID, yaxis_color=MID, zaxis_color=MID,
                      xaxis_gridcolor=grid, yaxis_gridcolor=grid, zaxis_gridcolor=grid)
    return fig


def welcome():
    globe(400)
    steps = [("upload", "1. Upload", "A CSV / Excel file, or photos of your khata"),
             ("wand", "2. Clean", "The Data Quality Agent fixes and checks everything"),
             ("sparkles", "3. Decide", "Agents find what works, what doesn't, and what to do")]
    cards = "".join(f'<div class="step"><div class="n" style="background:{RED}">{ui.icon(i, 22)}</div>'
                    f'<b>{t}</b><br><span>{d}</span></div>' for i, t, d in steps)
    st.markdown(
        '<div class="welcome"><h2>YOUR AI BUSINESS<span class="scratch">analyst.</span></h2>'
        '<p>Eight AI agents that clean, analyse, verify and advise. Zero guesswork.</p>'
        f'<div class="steps">{cards}</div></div>',
        unsafe_allow_html=True)


def apply_fonts():
    # 1. colours used by cards and charts (cream bars turn black in light mode via CSS)
    ui.COLORS.update(lavender=RED, pink="#C0392B", sky=SAND, mint=CREAM, peach=RED_DARK, butter=MID,
                     ink=CREAM, muted=MID, bg="#0A0A0A")
    ui.GRADIENTS.update({"lavender": RED, "pink": RED_DARK, "sky": "#3A3A3A", "mint": "#3A3A3A",
                         "peach": RED_DARK, "butter": "#3A3A3A"})
    ui.CHART_COLORS[:] = [RED, CREAM, SAND, RED_DARK, MID, "#5A5A5A"]

    # 2. chart style (text colours are also set by CSS so they follow the theme)
    layout = pio.templates["glass"].layout
    layout.colorway = ui.CHART_COLORS
    layout.font.family = "Inter, sans-serif"
    layout.font.color = MID
    layout.title.font.family = "Bebas Neue, Inter, sans-serif"
    layout.title.font.size = 22
    layout.hoverlabel.bgcolor = GRAY
    layout.hoverlabel.bordercolor = RED
    layout.hoverlabel.font.color = CREAM

    # 3. page CSS and the poster-style pieces
    st.markdown(STYLE_CSS, unsafe_allow_html=True)
    ui.hero, ui.brand, ui.globe, ui.welcome, ui.bar3d = hero, brand, globe, welcome, bar3d
