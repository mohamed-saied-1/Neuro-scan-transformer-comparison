"""Page 4 — Model architecture."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from .. import config, data_loader as dl
from ..scratch_model import scratch_param_breakdown
from ..ui import components as ui, diagrams
from ..ui.theme import plot, style_fig

SCRATCH_BLOCKS = {
    "Custom tokenizer": "Lowercases, collapses whitespace, then splits with the regular expression <code>\\w+|[^\\w\\s]</code>, so every word and every punctuation mark becomes a token. No subwords: a word is either known or <code>&lt;UNK&gt;</code>.",
    "Vocabulary": "A dictionary built from the <b>training split only</b>. Id 0 is <code>&lt;PAD&gt;</code>, id 1 is <code>&lt;UNK&gt;</code>. Unseen words in new messages map to <code>&lt;UNK&gt;</code>, which is the main weakness of a word-level vocabulary.",
    "Token embedding": "A learned lookup table (<code>nn.Embedding</code>) turns each token id into a vector of size d_model. The vectors are multiplied by √d_model before positions are added.",
    "Sinusoidal positional encoding": "Self-attention has no sense of order, so fixed sine and cosine waves at different frequencies are added to each position. Nothing here is learned; it is stored as a buffer in the checkpoint.",
    "Manual multi-head self-attention": "Three linear maps create queries, keys and values and split them into heads. Scores are Q·Kᵀ/√d_head; PAD keys are masked before the softmax; the weights average the values; heads are concatenated and projected. Written with matmul, masked_fill and softmax, not <code>nn.MultiheadAttention</code>.",
    "Feed-forward network": "Applied to every position separately: Linear (d_model→ff) → ReLU → Linear (ff→d_model). It lets each token mix what attention gathered.",
    "Residual connections": "Each sub-layer's output is added back to its input (<code>x + sublayer(x)</code>), after dropout. This keeps information flowing and makes deeper stacks trainable.",
    "Layer normalization": "Normalizes each token's vector across its features. This model uses the post-norm layout: normalize after the residual addition.",
    "Mean pooling": "Averages the vectors of the real tokens (padding excluded) into one vector for the whole message.",
    "Classification head": "Dropout, then a Linear layer from d_model to 2 logits (ham, spam). Softmax at inference turns them into the confidence you see in the live detector.",
}


def _scratch_tab() -> None:
    cfg_l = dl.scratch_config()
    if not cfg_l.ok:
        ui.setup_required("Scratch checkpoint not found", config.missing(["scratch_checkpoint"]) or [config.ARTIFACTS["scratch_checkpoint"]],
                          "The configuration shown here is read from the checkpoint itself, so the page needs it." + (f" ({cfg_l.error})" if cfg_l.error != "missing" else ""))
        return
    cfg = cfg_l.data
    c1, c2 = st.columns([1.3, 1])
    with c1:
        ui.html(f'<div class="ns-card" style="padding:1rem .6rem">{diagrams.scratch_architecture(cfg)}</div>')
    with c2:
        rows = "".join(f'<tr><td>{ui.esc(k)}</td><td class="num">{ui.esc(v)}</td></tr>' for k, v in [
            ("Vocabulary size", f"{cfg['vocab_size']:,}"), ("Embedding / model size (d_model)", cfg["d_model"]), ("Attention heads", f"{cfg['num_heads']} × {cfg['d_model'] // cfg['num_heads']} dims"),
            ("Encoder layers", cfg["num_layers"]), ("Feed-forward size", cfg["ff_dim"]), ("Maximum length", f"{cfg['max_length']} tokens"),
            ("Dropout", cfg["dropout"]), ("Padding / unknown id", f"{cfg['pad_id']} / {cfg['unk_id']}"), ("Labels", ", ".join(f"{k}={v}" for k, v in cfg["labels"].items()))])
        ui.html(f'<div class="ns-h" style="margin-top:0">Configuration saved in the checkpoint</div><div class="ns-tablewrap"><table class="ns-table" style="min-width:0"><tbody>{rows}</tbody></table></div>')
        bd = scratch_param_breakdown(cfg)
        total = sum(bd.values())
        fig = go.Figure(go.Bar(x=list(bd.values()), y=list(bd.keys()), orientation="h", marker_color=config.COLOR_SCRATCH,
                               text=[f"{v:,} ({v / total * 100:.1f}%)" for v in bd.values()], textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}: %{x:,} parameters<extra></extra>"))
        fig.update_layout(xaxis_title="Parameters", yaxis_title=None)
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(range=[0, max(bd.values()) * 1.45])
        with st.container(border=True):
            plot(style_fig(fig, f"Parameter budget · {total:,} in total", 300, legend=False), key="arch_budget_s")
    ui.section("Inspect a building block")
    pick = st.selectbox("Block", list(SCRATCH_BLOCKS), key="arch_block", label_visibility="collapsed")
    ui.html(f'<div class="ns-card"><h4>{ui.esc(pick)}</h4><p>{SCRATCH_BLOCKS[pick]}</p></div>')


def _bert_tab() -> None:
    cfg_l = dl.bert_config()
    cfg = cfg_l.data if cfg_l.ok else None
    exp = dl.load("experiment_results")
    if cfg is None:
        ui.note("artifacts/bert_tiny/config.json was not found, so the exact layer sizes are not shown. "
                "The structure below is general to BERT classifiers. " + ui.esc("Run the notebook through section 8 to generate it."))
    c1, c2 = st.columns([1.3, 1])
    with c1:
        ui.html(f'<div class="ns-card" style="padding:1rem .6rem">{diagrams.bert_architecture(cfg)}</div>')
    with c2:
        if cfg:
            rows = "".join(f'<tr><td>{ui.esc(k)}</td><td class="num">{ui.esc(v)}</td></tr>' for k, v in [
                ("Checkpoint", exp.data.get("pretrained_model", {}).get("checkpoint", "–") if exp.ok else "–"),
                ("Hidden size", cfg.get("hidden_size")), ("Layers", cfg.get("num_hidden_layers")), ("Attention heads", cfg.get("num_attention_heads")),
                ("Feed-forward size", cfg.get("intermediate_size")), ("Vocabulary (WordPiece)", f"{cfg.get('vocab_size', 0):,}"),
                ("Max positions", cfg.get("max_position_embeddings")), ("Labels", ", ".join(f"{k}={v}" for k, v in cfg.get("id2label", {}).items()))])
            ui.html(f'<div class="ns-h" style="margin-top:0">Configuration saved with the fine-tuned model</div><div class="ns-tablewrap"><table class="ns-table" style="min-width:0"><tbody>{rows}</tbody></table></div>')
            bd = dl.bert_param_breakdown(cfg)
            recorded = exp.data.get("pretrained_model", {}).get("parameter_count") if exp.ok else None
            if bd and (recorded is None or sum(bd.values()) == recorded):
                total = sum(bd.values())
                fig = go.Figure(go.Bar(x=list(bd.values()), y=list(bd.keys()), orientation="h", marker_color=config.COLOR_BERT,
                                       text=[f"{v:,} ({v / total * 100:.1f}%)" for v in bd.values()], textposition="outside", cliponaxis=False,
                                       hovertemplate="%{y}: %{x:,} parameters<extra></extra>"))
                fig.update_layout(xaxis_title="Parameters", yaxis_title=None)
                fig.update_yaxes(autorange="reversed")
                fig.update_xaxes(range=[0, max(bd.values()) * 1.45])
                with st.container(border=True):
                    plot(style_fig(fig, f"Parameter budget · {total:,} in total", 320, legend=False), key="arch_budget_b")
    ui.section("Pretraining versus fine-tuning")
    ui.grid([
        ui.card("Pretraining (done once, by Google)", "The encoder learned general language patterns by predicting masked words in large unlabeled text corpora. It never saw labels for spam.", 0),
        ui.card("Fine-tuning (done in your notebook)", "A new two-output classification layer was added on top, and all weights were nudged on the SMS training split with ham/spam labels and class-weighted loss. The best epoch was chosen on the validation split.", 1),
    ], "two")


def _compare_tab() -> None:
    frame, _ = dl.metrics_frame()
    params = tm = None
    if frame is not None:
        s, b = dl.split_pair(frame)
        params = f"{int(s['Parameters']):,} vs {int(b['Parameters']):,}"
        tm = (float(s["Accuracy"]), float(b["Accuracy"]))
    rows = [
        ("Initial weights", "Random", "Pretrained encoder; classifier head random"),
        ("Tokenization", "Regex words + punctuation; unseen word → &lt;UNK&gt;", "WordPiece subwords; unseen word is split into pieces"),
        ("Vocabulary source", "Built from the SMS training split", "Fixed, learned from the original pretraining corpus"),
        ("Position information", "Fixed sinusoidal encoding", "Learned position embeddings"),
        ("Feed-forward activation", "ReLU", "GELU"),
        ("Normalization", "Post-norm LayerNorm", "Post-norm LayerNorm"),
        ("Pooling", "Mean over real tokens", "Pooler on the [CLS] token"),
        ("Parameters (scratch vs BERT)", params or "–", "BERT's total is dominated by its embedding table"),
    ]
    body = "".join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>' for a, b, c in rows)
    ui.html(f'<div class="ns-tablewrap"><table class="ns-table"><thead><tr><th>Aspect</th><th>Scratch Transformer</th><th>BERT-Tiny</th></tr></thead><tbody>{body}</tbody></table></div>')
    result_line = ""
    if tm:
        result_line = (" In this saved run their test accuracies are " + ("identical" if abs(tm[0] - tm[1]) < 1e-9 else f"{tm[0] * 100:.2f}% and {tm[1] * 100:.2f}%") +
                       ", so on this dataset the benefit of pretraining does not show up as an accuracy gap; it may matter more with less data or unfamiliar wording.")
    ui.grid([
        ui.card("Why pretraining can help", "A pretrained model starts with representations of word meaning, grammar and context, so it needs fewer labeled examples and copes better with words or phrasings it has not seen in the labeled data." + result_line, 0),
        ui.card("Why the scratch model matters", "Building every component by hand shows exactly what a Transformer does: embeddings, positional signal, attention, residual paths and normalization. "
                "It also makes a fair baseline: how far does a small model get from the labeled data alone?", 1),
    ], "two")


def render() -> None:
    ui.page_header("Model Architecture", "How each model turns text into a ham/spam decision, with the exact sizes taken from the saved files.")
    t1, t2, t3 = st.tabs(["Scratch Transformer", "Pretrained BERT-Tiny", "Side by side"])
    with t1:
        _scratch_tab()
    with t2:
        _bert_tab()
    with t3:
        _compare_tab()
