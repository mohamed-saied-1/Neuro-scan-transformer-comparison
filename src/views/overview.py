"""Page 1 — Overview (dashboard layout from the design reference; every value comes from the saved artifacts or a live run)."""
from __future__ import annotations

import inspect

import plotly.graph_objects as go
import streamlit as st

from .. import config, data_loader as dl
from ..inference import analyze_message
from ..model_loader import get_bert, get_scratch
from ..ui import components as ui, diagrams
from ..ui.icons import icon
from ..ui.theme import plot, style_fig

DEFAULT_SMS = "WINNER! You have won £1000. Call now to claim your prize!"


def _cols(spec, **kw):
    """st.columns with vertical centering where the installed Streamlit supports it."""
    if "vertical_alignment" in inspect.signature(st.columns).parameters:
        kw["vertical_alignment"] = "center"
    return st.columns(spec, **kw)


# --------------------------------------------------------------------------- #
# KPI row
# --------------------------------------------------------------------------- #
def _kpi(ico: str, color: str, label: str, values: list[tuple[str, str, str, str]], bars: tuple[float, float] | None, i: int) -> str:
    """values: (number, unit, caption, dot colour)."""
    vals = "".join(f'<div class="v"><b>{ui.esc(n)}{f"<u>{ui.esc(u)}</u>" if u else ""}</b><small><i style="background:{c}"></i>{ui.esc(cap)}</small></div>'
                   for n, u, cap, c in values)
    mini = ""
    if bars:
        mini = (f'<div class="mini"><i class="ms" style="height:{max(8, bars[0] * 100):.0f}%"></i>'
                f'<i class="mb" style="height:{max(8, bars[1] * 100):.0f}%"></i></div>')
    return (f'<div class="ns-k c-{color} ns-rise" style="--i:{i}"><div class="ico">{icon(ico, 24)}</div>'
            f'<div><div class="lab">{ui.esc(label)}</div><div class="vals">{vals}</div></div>{mini}</div>')


def _kpis(frame) -> None:
    S, B = config.COLOR_SCRATCH, config.COLOR_BERT
    if frame is None:
        ui.setup_required("Experiment results not found", config.missing(["experiment_results", "comparison_results"]),
                          "The KPI cards are read from the notebook's saved results.")
        return
    s, b = dl.split_pair(frame)
    rel = lambda x, y: (x / max(x, y), y / max(x, y)) if max(x, y) > 0 else (0, 0)
    lat_s, lat_b = float(s["Average Inference Latency (ms/message)"]), float(b["Average Inference Latency (ms/message)"])
    p_s, p_b = int(s["Parameters"]), int(b["Parameters"])
    cards = [
        _kpi("target", "cyan", "Test accuracy", [(f"{s['Accuracy'] * 100:.2f}", "%", "Scratch", S), (f"{b['Accuracy'] * 100:.2f}", "%", "BERT-Tiny", B)], rel(s["Accuracy"], b["Accuracy"]), 0),
        _kpi("star", "violet", "Macro F1", [(f"{s['Macro F1'] * 100:.2f}", "%", "Scratch", S), (f"{b['Macro F1'] * 100:.2f}", "%", "BERT-Tiny", B)], rel(s["Macro F1"], b["Macro F1"]), 1),
        _kpi("zap", "blue", "Inference", [(f"{lat_s:.2f}", " ms", "Scratch", S), (f"{lat_b:.2f}", " ms", "BERT-Tiny", B)], rel(lat_s, lat_b), 2),
        _kpi("box", "violet", "Model pair", [("2", " Transformers", f"{ui.compact(p_s)} vs {ui.compact(p_b)} params", "#94A3B8")], rel(p_s, p_b), 3),
    ]
    ui.html(f'<div class="ns-kgrid">{"".join(cards)}</div>')


# --------------------------------------------------------------------------- #
# Live model comparison
# --------------------------------------------------------------------------- #
GUTTER = ('<svg class="gutter" viewBox="0 0 44 100" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="gg" x1="0" x2="1">'
          '<stop offset="0" stop-color="#00D4FF"/><stop offset="1" stop-color="#8B5CF6"/></linearGradient></defs>'
          '<path d="M0 50 C22 50 22 25 44 25" stroke="url(#gg)"/><path d="M0 50 C22 50 22 75 44 75" stroke="url(#gg)"/></svg>')


def _row(kind: str, pred, reason: str | None, fresh: bool, delay: int) -> str:
    cls = "s" if kind == "scratch" else "b"
    ico = icon("cpu" if kind == "scratch" else "book", 40, 1.6)
    name, tag = (config.SCRATCH_NAME, "from scratch") if kind == "scratch" else (config.BERT_NAME, "fine-tuned")
    reveal = " ns-reveal" if fresh else ""
    head = f'<div class="ico">{ico}</div><div class="nm"><b>{ui.esc(name)}</b><span class="ns-mtag">{ui.esc(tag.upper())}</span></div>'
    if pred is None or pred.error:
        why = ui.esc(reason or (pred.error if pred else "Not run yet"))
        label = "N/A" if (pred is not None or reason) else "READY"
        return (f'<div class="ns-mrow {cls}{reveal}" style="--i:{delay}" title="{why}">{head}<div class="ns-badge idle">{label}</div>'
                f'<div class="ns-mstat"><small>Confidence</small><b>—</b></div><div class="ns-mstat"><small>Latency</small><b>—</b></div><div class="bar"></div></div>')
    spam = pred.label == "spam"
    return (f'<div class="ns-mrow {cls}{reveal}" style="--i:{delay}">{head}<div class="ns-badge {"spam" if spam else "ham"}">{"SPAM" if spam else "HAM"}</div>'
            f'<div class="ns-mstat"><small>Confidence</small><b>{pred.confidence * 100:.1f}%</b></div>'
            f'<div class="ns-mstat"><small>Latency</small><b>{pred.latency_ms:.2f} ms</b></div>'
            f'<div class="bar"><i style="width:{pred.confidence * 100:.1f}%"></i></div></div>')


def _agreement(res: dict | None) -> str:
    s, b = (res or {}).get("scratch"), (res or {}).get("bert")
    ok = lambda p: p is not None and not p.error
    if not res or not (ok(s) and ok(b)):
        txt = "Awaiting a run" if not res else "Needs both models"
        return (f'<div class="ns-agr idle"><div class="icons">{icon("check", 36)}<span class="mid">·</span>{icon("check", 36)}</div>'
                f'<div class="t">Model agreement</div><div class="chip">{txt}</div></div>')
    if s.label == b.label:
        return (f'<div class="ns-agr yes"><div class="icons">{icon("check", 38)}{icon("arrow", 18, 2)}{icon("check", 38)}</div>'
                f'<div class="t">Model agreement</div><div class="chip">Both predict:<br><b>{s.label.upper()}</b></div></div>')
    return (f'<div class="ns-agr no"><div class="icons">{icon("alert", 38)}<span class="mid">≠</span>{icon("alert", 38)}</div>'
            f'<div class="t">Model disagreement</div><div class="chip">Scratch: <b>{s.label.upper()}</b><br>BERT-Tiny: <b>{b.label.upper()}</b></div></div>')


def _run(text: str) -> None:
    if not text.strip():
        st.session_state["ov_notice"] = "Enter a message first."
        return
    st.session_state.pop("ov_notice", None)
    scratch, e1 = get_scratch()
    bert, e2 = get_bert()
    if scratch is None and bert is None:
        st.session_state["ov_notice"] = "Neither model could be loaded. " + " ".join(filter(None, [e1, e2]))
        st.session_state.pop("ov_result", None)
        return
    res = analyze_message(text[: config.MAX_INPUT_CHARS], scratch, bert)
    res.update(fresh=True, errors={"scratch": e1, "bert": e2})
    st.session_state["ov_result"] = res
    st.session_state["det_result"] = {k: v for k, v in res.items() if k != "errors"}  # same result opens on the Live Detector page


def _live_panel() -> None:
    models_found = not config.missing(["scratch_checkpoint", "scratch_vocab"]) or config.ARTIFACTS["bert_model"].exists
    st.session_state.setdefault("ov_msg", DEFAULT_SMS)
    with st.container(border=True):
        pill = f'<span class="ns-ready{"" if models_found else " warn"}"><i></i>{"Ready for inference" if models_found else "Setup required"}</span>'
        ui.html(f'<div class="ns-panelhead">{icon("repeat", 24)}Live model comparison<span class="grow"></span>{pill}</div>')
        c1, c2, c3 = _cols([1.05, 2.45, 0.95])
        with c1:
            ui.html('<div class="ns-livein"><div class="ns-fieldlabel">Input SMS</div></div>')
            st.text_area("Input SMS", key="ov_msg", height=100, max_chars=config.MAX_INPUT_CHARS, label_visibility="collapsed")
            kw = {"icon": ":material/play_arrow:"} if "icon" in inspect.signature(st.button).parameters else {}
            run = st.button("Run both models", type="primary", key="ov_run", **kw, **ui.stretch_kwargs(st.button))
        if run:
            _run(st.session_state.get("ov_msg", ""))
        res = st.session_state.get("ov_result")
        fresh = bool(res and res.pop("fresh", False))
        errs = (res or {}).get("errors", {})
        with c2:
            ui.html(f'<div class="ns-lc">{GUTTER}<div class="ns-mrows">'
                    f'{_row("scratch", (res or {}).get("scratch"), errs.get("scratch"), fresh, 0)}'
                    f'{_row("bert", (res or {}).get("bert"), errs.get("bert"), fresh, 1)}</div></div>')
        with c3:
            ui.html(_agreement(res))
        if res:
            res["fresh"] = False
        if st.session_state.get("ov_notice"):
            ui.note(ui.esc(st.session_state["ov_notice"]))
        elif res and res["text"] != st.session_state.get("ov_msg", "")[: config.MAX_INPUT_CHARS]:
            st.caption("The results above belong to the previous message. Run again to update them.")
        elif res:
            st.caption("Measured now on this machine: softmax confidence and per-request latency (tokenization included).")
        else:
            st.caption("Nothing has been run yet. Press the button to send this message to both models.")
        b1, b2, _ = st.columns([1, 1, 3])
        with b1:
            ui.go_button("Open full detector", "Live Detector", "ov_go_detect")


# --------------------------------------------------------------------------- #
# Performance chart + pipeline
# --------------------------------------------------------------------------- #
def _perf_panel(frame) -> None:
    with st.container(border=True):
        legend = (f'<span class="ns-legend"><span><i style="background:{config.COLOR_SCRATCH}"></i>Scratch</span>'
                  f'<span><i style="background:{config.COLOR_BERT}"></i>BERT-Tiny</span></span>')
        ui.html(f'<div class="ns-panelhead">{icon("trend", 24)}Held-out test performance<span class="grow"></span>{legend}</div>')
        if frame is None:
            ui.empty_state("No results yet", "The chart reads artifacts/experiment_results.json.")
        else:
            s, b = dl.split_pair(frame)
            cats = [("Accuracy", "Accuracy"), ("Macro precision", "Macro Precision"), ("Macro recall", "Macro Recall"), ("Macro-F1", "Macro F1")]
            fig = go.Figure()
            for name, row, color in (("Scratch", s, config.COLOR_SCRATCH), ("BERT-Tiny", b, config.COLOR_BERT)):
                vals = [float(row[c]) * 100 for _, c in cats]
                fig.add_bar(x=[c for c, _ in cats], y=vals, name=name, marker_color=color, opacity=.95,
                            text=[f"{v:.2f}%" for v in vals], textposition="outside", cliponaxis=False, textfont=dict(color="#F4F7FF", size=12),
                            hovertemplate="%{x}<br>" + name + ": %{y:.2f}%<extra></extra>")
            fig.update_layout(barmode="group", yaxis_title=None, xaxis_title=None, showlegend=False)
            fig.update_yaxes(range=[0, 112], tickvals=[0, 25, 50, 75, 100], ticksuffix="%")
            try:
                fig.update_traces(marker_cornerradius=7)  # rounded bars where supported
            except ValueError:
                pass
            plot(style_fig(fig, "", 300, legend=False).update_layout(margin=dict(l=52, r=12, t=14, b=44)), key="ov_chart")
        b1, _ = st.columns([1, 2])
        with b1:
            ui.go_button("Open Performance Lab", "Performance Lab", "ov_go_perf")


def _pipeline_panel(exp: dict | None) -> None:
    steps = [("database", "Dataset"), ("gear", "Preprocessing"), ("share", "Split"), ("cap", "Training"), ("clipboard", "Evaluation"), ("bars", "Comparison")]
    d, sp = (exp or {}).get("dataset", {}), (exp or {}).get("split", {})
    tips = [f"{d.get('cleaned_message_count', '–'):,} cleaned messages" if d else "UCI SMS Spam Collection", "Lowercase, normalize whitespace",
            f"{sp.get('train_count', '–')}/{sp.get('validation_count', '–')}/{sp.get('test_count', '–')} stratified" if sp else "Stratified split",
            "Class-weighted cross-entropy", "Best epoch on validation Macro-F1", "Test set used once"]
    nodes = ""
    for i, ((ico, label), tip) in enumerate(zip(steps, tips)):
        color = ["#00D4FF", "#14C4FF", "#3AA0FF", "#6B8CFF", "#8B74FF", "#8B5CF6"][i]
        nodes += f'<div class="ns-pnode" title="{ui.esc(tip)}"><div class="ns-pring" style="--c:{color};--i:{i}">{icon(ico, 24, 1.7)}</div>{label}</div>'
        if i < len(steps) - 1:
            nodes += f'<div class="ns-parrow">{icon("arrow", 20, 1.8)}</div>'
    facts = ""
    if exp:
        facts = (f'{d.get("cleaned_message_count", 0):,} messages · {sp.get("train_count", 0):,} / {sp.get("validation_count", 0):,} / {sp.get("test_count", 0):,} '
                 f'train / val / test<br>stratified split · seed {sp.get("random_seed", "–")} · {exp.get("hardware", {}).get("device", "cpu")}')
    with st.container(border=True):
        ui.html(f'<div class="ns-panelhead">{icon("repeat", 24)}Experiment pipeline</div><div class="ns-pipe">{nodes}</div>'
                + (f'<div class="ns-pfacts">{facts}</div>' if facts else ""))
        b1, _ = st.columns([1, 1])
        with b1:
            ui.go_button("Dataset & methodology", "Dataset & Methodology", "ov_go_method")


# --------------------------------------------------------------------------- #
def render() -> None:
    exp_l = dl.load("experiment_results")
    frame, _ = dl.metrics_frame()
    ui.html(f"""
    <div class="ns-hero2"><div class="ns-hero2-art" aria-hidden="true"></div>
    <div class="ns-h1 ns-rise" role="heading" aria-level="1">Transformer Intelligence, <em>Decoded.</em></div>
    <p class="lede ns-rise" style="--i:1">A transparent comparison of a handcrafted Transformer and pretrained BERT-Tiny for SMS spam detection.</p></div>""")
    _kpis(frame)
    _live_panel()
    left, right = st.columns([1.2, 1])
    with left:
        _perf_panel(frame)
    with right:
        _pipeline_panel(exp_l.data if exp_l.ok else None)

    ui.section("Scratch versus pretrained", "Same task, same messages, same split. What differs is where the model's language knowledge comes from.", i=1)
    ui.grid([
        ui.card("Scratch Transformer", "An encoder-only Transformer implemented by hand in PyTorch: regex tokenizer, sinusoidal positions, manual multi-head attention. "
                "Every weight starts random, so it learns language only from the SMS training split.", 2),
        ui.card("Pretrained BERT-Tiny", "Google's two-layer BERT checkpoint, already trained on large text corpora, then fine-tuned for ham/spam. "
                "It brings a large WordPiece vocabulary and general language patterns before it sees a single SMS.", 3),
    ], "two")

    ui.section("How one message flows", "The same text goes to both models; each applies its own tokenizer.", i=2)
    sc = dl.scratch_config().data if config.ARTIFACTS["scratch_checkpoint"].exists else None
    bc = dl.bert_config().data if (config.BERT_DIR / "config.json").is_file() else None
    ui.html(f'<div class="ns-card ns-diagram" style="margin-top:.2rem;padding-top:1rem;border-top:1px solid var(--line)">{diagrams.flow_diagram(sc, bc)}</div>')

    ui.section("Dataset and models at a glance", i=3)
    d = exp_l.data.get("dataset", {}) if exp_l.ok else {}
    sp = exp_l.data.get("split", {}) if exp_l.ok else {}
    sm = exp_l.data.get("scratch_model", {}) if exp_l.ok else {}
    pm = exp_l.data.get("pretrained_model", {}) if exp_l.ok else {}
    ds_body = (f"{d.get('cleaned_message_count', 0):,} cleaned messages · train {sp.get('train_count', 0):,} / validation {sp.get('validation_count', 0):,} / "
               f"test {sp.get('test_count', 0):,} · seed {sp.get('random_seed', '–')} · license {ui.esc(d.get('license', '–'))}") if d else "Run the notebook to record dataset details."
    sc_body = (f"vocabulary {sm.get('vocab_size', 0):,} · d_model {sm.get('d_model')} · {sm.get('num_heads')} heads · {sm.get('num_layers')} layers · "
               f"FFN {sm.get('feed_forward_dim')} · {sm.get('parameter_count', 0):,} parameters") if sm else "Not recorded yet."
    bt_body = (f"{ui.esc(pm.get('checkpoint', ''))} · {pm.get('parameter_count', 0):,} parameters · fine-tuned, max {pm.get('max_epochs')} epochs at lr {pm.get('learning_rate')}") if pm else "Not recorded yet."
    ui.grid([ui.card("SMS Spam Collection", ds_body, 4), ui.card("Scratch Transformer", sc_body, 5), ui.card("BERT-Tiny", bt_body, 6)], "three")
