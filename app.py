"""NEURO//SCAN — Streamlit front end for the Scratch vs. Pretrained Transformer comparison.

Run with:  streamlit run app.py
The app only reads saved artifacts. It never trains a model.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # models load from artifacts/ only; never contact the Hugging Face Hub

import streamlit as st

BASE_DIR = Path(__file__).resolve().parent  # all artifact paths are resolved from here (see src/config.py)

st.set_page_config(page_title="NEURO//SCAN", page_icon="🧠", layout="wide", initial_sidebar_state="expanded")

from src import config  # noqa: E402  (must come after set_page_config)
from src.ui import components as ui, theme  # noqa: E402
from src.ui.icons import icon  # noqa: E402
from src.views import architecture, detector, methodology, overview, performance  # noqa: E402

PAGES = {
    "Overview": overview.render,
    "Live Detector": detector.render,
    "Performance Lab": performance.render,
    "Model Architecture": architecture.render,
    "Dataset & Methodology": methodology.render,
}
CRUMBS = {"Overview": "Dashboard", "Live Detector": "Inference", "Performance Lab": "Evaluation",
          "Model Architecture": "Internals", "Dataset & Methodology": "Protocol"}

theme.inject()
st.session_state.setdefault(ui.PAGE_STATE_KEY, "Overview")
if st.session_state[ui.PAGE_STATE_KEY] not in PAGES:  # e.g. a stale value from an older version
    st.session_state[ui.PAGE_STATE_KEY] = "Overview"


def _device() -> str:
    import torch
    return "GPU" if torch.cuda.is_available() else "CPU"


def _sidebar() -> None:
    with st.sidebar:
        ui.html(f"""
        <div class="ns-sbbrand"><div class="logo" aria-hidden="true"></div><div class="nm">{ui.esc(config.APP_NAME)}</div><div class="sub">AI RESEARCH LAB</div></div>""")
        st.radio("Navigate", list(PAGES), key=ui.PAGE_STATE_KEY, label_visibility="collapsed")
        arts = config.ARTIFACTS
        checks = [arts["scratch_checkpoint"].exists and arts["scratch_vocab"].exists, arts["bert_model"].exists, arts["experiment_results"].exists,
                  arts["comparison_results"].exists, arts["test_predictions"].exists, arts["training_history"].exists, arts["splits"].exists]
        ready = all(checks)
        found = sum(checks)
        ui.html(f"""
        <div style="height:max(28px, calc(100vh - 720px))"></div>
        <div class="ns-sbstatus {'' if ready else 'warn'}"><div class="row"><div class="ring"></div><div>
        <b>{'SYSTEM READY' if ready else 'SETUP NEEDED'}</b><small>Local inference</small></div></div>
        <div class="meta">{found} of {len(checks)} artifacts found</div></div>""")


def _topbar(page: str) -> None:
    ui.html(f"""
    <div class="ns-topbar"><div class="ns-crumb"><b>{ui.esc(page)}</b><span>/</span><span>{ui.esc(CRUMBS[page])}</span></div>
    <div class="ns-statuspill"><i></i>{_device()} • Local mode</div></div>""")


def _footer() -> None:
    ui.html(f"""
    <div class="ns-fbar"><span class="it">{icon("database", 20)}SMS Spam Collection • UCI Dataset</span><span class="line"></span>
    <span class="it">NLP course project / 2026<span class="pulse">{icon("activity", 24)}</span></span></div>""")


_sidebar()
page = st.session_state[ui.PAGE_STATE_KEY]
_topbar(page)
PAGES[page]()
_footer()
