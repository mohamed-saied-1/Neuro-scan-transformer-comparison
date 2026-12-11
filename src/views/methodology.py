"""Page 5 — Dataset & methodology."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .. import config, data_loader as dl
from ..ui import components as ui
from ..ui.theme import plot, style_fig

SPLIT_ORDER = ["train", "validation", "test"]


def _timeline(exp: dict) -> None:
    d, sp = exp.get("dataset", {}), exp.get("split", {})
    steps = [
        ("Dataset", f"UCI SMS Spam Collection, {d.get('cleaned_message_count', '–'):,} messages after cleaning" if d else "UCI SMS Spam Collection"),
        ("Preprocessing", "Drop missing, conflicting and duplicate texts; lowercase; collapse whitespace"),
        ("Splitting", f"Stratified {sp.get('train_count', '–')}/{sp.get('validation_count', '–')}/{sp.get('test_count', '–')}, seed {sp.get('random_seed', '–')}" if sp else "Stratified train / validation / test"),
        ("Training", "Class-weighted cross-entropy, AdamW, gradient clipping"),
        ("Validation", "Best epoch chosen by validation Macro-F1, with early stopping"),
        ("Testing", f"{sp.get('test_count', '–')} held-out messages, used once" if sp else "Held-out messages, used once"),
        ("Comparison", "Accuracy, Macro-F1, spam precision and recall, latency, size, time"),
    ]
    body = "".join(f'<div class="ns-step ns-rise" style="--i:{i}"><span class="no">{i + 1}</span><b>{ui.esc(t)}</b><p>{ui.esc(p)}</p></div>' for i, (t, p) in enumerate(steps))
    ui.html(f'<div class="ns-timeline">{body}</div>')


def _distribution(splits: pd.DataFrame) -> dict | None:
    needed = {"label", "split", "text"}
    if not needed <= set(splits.columns):
        ui.error_box("Split file has unexpected columns", f"Expected {', '.join(sorted(needed))}; found {', '.join(splits.columns)}.")
        return None
    counts = splits.groupby(["split", "label"]).size().unstack(fill_value=0).reindex(SPLIT_ORDER).fillna(0).astype(int)
    for c in dl.CLASSES:
        if c not in counts:
            counts[c] = 0
    c1, c2 = st.columns([1.4, 1])
    with c1, st.container(border=True):
        fig = go.Figure()
        for cls, color in (("ham", config.COLOR_HAM), ("spam", config.COLOR_SPAM)):
            fig.add_bar(x=[s.capitalize() for s in counts.index], y=counts[cls], name=cls, marker_color=color,
                        text=[f"{v:,}" for v in counts[cls]], textposition="inside",
                        hovertemplate="%{x}: %{y:,} " + cls + " messages<extra></extra>")
        fig.update_layout(barmode="stack", xaxis_title="Split", yaxis_title="Messages")
        plot(style_fig(fig, "Messages per split and class"), key="ds_split")
    with c2, st.container(border=True):
        totals = counts[dl.CLASSES].sum()
        fig = go.Figure(go.Pie(labels=["ham", "spam"], values=[totals["ham"], totals["spam"]], hole=.62, sort=False,
                               marker=dict(colors=[config.COLOR_HAM, config.COLOR_SPAM], line=dict(color="#080D18", width=3)),
                               textinfo="percent", hovertemplate="%{label}: %{value:,} messages (%{percent})<extra></extra>"))
        plot(style_fig(fig, "Class balance, all splits"), key="ds_pie")
    with st.container(border=True):
        lengths = splits.assign(chars=splits["text"].astype(str).str.len())
        fig = go.Figure()
        for cls, color in (("ham", config.COLOR_HAM), ("spam", config.COLOR_SPAM)):
            fig.add_histogram(x=lengths.loc[lengths["label"] == cls, "chars"], name=cls, marker_color=color, opacity=.7, xbins=dict(size=10),
                              histnorm="percent", hovertemplate="%{x} characters: %{y:.1f}% of " + cls + "<extra></extra>")
        fig.update_layout(barmode="overlay", xaxis_title="Message length (characters)", yaxis_title="Share of class (%)")
        plot(style_fig(fig, "Message length by class"), key="ds_len")
    return {c: int(counts.loc["train", c]) for c in dl.CLASSES}


def render() -> None:
    ui.page_header("Dataset & Methodology", "Where the data comes from, how it was prepared and split, and how both models were trained and judged.")
    exp_l = dl.load("experiment_results")
    if not exp_l.ok:
        ui.setup_required("Experiment results not found", [config.ARTIFACTS["experiment_results"]], "Dataset and training details are read from the notebook's saved results.")
        return
    exp = exp_l.data
    d, sp = exp.get("dataset", {}), exp.get("split", {})
    stats_l = dl.load("dataset_stats")
    raw = stats_l.data.get("raw_message_count") if stats_l.ok else None

    ui.section("The dataset", i=0)
    ui.grid([
        ui.card(d.get("name", "SMS Spam Collection"),
                f"Labeled SMS messages (ham or spam) from the {ui.esc(d.get('source', 'UCI Machine Learning Repository'))}. "
                f'<a href="{ui.esc(d.get("url", config.UCI_URL))}" target="_blank" rel="noopener noreferrer">Official page</a> · license {ui.esc(d.get("license", "–"))}.', 0),
        ui.card("Citation", ui.esc(d.get("citation", "–")), 1),
        ui.card("Message counts", f"Original: {raw:,} · cleaned: {d.get('cleaned_message_count', 0):,}" if raw else
                f"Cleaned: {d.get('cleaned_message_count', 0):,}. The original count was not saved; the export cell adds it (artifacts/dataset_stats.json).", 2),
    ], "three")
    ui.grid([ui.card("Train", f"<span class='ns-mono'>{sp.get('train_count', 0):,}</span> messages", 3), ui.card("Validation", f"<span class='ns-mono'>{sp.get('validation_count', 0):,}</span> messages", 4),
             ui.card("Test", f"<span class='ns-mono'>{sp.get('test_count', 0):,}</span> messages", 5),
             ui.card("Split rule", f"Stratified by label, random seed <span class='ns-mono'>{sp.get('random_seed', '–')}</span>", 6)], "four")

    ui.section("Distribution", "Charts are computed from the saved split file, so they match the data the models saw.", i=1)
    splits_l = dl.load("splits")
    train_counts = None
    if splits_l.ok:
        train_counts = _distribution(splits_l.data)
    else:
        ui.setup_required("Split file not found", [config.ARTIFACTS["splits"]], "The distribution charts read the exact split assignment saved by the notebook.")

    ui.section("Preprocessing and class imbalance", i=2)
    cw = dl.class_weights(train_counts) if train_counts else None
    cw_text = (f"Weights computed from the training split: ham {cw['ham']:.3f}, spam {cw['spam']:.3f}. They multiply each class's loss, so a missed spam costs more than a misread ham." if cw
               else "Class weights come from the training split counts; they appear here once the split file is available.")
    ui.grid([
        ui.card("Text preprocessing", ui.esc(exp.get("preprocessing", "Lowercase and normalize whitespace.")) + " Messages with missing text, conflicting labels or exact duplicates were removed before splitting, so no message appears in two splits.", 0),
        ui.card("Class imbalance", "Spam is the minority class, so accuracy alone can hide weak spam detection. Training uses class-weighted cross-entropy for both models; evaluation reports Macro-F1 plus spam precision and recall. " + cw_text, 1),
    ], "two")

    ui.section("Hyperparameters", "Values recorded by the notebook for each run.", i=3)
    sm, pm = exp.get("scratch_model", {}), exp.get("pretrained_model", {})
    rows = [("Maximum length (tokens)", sm.get("max_length"), pm.get("max_length")), ("Batch size", sm.get("batch_size"), pm.get("batch_size")),
            ("Maximum epochs", sm.get("max_epochs"), pm.get("max_epochs")), ("Learning rate", sm.get("learning_rate"), pm.get("learning_rate")),
            ("Best epoch (validation Macro-F1)", sm.get("best_epoch"), pm.get("best_epoch")),
            ("Model size", f"d_model {sm.get('d_model')}, {sm.get('num_heads')} heads, {sm.get('num_layers')} layers, FFN {sm.get('feed_forward_dim')}", pm.get("checkpoint")),
            ("Parameters", f"{sm.get('parameter_count', 0):,}", f"{pm.get('parameter_count', 0):,}")]
    body = "".join(f"<tr><td>{ui.esc(a)}</td><td class='num'>{ui.esc(b if b is not None else '–')}</td><td class='num'>{ui.esc(c if c is not None else '–')}</td></tr>" for a, b, c in rows)
    ui.html(f'<div class="ns-tablewrap"><table class="ns-table"><thead><tr><th>Setting</th><th class="num">Scratch Transformer</th><th class="num">BERT-Tiny</th></tr></thead><tbody>{body}</tbody></table></div>')
    ui.note("As implemented in the notebook: AdamW optimizer (weight decay 1e-4 for the scratch model, 0.01 for BERT), gradient clipping at 1.0, "
            "early stopping on validation Macro-F1 (patience 3 for the scratch model, 2 for BERT). The test set is used only for the final comparison.", "info")

    hw = exp.get("hardware", {})
    ui.section("Hardware", i=4)
    ui.grid([ui.card("Device", ui.esc(hw.get("device", "–")) + (f" · {ui.esc(hw['gpu'])}" if hw.get("gpu") else " · no GPU"), 0),
             ui.card("PyTorch", ui.esc(hw.get("pytorch_version", "–")), 1),
             ui.card("Task", ui.esc(exp.get("task", "–")), 2)], "three")

    ui.section("Methodology timeline", i=5)
    _timeline(exp)
