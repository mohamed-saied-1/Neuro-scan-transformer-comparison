"""Global CSS (glass cards, ambient background, animations) and the Plotly look."""
from __future__ import annotations

from urllib.parse import quote

import plotly.graph_objects as go
import streamlit as st

from .. import config
from . import icons

# One external request, fonts only. Set to False to stay fully offline (system fonts are used).
USE_WEB_FONTS = True
FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&"
    "family=JetBrains+Mono:wght@400;500&display=swap');"
)

# Sidebar navigation icons are drawn as CSS masks from the shared icon library (no extra dependencies).
NAV_ICONS = [icons.path_markup(n) for n in ("home", "activity", "bars", "box", "database")]


def _nav_icon_css() -> str:
    rules = []
    for i, body in enumerate(NAV_ICONS, start=1):
        svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
               f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{body}</svg>")
        url = f'url("data:image/svg+xml,{quote(svg)}")'
        for sel in (f'[data-testid="stSidebar"] div[role="radiogroup"] > label:nth-of-type({i})::before',
                    f'[data-testid="stSidebar"] div[role="radiogroup"] > div:nth-child({i}) [data-testid="stRadioOption"]::before'):
            rules.append(f"{sel}{{-webkit-mask-image:{url};mask-image:{url};}}")
    return "\n".join(rules)


CSS = """
:root{
 --bg-primary:#070E22;--bg-secondary:#0A1530;--bg-card:#0D1B3A;--bg-elevated:#12244A;
 --cyan:#00D4FF;--violet:#8B5CF6;--blue:#477BFF;
 --success:#22C55E;--warning:#F59E0B;--danger:#F43F5E;
 --text-primary:#F4F7FF;--text-secondary:#9FB0D0;--line:rgba(71,123,255,.2);
 --font-ui:'Inter',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
 --font-head:'Inter',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
 --font-mono:'JetBrains Mono',ui-monospace,'Cascadia Mono',Consolas,monospace;
}
html,body,[data-testid="stApp"],[data-testid="stAppViewContainer"]{background:var(--bg-primary);color:var(--text-primary);font-family:var(--font-ui);}
[data-testid="stApp"]{isolation:isolate;}
/* Ambient light: two slow-drifting radial gradients behind everything. Decorative only. */
[data-testid="stApp"]::before{content:"";position:fixed;inset:-25%;z-index:-1;pointer-events:none;
 background:radial-gradient(38% 38% at 18% 20%,rgba(0,212,255,.11),transparent 62%),
 radial-gradient(34% 34% at 82% 12%,rgba(139,92,246,.13),transparent 62%),
 radial-gradient(40% 40% at 70% 85%,rgba(71,123,255,.09),transparent 62%);
 animation:ns-drift 34s ease-in-out infinite alternate;}
@keyframes ns-drift{from{transform:translate3d(-2%,-1%,0) scale(1)}to{transform:translate3d(3%,2%,0) scale(1.08)}}
/* Streamlit chrome */
#MainMenu,footer,[data-testid="stDecoration"],[data-testid="stToolbar"],.stDeployButton{display:none!important;visibility:hidden;}
[data-testid="stHeader"]{background:transparent;}
[data-testid="stMainBlockContainer"],.block-container{max-width:1560px;padding:1.6rem 2.2rem 2.4rem;}
@media (max-width:760px){[data-testid="stMainBlockContainer"],.block-container{padding:1.4rem 1rem 2.4rem;}}
h1,h2,h3,h4{font-family:var(--font-head);letter-spacing:-.01em;color:var(--text-primary);}
p,li,label,span{font-family:var(--font-ui);}
a{color:var(--cyan);text-decoration:none;}a:hover{text-decoration:underline;}
:focus-visible{outline:2px solid var(--cyan);outline-offset:2px;}
::selection{background:rgba(0,212,255,.28);}
/* Sidebar */
[data-testid="stSidebar"]{width:276px!important;min-width:276px!important;max-width:276px;background:linear-gradient(180deg,#07122A 0%,#050C20 100%);border-right:1px solid var(--line);}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding-top:1.2rem;}
[data-testid="stSidebar"] div[role="radiogroup"]{gap:.25rem;}
[data-testid="stSidebar"] div[role="radiogroup"] > label{padding:.62rem .8rem;border-radius:12px;border:1px solid transparent;
 cursor:pointer;transition:background .2s ease,border-color .2s ease,color .2s ease;color:var(--text-secondary);align-items:center;gap:.7rem;width:100%;}
[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child{display:none;}
[data-testid="stSidebar"] div[role="radiogroup"] > label::before{content:"";flex:0 0 18px;width:18px;height:18px;background:currentColor;
 -webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;-webkit-mask-position:center;mask-position:center;-webkit-mask-size:contain;mask-size:contain;}
[data-testid="stSidebar"] div[role="radiogroup"] > label:hover{background:rgba(148,163,184,.08);color:var(--text-primary);}
[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked){background:linear-gradient(90deg,rgba(0,212,255,.14),rgba(139,92,246,.10));
 border-color:rgba(0,212,255,.35);color:var(--text-primary);box-shadow:inset 3px 0 0 var(--cyan);}
[data-testid="stSidebar"] div[role="radiogroup"] > label p{font-size:.95rem;font-weight:500;}
/* Buttons */
.stButton > button,[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-primary"]{border-radius:12px;font-family:var(--font-ui);font-weight:600;
 transition:transform .18s ease,box-shadow .2s ease,border-color .2s ease,background .2s ease;}
.stButton > button[kind="secondary"],[data-testid="stBaseButton-secondary"]{background:rgba(16,32,66,.7);border:1px solid var(--line);color:var(--text-primary);}
.stButton > button[kind="secondary"]:hover,[data-testid="stBaseButton-secondary"]:hover{border-color:rgba(0,212,255,.5);background:rgba(16,32,66,.95);transform:translateY(-1px);}
.stButton > button[kind="primary"],[data-testid="stBaseButton-primary"]{background:linear-gradient(120deg,#00B8E6 0%,#477BFF 55%,#8B5CF6 100%);border:0;color:#04101E;box-shadow:0 8px 24px rgba(71,123,255,.28);}
.stButton > button[kind="primary"]:hover,[data-testid="stBaseButton-primary"]:hover{transform:translateY(-1px);box-shadow:0 12px 30px rgba(71,123,255,.42);color:#04101E;}
.stButton > button:active{transform:translateY(0);}
/* Inputs */
[data-testid="stTextArea"] textarea{background:rgba(5,11,26,.7);color:var(--text-primary);border:1px solid var(--line);border-radius:14px;font-size:1.02rem;line-height:1.55;min-height:150px;}
[data-testid="stTextArea"] textarea:focus{border-color:var(--cyan);box-shadow:0 0 0 3px rgba(0,212,255,.16);}
[data-baseweb="select"] > div,[data-baseweb="base-input"]{background:rgba(5,11,26,.7)!important;border-color:var(--line)!important;border-radius:12px!important;}
/* Tabs */
[data-baseweb="tab-list"]{gap:.35rem;border-bottom:1px solid var(--line);}
button[data-baseweb="tab"]{font-family:var(--font-ui);font-weight:500;color:var(--text-secondary);border-radius:10px 10px 0 0;padding:.6rem 1rem;}
button[data-baseweb="tab"][aria-selected="true"]{color:var(--text-primary);}
[data-baseweb="tab-highlight"]{background:linear-gradient(90deg,var(--cyan),var(--violet));height:2px;}
/* Bordered containers act as glass panels (chart cards, input panel) */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]){border-radius:16px;}
div[data-testid="stVerticalBlockBorderWrapper"]{border-color:var(--line);background:linear-gradient(160deg,rgba(16,32,66,.55),rgba(11,24,52,.55));}
[data-testid="stExpander"]{border:1px solid var(--line);border-radius:14px;background:rgba(11,24,52,.5);}
[data-testid="stSpinner"] p{color:var(--cyan);font-family:var(--font-mono);font-size:.86rem;}
[data-testid="stPlotlyChart"]{border-radius:12px;}
[data-testid="stCaptionContainer"],.stCaption{color:var(--text-secondary);}
/* ---------- NEURO//SCAN components ---------- */
.ns-rise{animation:ns-rise .6s cubic-bezier(.2,.7,.2,1) both;animation-delay:calc(var(--i,0) * 70ms);}
@keyframes ns-rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
.ns-mono{font-family:var(--font-mono);}
.ns-muted{color:var(--text-secondary);}
.ns-card{position:relative;background:linear-gradient(150deg,rgba(16,32,66,.78) 0%,rgba(11,24,52,.74) 60%,rgba(11,24,52,.8) 100%);background-size:160% 160%;background-position:0 0;
 border:1px solid var(--line);border-radius:16px;padding:1.1rem 1.25rem;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
 box-shadow:0 10px 28px rgba(0,0,0,.28);transition:transform .25s ease,border-color .25s ease,box-shadow .25s ease,background-position .6s ease;}
.ns-card:hover{transform:translateY(-2px);border-color:rgba(0,212,255,.38);background-position:100% 100%;box-shadow:0 14px 34px rgba(0,0,0,.34),0 0 26px rgba(0,212,255,.08);}
.ns-card h4{margin:0 0 .35rem;font-size:1.02rem;}
.ns-card p{margin:.2rem 0 0;color:var(--text-secondary);font-size:.92rem;line-height:1.55;}
.ns-grid{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(var(--min,230px),1fr));margin:.4rem 0 1.1rem;}
.ns-grid.two{--min:340px;}.ns-grid.three{--min:260px;}.ns-grid.four{--min:200px;}
.ns-h{margin:1.6rem 0 .25rem;font-family:var(--font-head);font-size:1.35rem;font-weight:600;letter-spacing:-.01em;}
.ns-sub{color:var(--text-secondary);font-size:.95rem;line-height:1.6;max-width:78ch;margin:0 0 .9rem;}
.ns-pagehead{margin:0 0 1.2rem;}.ns-pagehead h2{margin:0;font-size:2rem;font-weight:700;}
.ns-pagehead p{margin:.35rem 0 0;color:var(--text-secondary);max-width:78ch;line-height:1.6;}
/* HUD corner brackets (hero + result cards) */
.ns-brackets::before{content:"";position:absolute;inset:8px;pointer-events:none;border-radius:10px;opacity:.75;
 --b:var(--bracket,var(--cyan));--l:16px;--w:1.5px;
 background:linear-gradient(var(--b),var(--b)) left top/var(--l) var(--w),linear-gradient(var(--b),var(--b)) left top/var(--w) var(--l),
 linear-gradient(var(--b),var(--b)) right top/var(--l) var(--w),linear-gradient(var(--b),var(--b)) right top/var(--w) var(--l),
 linear-gradient(var(--b),var(--b)) left bottom/var(--l) var(--w),linear-gradient(var(--b),var(--b)) left bottom/var(--w) var(--l),
 linear-gradient(var(--b),var(--b)) right bottom/var(--l) var(--w),linear-gradient(var(--b),var(--b)) right bottom/var(--w) var(--l);
 background-repeat:no-repeat;}
.ns-chips{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:1.1rem;}
.ns-pill{display:inline-flex;align-items:center;gap:.4rem;padding:.22rem .65rem;border-radius:999px;font-size:.78rem;font-family:var(--font-mono);
 border:1px solid var(--line);background:rgba(5,11,26,.55);color:var(--text-secondary);white-space:nowrap;}
.ns-pill i{width:7px;height:7px;border-radius:50%;background:currentColor;display:inline-block;}
.ns-pill.ok{color:var(--success);border-color:rgba(34,197,94,.35);background:rgba(34,197,94,.08);}
.ns-pill.warn{color:var(--warning);border-color:rgba(245,158,11,.35);background:rgba(245,158,11,.08);}
.ns-pill.bad{color:var(--danger);border-color:rgba(244,63,94,.38);background:rgba(244,63,94,.08);}
.ns-pill.cyan{color:var(--cyan);border-color:rgba(0,212,255,.35);background:rgba(0,212,255,.07);}
.ns-pill.violet{color:#B79BFF;border-color:rgba(139,92,246,.4);background:rgba(139,92,246,.09);}
/* Flow diagram */
.ns-diagram{position:relative;overflow-x:auto;margin-top:1.4rem;border-top:1px solid var(--line);padding-top:1rem;}
.ns-diagram svg{display:block;width:100%;min-width:720px;height:auto;font-family:var(--font-ui);}
.ns-scanline{position:absolute;left:0;right:0;top:0;height:2px;background:linear-gradient(90deg,transparent,var(--cyan),transparent);opacity:.55;animation:ns-scan 7s linear infinite;pointer-events:none;}
@keyframes ns-scan{from{transform:translateY(0)}to{transform:translateY(260px)}}
.flow{stroke-dasharray:6 8;animation:ns-dash 1.6s linear infinite;}
@keyframes ns-dash{to{stroke-dashoffset:-28}}
/* KPI */
.ns-kpi{padding:1rem 1.1rem;}
.ns-kpi .name{font-size:.86rem;color:var(--text-secondary);margin-bottom:.6rem;font-weight:500;}
.ns-kpi .row{display:grid;grid-template-columns:auto 1fr;gap:.15rem .6rem;align-items:baseline;margin-bottom:.55rem;}
.ns-kpi .who{font-size:.76rem;color:var(--text-secondary);display:flex;align-items:center;gap:.4rem;grid-column:1/3;}
.ns-kpi .dot{width:8px;height:8px;border-radius:50%;display:inline-block;}
.ns-kpi .val{font-family:var(--font-mono);font-size:1.45rem;font-weight:500;letter-spacing:-.02em;}
.ns-kpi .unit{font-family:var(--font-mono);font-size:.78rem;color:var(--text-secondary);margin-left:.25rem;}
.ns-kpi .bar{grid-column:1/3;height:4px;border-radius:4px;background:rgba(148,163,184,.12);overflow:hidden;}
.ns-kpi .bar b{display:block;height:100%;border-radius:4px;transform-origin:left;animation:ns-grow .9s cubic-bezier(.2,.7,.2,1) both;}
@keyframes ns-grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.ns-kpi .note{font-size:.78rem;color:var(--text-secondary);margin-top:.15rem;}
/* Results */
.ns-result{position:relative;border-radius:18px;padding:1.4rem 1.5rem 1.2rem;border:1px solid var(--line);background:linear-gradient(160deg,rgba(16,32,66,.82),rgba(8,17,38,.86));overflow:hidden;}
.ns-result.ham{--bracket:var(--success);border-color:rgba(34,197,94,.4);box-shadow:0 0 0 1px rgba(34,197,94,.08),0 16px 40px rgba(0,0,0,.35),0 0 40px rgba(34,197,94,.07);}
.ns-result.spam{--bracket:var(--danger);border-color:rgba(244,63,94,.45);box-shadow:0 0 0 1px rgba(244,63,94,.08),0 16px 40px rgba(0,0,0,.35),0 0 40px rgba(244,63,94,.08);}
.ns-result.off{--bracket:var(--text-secondary);}
.ns-reveal{animation:ns-reveal .7s cubic-bezier(.2,.7,.2,1) both;animation-delay:calc(var(--i,0) * 140ms);}
@keyframes ns-reveal{from{opacity:0;transform:translateY(14px) scale(.985);filter:blur(4px)}to{opacity:1;transform:none;filter:none}}
.ns-result .head{display:flex;align-items:center;gap:.6rem;flex-wrap:wrap;margin-bottom:1rem;}
.ns-result .head b{font-family:var(--font-head);font-size:1.08rem;}
.ns-result .mdot{width:10px;height:10px;border-radius:3px;display:inline-block;}
.ns-verdict{display:flex;align-items:center;gap:.8rem;}
.ns-verdict svg{width:40px;height:40px;flex:0 0 40px;}
.ns-verdict .lbl{font-family:var(--font-head);font-size:2.6rem;font-weight:700;letter-spacing:-.02em;line-height:1;}
.ham .lbl{color:var(--success);}.spam .lbl{color:var(--danger);}
.ns-conf{margin:.9rem 0 .45rem;display:flex;align-items:baseline;gap:.5rem;flex-wrap:wrap;}
.ns-conf .n{font-family:var(--font-mono);font-size:1.5rem;}
.ns-probbar{display:flex;height:9px;border-radius:6px;overflow:hidden;background:rgba(148,163,184,.12);}
.ns-probbar i{display:block;height:100%;transform-origin:left;animation:ns-grow .9s cubic-bezier(.2,.7,.2,1) both;}
.ns-probbar .h{background:var(--success);}.ns-probbar .s{background:var(--danger);}
.ns-probleg{display:flex;justify-content:space-between;font-family:var(--font-mono);font-size:.78rem;color:var(--text-secondary);margin:.4rem 0 1rem;}
.ns-metarow{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:.7rem;border-top:1px solid var(--line);padding-top:.9rem;}
.ns-metarow .k{font-size:.74rem;color:var(--text-secondary);}
.ns-metarow .v{font-family:var(--font-mono);font-size:1.05rem;margin-top:.1rem;}
.ns-trace{margin-top:.9rem;font-family:var(--font-mono);font-size:.76rem;color:var(--text-secondary);display:flex;gap:.9rem;flex-wrap:wrap;}
.ns-trace span::before{content:"✓ ";color:var(--success);}
.ns-agree{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:1rem;text-align:center;padding:1.3rem 1.2rem;border-radius:18px;border:1px solid var(--line);background:rgba(8,17,38,.7);}
.ns-agree.yes{border-color:rgba(34,197,94,.4);background:linear-gradient(160deg,rgba(34,197,94,.07),rgba(8,17,38,.7));}
.ns-agree.no{border-color:rgba(245,158,11,.5);background:linear-gradient(160deg,rgba(245,158,11,.08),rgba(8,17,38,.7));}
.ns-agree .side small{display:block;color:var(--text-secondary);font-size:.78rem;margin-bottom:.2rem;}
.ns-agree .side b{font-family:var(--font-head);font-size:1.9rem;}
.ns-agree .mid{font-family:var(--font-mono);font-size:2.2rem;color:var(--text-secondary);}
.ns-agree.yes .mid{color:var(--success);}.ns-agree.no .mid{color:var(--warning);}
.ns-agree .verdict{grid-column:1/4;font-family:var(--font-head);font-size:1.05rem;font-weight:600;border-top:1px solid var(--line);padding-top:.8rem;}
@media (max-width:640px){.ns-agree{grid-template-columns:1fr;}.ns-agree .verdict{grid-column:1;}}
.ns-loading{display:flex;align-items:center;gap:1rem;padding:1rem 1.2rem;border:1px solid rgba(0,212,255,.3);border-radius:14px;background:rgba(0,212,255,.05);position:relative;overflow:hidden;}
.ns-loading::after{content:"";position:absolute;inset:0;background:linear-gradient(100deg,transparent 30%,rgba(0,212,255,.14) 50%,transparent 70%);animation:ns-sweep 1.4s linear infinite;}
@keyframes ns-sweep{from{transform:translateX(-100%)}to{transform:translateX(100%)}}
.ns-loading .st{font-family:var(--font-mono);font-size:.82rem;color:var(--text-secondary);}
.ns-loading .st b{color:var(--text-primary);font-weight:500;}
/* Tokens */
.ns-tokens{display:flex;flex-wrap:wrap;gap:.3rem;margin:.4rem 0 .7rem;}
.ns-tok{font-family:var(--font-mono);font-size:.78rem;padding:.12rem .45rem;border-radius:6px;background:rgba(0,212,255,.08);border:1px solid rgba(0,212,255,.22);}
.ns-tok.unk{background:rgba(245,158,11,.1);border-color:rgba(245,158,11,.4);color:var(--warning);}
.ns-tok.v{background:rgba(139,92,246,.1);border-color:rgba(139,92,246,.3);}
/* Table */
.ns-tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:16px;background:rgba(11,24,52,.55);}
table.ns-table{width:100%;border-collapse:collapse;font-size:.92rem;min-width:560px;}
.ns-table th{font-weight:500;text-align:left;color:var(--text-secondary);padding:.8rem 1rem;border-bottom:1px solid var(--line);font-size:.82rem;}
.ns-table td{padding:.7rem 1rem;border-bottom:1px solid rgba(148,163,184,.08);}
.ns-table tr:last-child td{border-bottom:0;}
.ns-table tbody tr:hover{background:rgba(0,212,255,.04);}
.ns-table td.num,.ns-table th.num{text-align:right;font-family:var(--font-mono);}
.ns-table .best{color:var(--text-primary);font-weight:600;}
.ns-table .tie{color:var(--text-secondary);}
.ns-win{display:inline-block;padding:.1rem .5rem;border-radius:999px;font-size:.74rem;font-family:var(--font-mono);}
.ns-win.s{color:var(--cyan);background:rgba(0,212,255,.1);}.ns-win.b{color:#B79BFF;background:rgba(139,92,246,.12);}.ns-win.t{color:var(--text-secondary);background:rgba(148,163,184,.1);}
/* Empty / setup states */
.ns-empty{border:1px dashed rgba(148,163,184,.35);border-radius:18px;padding:1.5rem 1.6rem;background:rgba(8,17,38,.55);}
.ns-empty h4{margin:0 0 .3rem;font-size:1.1rem;}
.ns-empty p{margin:.3rem 0;color:var(--text-secondary);line-height:1.6;}
.ns-empty ul{margin:.6rem 0 0;padding:0;list-style:none;}
.ns-empty li{display:flex;flex-wrap:wrap;gap:.2rem .7rem;padding:.55rem 0;border-top:1px solid var(--line);font-size:.9rem;}
.ns-empty code,.ns-code{font-family:var(--font-mono);font-size:.82rem;background:rgba(5,11,26,.8);border:1px solid var(--line);border-radius:6px;padding:.05rem .4rem;color:var(--cyan);}
.ns-note{border-left:3px solid var(--warning);background:rgba(245,158,11,.07);padding:.7rem 1rem;border-radius:0 12px 12px 0;color:var(--text-secondary);font-size:.9rem;line-height:1.55;margin:.6rem 0 1rem;}
.ns-note.info{border-left-color:var(--cyan);background:rgba(0,212,255,.05);}
/* Timeline */
.ns-timeline{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.9rem;position:relative;margin:.8rem 0 1.2rem;}
.ns-step{position:relative;padding:1rem .95rem;border:1px solid var(--line);border-radius:14px;background:rgba(11,24,52,.6);}
.ns-step .no{font-family:var(--font-mono);font-size:.75rem;color:var(--cyan);}
.ns-step b{display:block;margin:.15rem 0 .3rem;font-family:var(--font-head);}
.ns-step p{margin:0;font-size:.84rem;color:var(--text-secondary);line-height:1.5;}
.ns-step::after{content:"";position:absolute;top:50%;right:-.9rem;width:.9rem;height:1px;background:linear-gradient(90deg,var(--cyan),var(--violet));}
.ns-step:last-child::after{display:none;}
/* Examples list */
.ns-ex{border:1px solid var(--line);border-radius:14px;padding:.8rem 1rem;margin:.55rem 0;background:rgba(11,24,52,.55);}
.ns-ex .t{font-size:.94rem;line-height:1.5;word-break:break-word;}
.ns-ex .m{display:flex;gap:.45rem;flex-wrap:wrap;margin-top:.55rem;}
/* Footer */
.ns-footer{margin-top:2.6rem;padding-top:1.1rem;border-top:1px solid var(--line);color:var(--text-secondary);font-size:.82rem;display:flex;flex-wrap:wrap;gap:.4rem 1.4rem;justify-content:space-between;}
/* ================= v2: reference-matched design ================= */
.ns-i{display:block;flex:0 0 auto;}
/* top bar */
.ns-topbar{display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap;margin:0 0 .6rem;position:relative;z-index:3;}
.ns-crumb{display:flex;align-items:baseline;gap:.55rem;font-size:1.02rem;font-weight:700;letter-spacing:.01em;text-transform:uppercase;}
.ns-crumb b{color:var(--cyan);}.ns-crumb span{color:var(--text-secondary);font-weight:500;}
.ns-statuspill{display:inline-flex;align-items:center;gap:.55rem;padding:.42rem .9rem;border-radius:999px;background:rgba(10,21,48,.88);border:1px solid rgba(71,123,255,.3);font-size:.76rem;font-weight:600;letter-spacing:.04em;text-transform:uppercase;white-space:nowrap;}
.ns-statuspill i{width:11px;height:11px;border-radius:50%;background:var(--success);box-shadow:0 0 10px var(--success);animation:ns-pulse 2.6s ease-in-out infinite;}
.ns-statuspill.warn i{background:var(--warning);box-shadow:0 0 10px var(--warning);}
@keyframes ns-pulse{50%{opacity:.5;transform:scale(.8)}}
/* hero */
.ns-hero2{position:relative;padding:.8rem 0 1.5rem;min-height:200px;}
.ns-hero2-art{position:absolute;right:-1.5rem;top:-3.6rem;width:min(62%,800px);aspect-ratio:1100/520;background:var(--art-hero) center/contain no-repeat;pointer-events:none;animation:ns-float 18s ease-in-out infinite alternate;opacity:.95;}
@keyframes ns-float{from{transform:translateY(-5px)}to{transform:translateY(9px)}}
.ns-h1{position:relative;font-family:var(--font-ui);font-weight:800;font-size:clamp(2rem,4.3vw,3.55rem);letter-spacing:-.035em;line-height:1.08;margin:0;color:#fff;max-width:18em;}
.ns-h1 em{font-style:normal;color:var(--cyan);text-shadow:0 0 30px rgba(0,212,255,.4);}
.ns-hero2 .lede{position:relative;max-width:35ch;margin:.9rem 0 0;font-size:clamp(1rem,1.65vw,1.32rem);color:#B6C4E4;line-height:1.5;}
@media (max-width:900px){.ns-hero2-art{width:80%;opacity:.4;top:-2rem}}
/* KPI row */
.ns-kgrid{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(255px,1fr));margin:.2rem 0 1.1rem;}
.c-cyan{--c:#00D4FF;--cb:rgba(0,212,255,.13)}.c-violet{--c:#8B5CF6;--cb:rgba(139,92,246,.16)}.c-blue{--c:#477BFF;--cb:rgba(71,123,255,.15)}.c-green{--c:#22C55E;--cb:rgba(34,197,94,.13)}
.ns-k{position:relative;display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:.95rem;padding:1rem 1.15rem;border-radius:16px;border:1px solid rgba(71,123,255,.24);
 background:linear-gradient(160deg,rgba(16,32,66,.8),rgba(8,17,38,.8));backdrop-filter:blur(10px);box-shadow:0 10px 28px rgba(0,0,0,.28);transition:transform .25s ease,border-color .25s ease,box-shadow .25s ease;}
.ns-k:hover{transform:translateY(-3px);border-color:rgba(0,212,255,.55);box-shadow:0 16px 36px rgba(0,0,0,.36),0 0 30px rgba(0,212,255,.1);}
.ns-k .ico{width:48px;height:48px;border-radius:14px;display:grid;place-items:center;color:var(--c);background:radial-gradient(circle at 30% 25%,var(--cb),rgba(5,11,26,.2));box-shadow:0 0 18px var(--cb);}
.ns-k .lab{font-size:.74rem;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:#A9B8D8;}
.ns-k .vals{display:flex;gap:1.15rem;margin-top:.3rem;flex-wrap:wrap;}
.ns-k .v b{display:block;font-size:1.5rem;font-weight:700;letter-spacing:-.02em;line-height:1.1;color:#fff;}
.ns-k .v b u{text-decoration:none;font-size:.82rem;font-weight:500;color:var(--text-secondary);margin-left:.2rem;}
.ns-k .v small{display:flex;align-items:center;gap:.35rem;margin-top:.2rem;font-size:.7rem;color:var(--text-secondary);}
.ns-k .v small i{width:7px;height:7px;border-radius:50%;display:inline-block;}
.ns-k .mini{display:flex;align-items:flex-end;gap:5px;height:46px;}
.ns-k .mini i{display:block;width:11px;border-radius:5px 5px 2px 2px;transform-origin:bottom;animation:ns-up .9s cubic-bezier(.2,.7,.2,1) both;}
.ns-k .mini .ms{background:linear-gradient(180deg,#00D4FF,rgba(0,212,255,.12));}
.ns-k .mini .mb{background:linear-gradient(180deg,#8B5CF6,rgba(139,92,246,.12));}
@keyframes ns-up{from{transform:scaleY(0)}to{transform:scaleY(1)}}
/* panels (bordered Streamlit containers) */
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:18px;border-color:rgba(71,123,255,.25);background:linear-gradient(160deg,rgba(14,28,60,.62),rgba(7,15,35,.66));}
.ns-panelhead{display:flex;align-items:center;gap:.7rem;font-weight:700;letter-spacing:.045em;text-transform:uppercase;font-size:1rem;margin:.1rem 0 .8rem;}
.ns-panelhead .ns-i{color:var(--cyan);width:24px;height:24px;}.ns-panelhead .grow{flex:1;}
.ns-legend{display:flex;gap:1.1rem;font-size:.84rem;font-weight:500;text-transform:none;letter-spacing:0;color:#D6E0F5;}
.ns-legend span{display:inline-flex;align-items:center;gap:.4rem;}.ns-legend i{width:11px;height:11px;border-radius:50%;display:inline-block;}
.ns-ready{display:inline-flex;align-items:center;gap:.5rem;padding:.35rem .8rem;border-radius:999px;font-size:.78rem;font-weight:500;text-transform:none;letter-spacing:0;background:rgba(10,21,48,.85);border:1px solid rgba(71,123,255,.28);}
.ns-ready i{width:9px;height:9px;border-radius:50%;background:var(--success);box-shadow:0 0 8px var(--success);}.ns-ready.warn i{background:var(--warning);box-shadow:0 0 8px var(--warning);}
.ns-fieldlabel{font-size:.78rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#C3D0EA;margin:.2rem 0 .45rem;}
/* model rows */
.ns-lc{display:grid;grid-template-columns:44px 1fr;align-items:stretch;}
.ns-lc .gutter{width:44px;height:100%;min-height:150px;display:block;}
.ns-lc .gutter path{fill:none;stroke-width:1.6;vector-effect:non-scaling-stroke;}
.ns-mrows{display:grid;gap:.85rem;min-width:0;}
.ns-mrow{--c:var(--cyan);position:relative;display:grid;grid-template-columns:auto minmax(150px,1.5fr) auto auto auto;align-items:center;gap:.6rem 1.15rem;padding:.95rem 1.2rem 1.5rem;border-radius:16px;overflow:hidden;
 border:1px solid rgba(0,212,255,.38);background:linear-gradient(160deg,rgba(14,30,64,.88),rgba(7,15,35,.88));transition:transform .25s ease,box-shadow .25s ease,border-color .25s ease;}
.ns-mrow.b{--c:var(--violet);border-color:rgba(139,92,246,.5);}
.ns-mrow:hover{transform:translateY(-2px);box-shadow:0 12px 30px rgba(0,0,0,.35),0 0 26px color-mix(in srgb,var(--c) 18%,transparent);}
.ns-mrow::before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--c);box-shadow:0 0 14px var(--c);}
.ns-mrow .ico{color:var(--c);width:46px;height:46px;display:grid;place-items:center;}
.ns-mrow .nm b{display:block;font-size:.93rem;font-weight:700;letter-spacing:.035em;text-transform:uppercase;}
.ns-mtag{display:inline-block;margin-top:.4rem;padding:.16rem .65rem;border-radius:7px;font-size:.66rem;font-weight:700;letter-spacing:.07em;color:#E5F6FF;background:rgba(0,140,190,.5);}
.ns-mrow.b .ns-mtag{background:rgba(112,72,224,.6);}
.ns-badge{min-width:98px;text-align:center;padding:.5rem 1rem;border-radius:12px;font-weight:800;font-size:1.3rem;letter-spacing:.02em;color:#fff;}
.ns-badge.spam{background:linear-gradient(180deg,#BE1D4B,#8E1236);box-shadow:0 0 0 1px rgba(244,63,94,.5),0 0 22px rgba(244,63,94,.28);}
.ns-badge.ham{background:linear-gradient(180deg,#178A49,#106B38);box-shadow:0 0 0 1px rgba(34,197,94,.5),0 0 22px rgba(34,197,94,.22);}
.ns-badge.idle{background:rgba(148,163,184,.08);color:var(--text-secondary);font-size:.95rem;font-weight:600;box-shadow:inset 0 0 0 1px rgba(148,163,184,.25);}
.ns-mstat{padding-left:1.15rem;border-left:1px solid rgba(148,163,184,.22);}
.ns-mstat small{display:block;font-size:.76rem;color:#A9B8D8;}.ns-mstat b{display:block;font-size:1.18rem;font-weight:700;margin-top:.1rem;white-space:nowrap;}
.ns-mrow .bar{position:absolute;left:1.2rem;right:1.2rem;bottom:.6rem;height:6px;border-radius:6px;background:rgba(148,163,184,.12);overflow:hidden;}
.ns-mrow .bar i{display:block;height:100%;border-radius:6px;background:linear-gradient(90deg,var(--c),#477BFF);transform-origin:left;animation:ns-grow 1s cubic-bezier(.2,.7,.2,1) both;}
@media (max-width:1100px){.ns-mrow{grid-template-columns:auto 1fr auto;}.ns-mstat{border-left:0;padding-left:0;}.ns-lc{grid-template-columns:1fr;}.ns-lc .gutter{display:none;}}
/* agreement */
.ns-agr{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.95rem;text-align:center;min-height:190px;padding:.4rem .7rem;border-left:1px solid rgba(148,163,184,.2);}
.ns-agr .icons{display:flex;align-items:center;gap:.45rem;color:var(--success);filter:drop-shadow(0 0 10px rgba(34,197,94,.45));}
.ns-agr .icons .mid{font-family:var(--font-mono);font-size:1.5rem;line-height:1;}
.ns-agr .t{font-weight:800;letter-spacing:.045em;text-transform:uppercase;font-size:.9rem;}
.ns-agr .chip{padding:.7rem 1.1rem;border-radius:12px;border:1px solid rgba(34,197,94,.55);background:linear-gradient(180deg,rgba(23,138,73,.5),rgba(16,90,50,.5));font-weight:600;line-height:1.35;font-size:.92rem;}
.ns-agr.no .icons{color:var(--warning);filter:drop-shadow(0 0 10px rgba(245,158,11,.4));}.ns-agr.no .chip{border-color:rgba(245,158,11,.6);background:linear-gradient(180deg,rgba(150,90,10,.5),rgba(100,60,8,.5));}
.ns-agr.idle .icons{color:var(--text-secondary);filter:none;}.ns-agr.idle .chip{border-color:rgba(148,163,184,.3);background:rgba(148,163,184,.07);color:var(--text-secondary);}
@media (max-width:900px){.ns-agr{border-left:0;border-top:1px solid rgba(148,163,184,.2);padding-top:1rem;}}
/* pipeline */
.ns-pipe{display:flex;align-items:flex-start;justify-content:space-between;gap:.2rem;flex-wrap:wrap;margin:1.4rem 0 .8rem;}
.ns-pnode{display:flex;flex-direction:column;align-items:center;gap:.65rem;flex:1 1 72px;min-width:72px;text-align:center;font-size:.86rem;font-weight:500;color:#E3EBFA;}
.ns-pring{width:64px;height:64px;border-radius:50%;display:grid;place-items:center;color:var(--c);border:1.5px solid transparent;
 background:linear-gradient(#0A1634,#0A1634) padding-box,linear-gradient(135deg,#00D4FF,#8B5CF6) border-box;box-shadow:0 0 18px rgba(0,212,255,.14);transition:transform .25s ease,box-shadow .25s ease;animation:ns-ring 8s ease-in-out infinite;animation-delay:calc(var(--i) * 1.1s);}
.ns-pnode:hover .ns-pring{transform:translateY(-3px) scale(1.05);box-shadow:0 0 28px rgba(0,212,255,.35);}
@keyframes ns-ring{0%,16%,100%{box-shadow:0 0 18px rgba(0,212,255,.14)}8%{box-shadow:0 0 30px rgba(0,212,255,.5)}}
.ns-parrow{flex:0 0 22px;margin-top:1.95rem;color:#7C6CFF;}
.ns-pfacts{margin-top:.6rem;padding-top:.8rem;border-top:1px solid rgba(71,123,255,.18);font-family:var(--font-mono);font-size:.78rem;color:var(--text-secondary);line-height:1.7;}
/* sidebar */
.ns-sbbrand{text-align:center;padding:.1rem 0 1.1rem;border-bottom:1px solid rgba(71,123,255,.22);margin-bottom:1.1rem;}
.ns-sbbrand .logo{width:158px;height:121px;margin:0 auto .55rem;background:var(--art-logo) center/contain no-repeat;filter:drop-shadow(0 0 16px rgba(0,212,255,.28));animation:ns-float 14s ease-in-out infinite alternate;}
.ns-sbbrand .nm{font-size:1.5rem;font-weight:800;letter-spacing:-.01em;color:#fff;line-height:1.1;}
.ns-sbbrand .sub{margin-top:.3rem;font-size:.78rem;letter-spacing:.08em;color:#9FB2D8;}
.ns-sbstatus{position:relative;overflow:hidden;border:1px solid rgba(71,123,255,.28);border-radius:14px;padding:.9rem 1rem 4.2rem;background:rgba(7,15,35,.72);}
.ns-sbstatus::after{content:"";position:absolute;left:-12%;right:-12%;bottom:-6px;height:96px;background:var(--art-wave) center bottom/cover no-repeat;pointer-events:none;}
.ns-sbstatus .row{display:flex;align-items:center;gap:.7rem;position:relative;z-index:1;}
.ns-sbstatus .ring{width:22px;height:22px;border-radius:50%;border:3px solid var(--success);box-shadow:0 0 12px var(--success),inset 0 0 8px rgba(34,197,94,.4);}
.ns-sbstatus.warn .ring{border-color:var(--warning);box-shadow:0 0 12px var(--warning);}
.ns-sbstatus b{display:block;font-size:.85rem;font-weight:800;letter-spacing:.04em;color:var(--success);}.ns-sbstatus.warn b{color:var(--warning);}
.ns-sbstatus small{display:block;font-size:.74rem;letter-spacing:.04em;color:#C3D0EA;text-transform:uppercase;}
.ns-sbstatus .meta{position:relative;z-index:1;margin-top:.6rem;font-family:var(--font-mono);font-size:.7rem;color:var(--text-secondary);}
[data-testid="stSidebar"] div[role="radiogroup"] > label p{color:#D6E0F5;}
[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p{color:#fff;font-weight:600;}
[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked)::before{background:var(--cyan);filter:drop-shadow(0 0 7px rgba(0,212,255,.75));}
[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked){background:linear-gradient(90deg,rgba(0,212,255,.16),rgba(0,212,255,.07));border-color:rgba(0,212,255,.55);box-shadow:0 0 22px rgba(0,212,255,.12);}
[data-testid="stSidebar"] div[role="radiogroup"] > label{padding:.78rem 1rem;color:#9FB2D8;}
/* footer bar */
.ns-fbar{display:flex;align-items:center;gap:1.1rem;margin-top:2.2rem;padding-top:.95rem;border-top:1px solid rgba(71,123,255,.18);font-size:.78rem;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:#B6C4E4;flex-wrap:wrap;}
.ns-fbar .it{display:inline-flex;align-items:center;gap:.6rem;}.ns-fbar .ns-i{color:#8AA6D8;}
.ns-fbar .line{flex:1;min-width:60px;height:1px;background:linear-gradient(90deg,rgba(0,212,255,.65),rgba(139,92,246,.25));position:relative;}
.ns-fbar .line::after{content:"";position:absolute;right:0;top:-3px;border-left:6px solid rgba(139,92,246,.7);border-top:3.5px solid transparent;border-bottom:3.5px solid transparent;}
.ns-fbar .pulse{color:var(--cyan)!important;}
/* inputs on the live panel + primary button with icon */
.ns-livein [data-testid="stTextArea"] textarea{min-height:92px;font-size:.98rem;background:rgba(7,15,35,.85);border-radius:14px;}
.stButton > button[kind="primary"],[data-testid="stBaseButton-primary"]{background:linear-gradient(100deg,#12C8FF 0%,#4F80FF 55%,#8B5CF6 100%);}
.ns-pagehead{position:relative;min-height:84px;}
.ns-pagehead::after{content:"";position:absolute;right:0;top:-1.6rem;width:min(40%,500px);aspect-ratio:1100/520;background:var(--art-hero) center/contain no-repeat;opacity:.5;pointer-events:none;z-index:0;}
.ns-pagehead h2,.ns-pagehead p{position:relative;z-index:1;}.ns-pagehead h2{font-weight:800!important;letter-spacing:-.03em;}
@media (max-width:760px){.ns-pagehead::after{display:none}}

/* nav (Streamlit radio options are wrapped: radiogroup > div > label[data-testid=stRadioOption]) */
[data-testid="stSidebar"] div[role="radiogroup"]{gap:.3rem;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{display:flex;align-items:center;gap:.8rem;width:100%;box-sizing:border-box;margin:0;padding:.78rem 1rem;border-radius:12px;border:1px solid transparent;color:#9FB2D8;cursor:pointer;transition:background .2s ease,border-color .2s ease,color .2s ease,box-shadow .2s ease;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child{display:none;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]::before{content:"";flex:0 0 20px;width:20px;height:20px;background:currentColor;-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;-webkit-mask-position:center;mask-position:center;-webkit-mask-size:contain;mask-size:contain;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] p{color:#D6E0F5;font-size:.96rem;font-weight:500;margin:0;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{background:rgba(148,163,184,.08);color:#fff;}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]{background:linear-gradient(90deg,rgba(0,212,255,.17),rgba(0,212,255,.07));border-color:rgba(0,212,255,.55);box-shadow:0 0 22px rgba(0,212,255,.12);color:var(--cyan);}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p{color:#fff;font-weight:600;}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]::before{filter:drop-shadow(0 0 7px rgba(0,212,255,.75));}
/* hero art: top-right like the reference, fading in from the left so the headline stays readable */
.ns-hero2-art{width:min(42%,560px);right:-.5rem;top:-1.6rem;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 30%);mask-image:linear-gradient(90deg,transparent 0,#000 30%);}
.ns-h1{font-size:clamp(2rem,4vw,3.3rem);}
@media (max-width:900px){.ns-hero2-art{width:80%;opacity:.35;top:-1rem;}}
/* pipeline: six nodes on one row */
.ns-pipe{flex-wrap:nowrap;gap:0;}
.ns-pnode{flex:1 1 0;min-width:0;font-size:.8rem;letter-spacing:-.01em;white-space:nowrap;}
.ns-pring{width:56px;height:56px;}
.ns-parrow{flex:0 0 16px;margin-top:1.6rem;}
@media (max-width:700px){.ns-pipe{flex-wrap:wrap;gap:.8rem}.ns-pnode{flex:1 1 30%}.ns-parrow{display:none}}

[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding-left:1rem;padding-right:1rem;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{padding:.78rem .8rem;gap:.7rem;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] p{font-size:.9rem;white-space:nowrap;}
[data-testid="stTextArea"] textarea{resize:none;}

@media (max-width:640px){[data-testid="stSidebar"]{width:min(276px,86vw)!important;min-width:0!important;}.ns-k{grid-template-columns:auto 1fr;}.ns-k .mini{display:none;}.ns-mrow{grid-template-columns:auto 1fr;}.ns-badge{min-width:0;}.ns-hero2{min-height:0;}}

@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important;}}
"""


def inject() -> None:
    art = "".join(f'--art-{name}:url("{icons.data_uri(f"{file}.webp")}");' for name, file in (("hero", "brain_hero"), ("logo", "brain_logo"), ("wave", "wave"))
                  if icons.data_uri(f"{file}.webp"))
    parts = [FONT_IMPORT if USE_WEB_FONTS else "", f":root{{{art}}}" if art else "", CSS, _nav_icon_css()]
    css = "\n".join(line.strip() for p in parts for line in p.splitlines() if line.strip())
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Plotly
# --------------------------------------------------------------------------- #
GRID = "rgba(120,150,220,.14)"
MODEL_COLORS = {"Scratch Transformer": config.COLOR_SCRATCH, "Fine-tuned BERT-Tiny": config.COLOR_BERT}


def style_fig(fig: go.Figure, title: str, height: int = 340, legend: bool = True) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0.01, xanchor="left", y=0.96, yanchor="top", font=dict(family="Inter, system-ui, sans-serif", size=16, color="#F4F7FF")),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=height,
        font=dict(family="Inter, system-ui, sans-serif", color="#9FB0D0", size=12),
        margin=dict(l=16, r=16, t=(92 if legend else 64) if title else 20, b=16), showlegend=legend, bargap=0.28, bargroupgap=0.08,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#12244A", bordercolor="rgba(0,212,255,.4)", font=dict(family="JetBrains Mono, monospace", color="#F4F7FF", size=12)),
    )
    # automargin: Plotly reserves room for tick labels and axis titles so they never overlap or get clipped
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, automargin=True, title_standoff=12)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, automargin=True, title_standoff=12)
    return fig


def plot(fig: go.Figure, key: str | None = None) -> None:
    from .components import stretch_kwargs
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False}, key=key, **stretch_kwargs(st.plotly_chart))
