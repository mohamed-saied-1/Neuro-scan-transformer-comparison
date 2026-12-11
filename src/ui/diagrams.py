"""Inline SVG diagrams (no external assets). Text comes only from this file or from saved configs."""
from __future__ import annotations

from .components import esc, flat

CYAN, VIOLET, GREEN, MUTED, TEXT = "#00D4FF", "#8B5CF6", "#22C55E", "#94A3B8", "#F4F7FF"


def _node(x, y, w, h, title, sub, color, delay=0.0):
    sub_svg = f'<text x="{x + w / 2}" y="{y + h / 2 + 14}" text-anchor="middle" fill="{MUTED}" font-size="11.5">{esc(sub)}</text>' if sub else ""
    ty = y + h / 2 + (-2 if sub else 5)
    return (f'<g class="ns-rise" style="--i:{delay}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="rgba(11,24,52,.92)" stroke="{color}" stroke-opacity=".7"/>'
            f'<text x="{x + w / 2}" y="{ty}" text-anchor="middle" fill="{TEXT}" font-size="14" font-weight="600">{esc(title)}</text>{sub_svg}</g>')


def _path(d, color, flow=True):
    cls = ' class="flow"' if flow else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.8" stroke-opacity=".85"{cls}/>'


def flow_diagram(scratch_cfg: dict | None = None, bert_cfg: dict | None = None) -> str:
    """Hero diagram: one SMS → two models → predictions → comparison."""
    s_sub = (f"{scratch_cfg['num_layers']} layers · d={scratch_cfg['d_model']} · {scratch_cfg['num_heads']} heads"
             if scratch_cfg else "random initialization")
    b_sub = (f"{bert_cfg['num_hidden_layers']} layers · H={bert_cfg['hidden_size']} · {bert_cfg['num_attention_heads']} heads"
             if bert_cfg else "pretrained, then fine-tuned")
    svg = [
        '<svg viewBox="0 0 1000 300" role="img" aria-label="Diagram: one SMS message is sent to the Scratch Transformer and to BERT-Tiny, then the two predictions are compared.">',
        f'<text x="205" y="22" fill="{CYAN}" font-size="13" font-weight="600">Scratch Transformer</text>',
        f'<text x="205" y="196" fill="#B79BFF" font-size="13" font-weight="600">Pretrained BERT-Tiny</text>',
        _path("M150 150 C180 150 180 70 205 70", CYAN), _path("M150 150 C180 150 180 244 205 244", VIOLET),
        _path("M385 70 H410", CYAN), _path("M620 70 H645", CYAN), _path("M755 70 C795 70 795 150 830 150", CYAN),
        _path("M385 244 H410", VIOLET), _path("M620 244 H645", VIOLET), _path("M755 244 C795 244 795 150 830 150", VIOLET),
        _node(10, 112, 140, 76, "Original SMS", "same text to both", GREEN, 0),
        _node(205, 40, 180, 60, "Regex tokenizer", "words + punctuation", CYAN, 1),
        _node(410, 40, 210, 60, "Manual-attention encoder", s_sub, CYAN, 2),
        _node(645, 40, 110, 60, "Prediction", "ham / spam", CYAN, 3),
        _node(205, 214, 180, 60, "WordPiece tokenizer", "subword pieces", VIOLET, 1),
        _node(410, 214, 210, 60, "Pretrained encoder", b_sub, VIOLET, 2),
        _node(645, 214, 110, 60, "Prediction", "ham / spam", VIOLET, 3),
        _node(830, 106, 160, 88, "Comparison", "agreement · latency", GREEN, 4),
        "</svg>",
    ]
    return flat("".join(svg))


def stack_svg(blocks, accent, bracket=None, residuals=(), label="Architecture diagram") -> str:
    """Vertical block diagram. blocks: (title, shape note). bracket: (first, last, label). residuals: (from, to)."""
    x0, bw, bh, gap, pad = 84, 270, 42, 22, 16
    ys, y = [], 12
    for i in range(len(blocks)):
        if bracket and i == bracket[0]:
            y += pad
        ys.append(y)
        y += bh + gap
        if bracket and i == bracket[1]:
            y += pad
    height = y
    out = [f'<svg viewBox="0 0 640 {height}" role="img" aria-label="{esc(label)}" style="width:100%;max-width:760px;height:auto;display:block;margin:0 auto">',
           f'<defs><marker id="ar-{accent[1:]}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
           f'<path d="M0 0L10 5L0 10z" fill="{accent}"/></marker></defs>']
    if bracket:
        top, bottom = ys[bracket[0]] - pad + 4, ys[bracket[1]] + bh + pad - 4
        out.append(f'<rect x="{x0 - 20}" y="{top}" width="{bw + 40}" height="{bottom - top}" rx="18" fill="rgba(139,92,246,.05)" stroke="{VIOLET}" stroke-opacity=".5" stroke-dasharray="5 5"/>')
        out.append(f'<text x="{x0 + bw + 26}" y="{top + 16}" fill="#B79BFF" font-size="12" font-weight="600">{esc(bracket[2])}</text>')
    for i, (title, shape) in enumerate(blocks):
        y = ys[i]
        out.append(f'<g class="ns-rise" style="--i:{i * 0.6:.1f}"><rect x="{x0}" y="{y}" width="{bw}" height="{bh}" rx="11" fill="rgba(11,24,52,.92)" stroke="{accent}" stroke-opacity=".65"/>'
                   f'<text x="{x0 + bw / 2}" y="{y + bh / 2 + 5}" text-anchor="middle" fill="{TEXT}" font-size="14" font-weight="500">{esc(title)}</text>'
                   f'<text x="{x0 + bw + 26}" y="{y + bh / 2 + 4}" fill="{MUTED}" font-size="12" style="font-family:var(--font-mono)">{esc(shape)}</text></g>')
        if i < len(blocks) - 1:
            out.append(f'<path d="M{x0 + bw / 2} {y + bh} V{ys[i + 1]}" stroke="{accent}" stroke-width="1.6" fill="none" marker-end="url(#ar-{accent[1:]})" class="flow"/>')
    for a, b in residuals:  # skip connection drawn on the left of the blocks
        ya, yb = ys[a] - gap / 2 + 2, ys[b] + bh / 2
        out.append(f'<path d="M{x0 + bw / 2} {ya} H{x0 - 40} V{yb} H{x0 - 2}" stroke="{VIOLET}" stroke-width="1.5" fill="none" stroke-dasharray="4 4" marker-end="url(#ar-{accent[1:]})"/>')
        out.append(f'<text x="{x0 - 52}" y="{(ya + yb) / 2}" fill="#B79BFF" font-size="11" text-anchor="end" style="font-family:var(--font-mono)">+x</text>')
    out.append("</svg>")
    return flat("".join(out))


def scratch_architecture(cfg: dict) -> str:
    d, h, ff, L, n = cfg["d_model"], cfg["num_heads"], cfg["ff_dim"], cfg["max_length"], cfg["num_layers"]
    blocks = [
        ("SMS text", "str"),
        ("Custom tokenizer + vocabulary", f"ids [B, {L}] · |V|={cfg['vocab_size']:,}"),
        ("Token embedding × √d", f"[B, {L}, {d}]"),
        ("Sinusoidal positional encoding", f"[B, {L}, {d}] · fixed"),
        ("Manual multi-head self-attention", f"{h} heads × {d // h} dims"),
        ("Add (residual) & LayerNorm", f"[B, {L}, {d}]"),
        ("Feed-forward (ReLU)", f"{d} → {ff} → {d}"),
        ("Add (residual) & LayerNorm", f"[B, {L}, {d}]"),
        ("Masked mean pooling", f"[B, {d}]"),
        ("Dropout + Linear classifier", f"{d} → 2 logits"),
        ("Softmax → ham / spam", "[B, 2]"),
    ]
    return stack_svg(blocks, CYAN, bracket=(4, 7, f"Encoder block × {n}"), residuals=[(4, 5), (6, 7)],
                     label="Scratch Transformer architecture")


def bert_architecture(cfg: dict | None) -> str:
    c = cfg or {}
    H, A, L = c.get("hidden_size"), c.get("num_attention_heads"), c.get("num_hidden_layers")
    FF, V, P = c.get("intermediate_size"), c.get("vocab_size"), c.get("max_position_embeddings")
    t = lambda v, f="{}": f.format(v) if v is not None else ""
    blocks = [
        ("SMS text (lowercased)", "str"),
        ("WordPiece tokenizer", t(V, "|V|={:,}") + " · [CLS] … [SEP]"),
        ("Token embeddings", t(H, "[B, 100, {}]")),
        ("+ Position & token-type embeddings", t(P, "positions ≤ {}") + " · LayerNorm"),
        ("Multi-head self-attention", t(A, "{} heads") + t(H and A and H // A, " × {} dims")),
        ("Add (residual) & LayerNorm", ""),
        ("Feed-forward (GELU)" if c.get("hidden_act", "gelu") == "gelu" else "Feed-forward", f"{H} → {FF} → {H}" if H and FF else ""),
        ("Add (residual) & LayerNorm", ""),
        ("Pooler on [CLS]", "dense + tanh"),
        ("Dropout + Linear classifier", t(H, "{} → 2 logits") + " · new head"),
        ("Softmax → ham / spam", "[B, 2]"),
    ]
    return stack_svg(blocks, VIOLET, bracket=(4, 7, t(L, "Encoder layer × {}") or "Encoder layer"), residuals=[(4, 5), (6, 7)],
                     label="BERT-Tiny architecture")
