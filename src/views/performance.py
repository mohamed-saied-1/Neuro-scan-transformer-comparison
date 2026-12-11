"""Page 3 — Performance Lab (all numbers come from the notebook's saved files)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .. import config, data_loader as dl
from ..ui import components as ui
from ..ui.theme import plot, style_fig

S_NAME, B_NAME = "Scratch Transformer", "Fine-tuned BERT-Tiny"
COLORS = {S_NAME: config.COLOR_SCRATCH, B_NAME: config.COLOR_BERT}


def _fmt(kind: str, v: float) -> str:
    return {"pct": ui.pct, "ms": ui.ms, "count": ui.count, "sec": ui.seconds}[kind](v)


def _frac(a: float, b: float, higher_better: bool) -> tuple[float, float]:
    """Bar fractions: best value gets a full bar, the other is proportional."""
    if max(a, b) <= 0:
        return 0.0, 0.0
    return (a / max(a, b), b / max(a, b))


def _kpis(s, b) -> None:
    def pair(col, kind, unit_s=""):
        va, vb = float(s[col]), float(b[col])
        fa, fb = _frac(va, vb, True)
        return [("Scratch Transformer", config.COLOR_SCRATCH, _fmt(kind, va), "", fa), ("BERT-Tiny", config.COLOR_BERT, _fmt(kind, vb), "", fb)]
    cards = [
        ui.kpi_card("Accuracy", pair("Accuracy", "pct"), "Share of test messages classified correctly", 0),
        ui.kpi_card("Macro-F1", pair("Macro F1", "pct"), "F1 averaged over ham and spam", 1),
        ui.kpi_card("Inference latency", pair("Average Inference Latency (ms/message)", "ms"), "Average per message, saved benchmark", 2),
        ui.kpi_card("Parameters", pair("Parameters", "count"), "Trainable weights", 3),
        ui.kpi_card("Training / fine-tuning time", pair("Training Time (seconds)", "sec"), "Wall-clock time on the saved run", 4),
    ]
    ui.html(f'<div class="ns-grid three" style="--min:230px">{"".join(cards)}</div>')


def _bar(df: pd.DataFrame, x: str, y: str, title: str, ytitle: str, fmt: str, zoom: tuple | None = None, key: str = "") -> None:
    fig = go.Figure()
    for model in df["Model"].unique():
        sub = df[df["Model"] == model]
        fig.add_bar(x=sub[x], y=sub[y], name=model, marker_color=COLORS.get(model, "#477BFF"),
                    text=[format(v, fmt) for v in sub[y]], textposition="outside", cliponaxis=False,
                    hovertemplate="%{x}<br>" + model + ": %{y:" + fmt + "}<extra></extra>")
    fig.update_layout(barmode="group", yaxis_title=ytitle, xaxis_title=None)
    if zoom:
        fig.update_yaxes(range=list(zoom))
    plot(style_fig(fig, title), key=key)


def _metrics_tab(frame: pd.DataFrame, s, b) -> None:
    zoom = st.toggle("Zoom the y-axis to 85–100 % (easier to see small gaps, but exaggerates them)", value=False, key="perf_zoom")
    rng = (0.85, 1.005) if zoom else (0, 1.08)
    long = frame.copy()
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        d = long.melt(id_vars="Model", value_vars=["Accuracy", "Macro F1"], var_name="Metric", value_name="Score")
        d["Metric"] = d["Metric"].replace({"Macro F1": "Macro-F1"})
        _bar(d, "Metric", "Score", "Accuracy and Macro-F1 on the test set", "Score (fraction of 1.0)", ".4f", rng, "ch_acc")
    with c2, st.container(border=True):
        d = long.melt(id_vars="Model", value_vars=["Macro Precision", "Macro Recall", "Spam Precision", "Spam Recall"], var_name="Metric", value_name="Score")
        _bar(d, "Metric", "Score", "Precision and recall", "Score (fraction of 1.0)", ".4f", rng, "ch_pr")
    c3, c4, c5 = st.columns(3)
    for col, (title, y, unit, fmt, k) in zip((c3, c4, c5), [
        ("Inference latency", "Average Inference Latency (ms/message)", "Milliseconds per message", ".2f", "ch_lat"),
        ("Parameter count", "Parameters", "Parameters", ",.0f", "ch_par"),
        ("Training / fine-tuning time", "Training Time (seconds)", "Seconds", ".1f", "ch_time"),
    ]):
        with col, st.container(border=True):
            fig = go.Figure()
            for _, row in frame.iterrows():
                fig.add_bar(x=[row["Model"]], y=[row[y]], name=row["Model"], marker_color=COLORS.get(row["Model"], "#477BFF"),
                            text=[format(row[y], fmt)], textposition="outside", cliponaxis=False,
                            hovertemplate=row["Model"] + "<br>%{y:" + fmt + "}<extra></extra>")
            fig.update_layout(yaxis_title=unit, xaxis_title=None)
            fig.update_yaxes(range=[0, float(frame[y].max()) * 1.2], **({"tickformat": ".2s"} if y == "Parameters" else {}))
            plot(style_fig(fig, title, 330, legend=False), key=k)

    ui.section("Detailed comparison", "The highlighted value is the better one for that metric. A tie means the saved values are identical.")
    rows = ""
    for col, label, kind, higher in dl.METRIC_ROWS:
        if col not in frame.columns:
            continue
        va, vb = float(s[col]), float(b[col])
        if abs(va - vb) < 1e-12:
            win, wcls, ca, cb = "Tie", "t", "tie", "tie"
        elif (va > vb) == higher:
            win, wcls, ca, cb = "Scratch", "s", "best", ""
        else:
            win, wcls, ca, cb = "BERT-Tiny", "b", "", "best"
        diff = vb - va
        dtxt = ("±0" if abs(diff) < 1e-12 else (f"{diff * 100:+.2f} pts" if kind == "pct" else f"{diff:+,.2f}" if kind in ("ms", "sec") else f"{diff:+,.0f}"))
        rows += (f'<tr><td>{ui.esc(label)}</td><td class="num {ca}">{_fmt(kind, va)}</td><td class="num {cb}">{_fmt(kind, vb)}</td>'
                 f'<td class="num ns-muted">{dtxt}</td><td><span class="ns-win {wcls}">{win}</span></td></tr>')
    ui.html(f'<div class="ns-tablewrap"><table class="ns-table"><thead><tr><th>Metric</th><th class="num">Scratch</th><th class="num">Pretrained</th>'
            f'<th class="num">Difference (BERT − Scratch)</th><th>Better</th></tr></thead><tbody>{rows}</tbody></table></div>')
    ui.note("Latency and training time depend on hardware and on how many epochs each run needed, so they are not a like-for-like efficiency contest. "
            "Percentages are shown to two decimals; the saved files hold full precision.", "info")


def _confusion_fig(cm: np.ndarray, color: str, title: str, normalize: bool) -> go.Figure:
    z = cm / cm.sum(axis=1, keepdims=True) * 100 if normalize else cm
    text = [[(f"{cm[i, j]:,}<br>{z[i, j]:.1f}%" if normalize else f"{cm[i, j]:,}") for j in range(2)] for i in range(2)]
    fig = go.Figure(go.Heatmap(z=z, x=["ham", "spam"], y=["ham", "spam"], text=text, texttemplate="%{text}",
                               colorscale=[[0, "rgba(17,28,48,1)"], [1, color]], showscale=False, xgap=4, ygap=4,
                               textfont=dict(size=16, family="JetBrains Mono, monospace", color="#F4F7FF"),
                               hovertemplate="True %{y}, predicted %{x}<br>%{text}<extra></extra>"))
    fig.update_layout(xaxis_title="Predicted label", yaxis_title="True label")
    fig.update_yaxes(autorange="reversed")
    return style_fig(fig, title, 360, legend=False)


def _confusion_tab(preds: pd.DataFrame) -> None:
    normalize = st.toggle("Show as % of each true class", value=False, key="cm_norm")
    c1, c2 = st.columns(2)
    for col, pred_col, name, color, key in ((c1, "scratch_prediction", "Scratch Transformer", config.COLOR_SCRATCH, "cm_s"),
                                           (c2, "bert_prediction", "Fine-tuned BERT-Tiny", config.COLOR_BERT, "cm_b")):
        cm = dl.confusion(preds, pred_col)
        with col, st.container(border=True):
            plot(_confusion_fig(cm, color, f"{name}: confusion matrix", normalize), key=key)
            ui.html(f'<div class="ns-chips" style="margin:0 0 .4rem">{ui.pill(f"missed spam (false negatives) · {cm[1, 0]:,}", "warn")}'
                    f'{ui.pill(f"ham flagged as spam (false positives) · {cm[0, 1]:,}", "warn")}</div>')
    ui.note("Counts come from artifacts/test_predictions.csv, the exact predictions the notebook made on the held-out test set.", "info")


def _curve(hist: dict, key: str, title: str, ytitle: str, best_epoch: dict, series: list[tuple[str, str, str]], chart_key: str) -> None:
    fig = go.Figure()
    for model_key, field, label in series:
        h = hist.get(model_key, {})
        ys = h.get(field) or []
        if not ys:
            continue
        color = config.COLOR_SCRATCH if model_key == "scratch_transformer" else config.COLOR_BERT
        dash = "solid" if field.startswith("train") or field == "val_macro_f1" else "dot"
        fig.add_scatter(x=list(range(1, len(ys) + 1)), y=ys, mode="lines+markers", name=label, line=dict(color=color, dash=dash, width=2.4),
                        hovertemplate=label + "<br>epoch %{x}: %{y:.4f}<extra></extra>")
    for model_key, ep in best_epoch.items():
        if ep:
            fig.add_vline(x=ep, line_dash="dash", line_color=config.COLOR_SCRATCH if model_key == "scratch_transformer" else config.COLOR_BERT, opacity=.35)
    fig.update_layout(xaxis_title="Epoch", yaxis_title=ytitle)
    fig.update_xaxes(dtick=1)
    plot(style_fig(fig, title, 340), key=chart_key)


def _history_tab(hist_loaded: dl.Loaded) -> None:
    hist = hist_loaded.data
    best = {k: v.get("best_epoch") for k, v in hist.items() if isinstance(v, dict)}
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        _curve(hist, "loss", "Scratch Transformer: loss", "Weighted cross-entropy loss", best,
               [("scratch_transformer", "train_loss", "Train loss"), ("scratch_transformer", "val_loss", "Validation loss")], "hc_s")
    with c2, st.container(border=True):
        _curve(hist, "loss", "BERT-Tiny: loss", "Weighted cross-entropy loss", best,
               [("bert_tiny", "train_loss", "Train loss"), ("bert_tiny", "val_loss", "Validation loss")], "hc_b")
    with st.container(border=True):
        _curve(hist, "f1", "Validation Macro-F1 by epoch", "Macro-F1 (fraction of 1.0)", best,
               [("scratch_transformer", "val_macro_f1", "Scratch Transformer"), ("bert_tiny", "val_macro_f1", "BERT-Tiny")], "hc_f1")
    ui.note("Dashed vertical lines mark the epoch whose checkpoint was kept (best validation Macro-F1). The test set played no part in choosing it.", "info")


def _errors_tab(preds: pd.DataFrame) -> None:
    df = dl.add_error_category(preds)
    counts = df["category"].value_counts()
    ui.html('<div class="ns-grid four">' + "".join(
        ui.card(c, f'<span class="ns-mono" style="font-size:1.5rem;color:var(--text-primary)">{int(counts.get(c, 0)):,}</span> messages', i)
        for i, c in enumerate(dl.ERROR_CATEGORIES)) + "</div>")
    f1, f2 = st.columns([2, 1])
    with f1:
        pick = st.radio("Category", dl.ERROR_CATEGORIES[1:] + dl.ERROR_CATEGORIES[:1], horizontal=True, key="err_cat")
    with f2:
        limit = st.slider("Examples to show", 3, 40, 10, key="err_limit")
    sub = df[df["category"] == pick].head(limit)
    if sub.empty:
        ui.empty_state("No messages in this category", "The saved test predictions contain no message in this group.")
        return
    items = ""
    for _, r in sub.iterrows():
        def chip(who, pred):
            return ui.pill(f"{who}: {pred}", "ok" if pred == r["true_label"] else "bad")
        items += (f'<div class="ns-ex"><div class="t">{ui.esc(r["text"])}</div><div class="m">{ui.pill("true: " + r["true_label"], "cyan")}'
                  f'{chip("scratch", r["scratch_prediction"])}{chip("BERT", r["bert_prediction"])}</div></div>')
    ui.html(items)
    st.caption("Real messages from the held-out test set, in file order. Green = matches the true label, red = does not.")


def render() -> None:
    ui.page_header("Performance Lab", "Test-set results for both models. Every value is read from artifacts/experiment_results.json and comparison_results.csv.")
    exp = dl.load("experiment_results")
    frame, warnings = dl.metrics_frame()
    if frame is None:
        ui.setup_required("Experiment results not found", config.missing(["experiment_results", "comparison_results"]) or [config.ARTIFACTS["experiment_results"]],
                          "The dashboard needs the notebook's saved metrics.")
        return
    s, b = dl.split_pair(frame)
    for w in warnings:
        ui.note(ui.esc(w))
    _kpis(s, b)

    t1, t2, t3, t4 = st.tabs(["Metrics", "Confusion matrices", "Training curves", "Error analysis"])
    with t1:
        _metrics_tab(frame, s, b)

    preds_loaded = dl.load("test_predictions")
    problems: list[str] = []
    preds = None
    if preds_loaded.ok:
        problems = dl.check_test_predictions(preds_loaded.data, exp.data if exp.ok else None)
        preds = preds_loaded.data
    for tab, body in ((t2, _confusion_tab), (t4, _errors_tab)):
        with tab:
            if not preds_loaded.ok:
                ui.setup_required("Test-set predictions not saved yet", [config.ARTIFACTS["test_predictions"]],
                                  "Confusion matrices and error analysis use the real per-message predictions. The notebook did not save them before; "
                                  "the export cell added after section 14 writes this file. Nothing is estimated in its place.")
            elif problems:
                for p in problems:
                    ui.note(ui.esc(p))
                ui.error_box("Predictions file does not match this experiment", "Regenerate it by running the whole notebook, so every artifact comes from the same run.")
            else:
                body(preds)
    with t3:
        hist = dl.load("training_history")
        if not hist.ok:
            ui.setup_required("Training history not saved yet", [config.ARTIFACTS["training_history"]],
                              "Training curves need the per-epoch losses and validation Macro-F1 recorded during training. The export cell writes them.")
        else:
            h_problems = dl.check_history(hist.data, exp.data if exp.ok else None)
            if h_problems:
                for p in h_problems:
                    ui.note(ui.esc(p))
                ui.error_box("Training history does not match this experiment",
                             "These curves come from a different notebook run than the metrics above, so they are not shown. "
                             "Re-run the notebook once, top to bottom, and copy every artifact from that single run.")
            else:
                _history_tab(hist)
