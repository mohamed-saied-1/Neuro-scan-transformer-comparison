"""Page 2 — Live spam detector."""
from __future__ import annotations

import streamlit as st

from .. import config
from ..inference import ModelPrediction, analyze_message
from ..model_loader import get_bert, get_scratch
from ..ui import components as ui

EXAMPLES = {
    "Spam-like": [
        ("Prize scam", "Congratulations! You won a free prize. Call now!"),
        ("Account alert", "URGENT! Your bank account has been suspended. Verify your details now at http://secure-login.example to avoid closure."),
        ("Gift card", "WINNER!! You have been selected for a £900 gift card. Reply CLAIM to 80082 to collect your reward today."),
    ],
    "Ham-like": [
        ("After class", "Hey, are we still meeting after class today?"),
        ("Errand", "Can you pick up some milk on your way home? Thanks!"),
        ("Running late", "I'll be 10 minutes late, start the meeting without me."),
    ],
}
SHIELD_OK = '<svg viewBox="0 0 24 24" fill="none" stroke="#22C55E" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 3v6c0 4.5-3.2 7.6-8 9-4.8-1.4-8-4.5-8-9V6z"/><path d="M8.5 12.2l2.4 2.4 4.6-5"/></svg>'
SHIELD_WARN = '<svg viewBox="0 0 24 24" fill="none" stroke="#F43F5E" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.5l9.2 16H2.8z"/><path d="M12 10v4.4"/><path d="M12 17.4v.1"/></svg>'


def _set_example(text: str) -> None:
    st.session_state["msg_input"] = text
    st.session_state.pop("det_result", None)


def _clear() -> None:
    st.session_state["msg_input"] = ""
    st.session_state.pop("det_result", None)
    st.session_state.pop("det_notice", None)


def _model_card(key: str, pred: ModelPrediction | None, name: str, color: str, reason: str | None, index: int, fresh: bool) -> str:
    reveal = " ns-reveal" if fresh else ""
    if pred is None or pred.error:
        detail = ui.esc(reason or (pred.error if pred else "Model not available."))
        return (f'<div class="ns-result off ns-brackets{reveal}" style="--i:{index}"><div class="head"><span class="mdot" style="background:{color}"></span>'
                f'<b>{ui.esc(name)}</b>{ui.pill("Unavailable", "bad")}</div><p class="ns-muted" style="line-height:1.6">{detail}</p></div>')
    spam = pred.label == "spam"
    p_ham, p_spam = pred.probs.get("ham", 0.0), pred.probs.get("spam", 0.0)
    trace = "".join(f"<span>{ui.esc(k)} {v:.2f} ms</span>" for k, v in pred.stages_ms.items())
    return f"""
    <div class="ns-result {'spam' if spam else 'ham'} ns-brackets{reveal}" style="--i:{index}">
    <div class="head"><span class="mdot" style="background:{color}"></span><b>{ui.esc(name)}</b>{ui.pill(f'loaded · {pred.device}', 'ok')}</div>
    <div class="ns-verdict">{SHIELD_WARN if spam else SHIELD_OK}<span class="lbl">{'SPAM' if spam else 'HAM'}</span></div>
    <div class="ns-conf"><span class="n">{pred.confidence * 100:.1f}%</span><span class="ns-muted">softmax confidence</span></div>
    <div class="ns-probbar" role="img" aria-label="ham {p_ham * 100:.1f} percent, spam {p_spam * 100:.1f} percent"><i class="h" style="width:{p_ham * 100:.2f}%"></i><i class="s" style="width:{p_spam * 100:.2f}%"></i></div>
    <div class="ns-probleg"><span>ham {p_ham * 100:.1f}%</span><span>spam {p_spam * 100:.1f}%</span></div>
    <div class="ns-metarow"><div><div class="k">Latency (this request)</div><div class="v">{pred.latency_ms:.2f} ms</div></div>
    <div><div class="k">Status</div><div class="v">ready</div></div></div>
    <div class="ns-trace">{trace}</div></div>"""


def _agreement(res: dict) -> None:
    s, b = res["scratch"], res["bert"]
    if not s or not b or s.error or b.error:
        ui.note("Agreement analysis needs a successful prediction from both models.", "info")
        return
    agree = s.label == b.label
    lbl = lambda p: p.label.upper()
    verdict = "Both models agree" if agree else "Model disagreement"
    ui.html(f"""
    <div class="ns-agree {'yes' if agree else 'no'} {'ns-reveal' if res.get('fresh') else ''}" style="--i:2">
    <div class="side"><small>Scratch Transformer</small><b>{lbl(s)}</b></div><div class="mid">{'=' if agree else '≠'}</div>
    <div class="side"><small>BERT-Tiny</small><b>{lbl(b)}</b></div><div class="verdict">{verdict}</div></div>""")
    if agree:
        text = (f"Both models labelled this message <b>{lbl(s)}</b> independently, from different tokenizers and different training. "
                "Agreement is reassuring but it is not proof: two models can be wrong in the same way, and without a ground-truth label this app cannot tell.")
    else:
        text = (f"The models produced different labels: Scratch said <b>{lbl(s)}</b> and BERT-Tiny said <b>{lbl(b)}</b>. "
                "Different tokenizers and different starting knowledge make this possible, especially for borderline or unusual wording. "
                "There is no ground-truth label for a typed message, so neither prediction can be declared correct.")
    gap = abs(s.probs.get("spam", 0) - b.probs.get("spam", 0)) * 100
    faster = (config.SCRATCH_NAME, s.latency_ms, b.latency_ms) if s.latency_ms <= b.latency_ms else ("BERT-Tiny", b.latency_ms, s.latency_ms)
    text += (f" Spam probability differs by {gap:.1f} percentage points ({s.probs.get('spam', 0) * 100:.1f}% vs {b.probs.get('spam', 0) * 100:.1f}%). "
             f"For this single request {faster[0]} was faster ({faster[1]:.2f} ms vs {faster[2]:.2f} ms); one measurement is noisy, see the Performance Lab for the averaged benchmark.")
    ui.note(text, "info")


def _tokens_view(res: dict) -> None:
    tk = res.get("tokens") or {}
    if not tk:
        return
    with st.expander("How each model reads this message"):
        if "scratch" in tk:
            sc = tk["scratch"]
            shown = sc["tokens"][:80]
            chips = "".join(f'<span class="ns-tok{" unk" if unk else ""}">{ui.esc(t)}</span>' for t, unk in shown)
            more = f'<span class="ns-muted"> +{len(sc["tokens"]) - 80} more</span>' if len(sc["tokens"]) > 80 else ""
            trunc = " Truncated to the model's limit." if sc["total"] > sc["limit"] else ""
            ui.html(f'<div><b>Scratch tokenizer</b> <span class="ns-muted">· {sc["total"]} tokens (limit {sc["limit"]}) · {sc["unknown"]} unknown (amber) → &lt;UNK&gt;.{trunc}</span></div>'
                    f'<div class="ns-tokens">{chips}{more}</div>')
        if "bert" in tk:
            bt = tk["bert"]
            shown = bt["tokens"][:80]
            chips = "".join(f'<span class="ns-tok v">{ui.esc(t)}</span>' for t in shown)
            more = f'<span class="ns-muted"> +{len(bt["tokens"]) - 80} more</span>' if len(bt["tokens"]) > 80 else ""
            trunc = " Truncated to the model's limit." if bt["total"] > bt["limit"] else ""
            ui.html(f'<div><b>BERT WordPiece tokenizer</b> <span class="ns-muted">· {bt["total"]} tokens incl. [CLS]/[SEP] (limit {bt["limit"]}). "##" marks a word continuation.{trunc}</span></div>'
                    f'<div class="ns-tokens">{chips}{more}</div>')


def render() -> None:
    ui.page_header("Live Spam Detector", "One message goes to both models. Predictions, confidence and latency are computed and measured on this machine, in this request.")

    # Resolve models first (cached after the first load). A missing model never stops the other from running.
    scratch, scratch_err = get_scratch()
    bert, bert_err = get_bert()
    if scratch is None and bert is None:
        ui.setup_required("Models not found", config.missing(["scratch_checkpoint", "scratch_vocab", "bert_model"]),
                          "Neither model could be loaded, so there is nothing to run. No substitute model is used.")
        for err in (scratch_err, bert_err):
            if err and "Missing" not in err and "incomplete" not in err:
                ui.error_box("Load error", err)
        return
    for name, err in ((config.SCRATCH_NAME, scratch_err), (config.BERT_NAME, bert_err)):
        if err:
            ui.note(f"<b>{ui.esc(name)}</b> is unavailable: {ui.esc(err)} The other model still works.")

    with st.container(border=True):
        st.text_area("SMS message", key="msg_input", max_chars=config.MAX_INPUT_CHARS, height=150,
                     placeholder="Paste or type an SMS message…", label_visibility="collapsed")
        b1, b2, _ = st.columns([1.1, 0.8, 3])
        with b1:
            analyze = st.button("Analyze message", type="primary", key="btn_analyze", **ui.stretch_kwargs(st.button))
        with b2:
            st.button("Clear", key="btn_clear", on_click=_clear, **ui.stretch_kwargs(st.button))
        st.caption(f"Up to {config.MAX_INPUT_CHARS:,} characters. Both models truncate to their own token limit "
                   f"({scratch.max_length if scratch else bert.max_length} tokens).")

    with st.expander("Try an example", expanded=not st.session_state.get("det_result")):
        st.caption("Written for this demo, not taken from the test set. The group names describe how the text reads, not a verified label.")
        for group, items in EXAMPLES.items():
            cols = st.columns(len(items))
            for col, (name, text) in zip(cols, items):
                with col:
                    st.button(f"{group}: {name}", key=f"ex_{name}", on_click=_set_example, args=(text,), **ui.stretch_kwargs(st.button))

    if analyze:
        text = st.session_state.get("msg_input", "")[: config.MAX_INPUT_CHARS]
        if not text.strip():
            st.session_state["det_notice"] = "Enter a message first. The input is empty."
            st.session_state.pop("det_result", None)
        else:
            st.session_state.pop("det_notice", None)
            status = st.empty()
            names = {"scratch": config.SCRATCH_NAME, "bert": config.BERT_NAME}

            def on_stage(key: str, state: str, pred) -> None:
                other = "bert" if key == "scratch" else "scratch"
                line = f"<b>{names[key]}</b> · {'running' if state == 'running' else 'done in ' + format(pred.latency_ms, '.2f') + ' ms'}"
                status.markdown(ui.flat(f'<div class="ns-loading"><div class="st">{line}</div></div>'), unsafe_allow_html=True)

            result = analyze_message(text, scratch, bert, on_stage)
            status.empty()
            result["fresh"] = True
            st.session_state["det_result"] = result

    if st.session_state.get("det_notice"):
        ui.note(ui.esc(st.session_state["det_notice"]))

    res = st.session_state.get("det_result")
    if not res:
        ui.empty_state("No analysis yet", "Type a message or pick an example, then choose <b>Analyze message</b>. Results appear here.")
        return

    fresh = bool(res.pop("fresh", False))
    res["fresh"] = fresh
    ui.html(f'<div class="ns-sub ns-rise" style="margin-top:1rem">Analyzed message · <span class="ns-mono">{len(res["text"])} characters</span></div>'
            f'<div class="ns-card" style="margin-bottom:1rem"><span style="line-height:1.55;word-break:break-word">{ui.esc(res["text"])}</span></div>')
    ui.html(f'<div class="ns-grid two">{_model_card("scratch", res["scratch"], config.SCRATCH_NAME, config.COLOR_SCRATCH, scratch_err, 0, fresh)}'
            f'{_model_card("bert", res["bert"], config.BERT_NAME, config.COLOR_BERT, bert_err, 1, fresh)}</div>')
    _agreement(res)
    _tokens_view(res)
    ui.note("<b>About confidence.</b> It is the softmax output for the predicted class. It is not a calibrated probability and not a guarantee of correctness: "
            "a model can be confidently wrong. Latency includes preprocessing, tokenization and the forward pass, after a short warm-up when the models were loaded.", "info")
    res["fresh"] = False  # reruns must not replay the reveal animation
