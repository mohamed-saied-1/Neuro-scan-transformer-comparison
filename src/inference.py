"""Single-message inference with measured latency (tokenization included)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import torch

from .model_loader import ModelBundle
from .scratch_model import UNK_ID, encode_scratch_text, prepare_text, tokenize_text


@dataclass
class ModelPrediction:
    key: str
    label: str = ""
    confidence: float = 0.0
    probs: dict[str, float] = field(default_factory=dict)  # softmax probability per label
    latency_ms: float = 0.0  # preprocessing + tokenization + forward pass + softmax
    stages_ms: dict[str, float] = field(default_factory=dict)
    device: str = "cpu"
    error: str | None = None


def _sync(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.synchronize()


def _finish(bundle: ModelBundle, logits: torch.Tensor):
    probabilities = torch.softmax(logits, dim=1)[0]
    predicted_id = int(torch.argmax(probabilities).item())
    probs = {bundle.labels[i]: float(p) for i, p in enumerate(probabilities.tolist())}
    return bundle.labels[predicted_id], float(probabilities[predicted_id].item()), probs


def predict_scratch(bundle: ModelBundle, text: str) -> ModelPrediction:
    device = bundle.device
    _sync(device)
    t0 = time.perf_counter()
    prepared = prepare_text(text)
    ids, mask = encode_scratch_text(prepared, bundle.vocab, bundle.max_length)
    input_ids = torch.tensor([ids], dtype=torch.long, device=device)
    attention_mask = torch.tensor([mask], dtype=torch.long, device=device)
    t1 = time.perf_counter()
    with torch.inference_mode():
        logits = bundle.model(input_ids, attention_mask)
        label, confidence, probs = _finish(bundle, logits)
    _sync(device)
    t2 = time.perf_counter()
    return ModelPrediction(
        key=bundle.key, label=label, confidence=confidence, probs=probs, device=device.type,
        latency_ms=(t2 - t0) * 1000,
        stages_ms={"Preprocess + tokenize": (t1 - t0) * 1000, "Forward + softmax": (t2 - t1) * 1000},
    )


def predict_bert(bundle: ModelBundle, text: str) -> ModelPrediction:
    device = bundle.device
    _sync(device)
    t0 = time.perf_counter()
    encoded = bundle.tokenizer(
        prepare_text(text), padding="max_length", truncation=True,
        max_length=bundle.max_length, return_tensors="pt",
    )
    # Same inputs the notebook used for training/evaluation (token_type_ids are all zeros).
    input_ids = encoded["input_ids"].to(device)
    attention_mask = encoded["attention_mask"].to(device)
    t1 = time.perf_counter()
    with torch.inference_mode():
        logits = bundle.model(input_ids=input_ids, attention_mask=attention_mask).logits
        label, confidence, probs = _finish(bundle, logits)
    _sync(device)
    t2 = time.perf_counter()
    return ModelPrediction(
        key=bundle.key, label=label, confidence=confidence, probs=probs, device=device.type,
        latency_ms=(t2 - t0) * 1000,
        stages_ms={"Preprocess + tokenize": (t1 - t0) * 1000, "Forward + softmax": (t2 - t1) * 1000},
    )


def predict(bundle: ModelBundle, text: str) -> ModelPrediction:
    """Run one model; failures are returned, not raised, so the other model still runs."""
    try:
        return predict_scratch(bundle, text) if bundle.key == "scratch" else predict_bert(bundle, text)
    except Exception as exc:  # noqa: BLE001
        return ModelPrediction(key=bundle.key, error=f"Inference failed: {exc}")


def describe_tokens(text: str, scratch: ModelBundle | None, bert: ModelBundle | None) -> dict:
    """How each tokenizer sees the same message (display only, not part of latency)."""
    out: dict = {}
    if scratch is not None:
        tokens = tokenize_text(text)
        out["scratch"] = {
            "tokens": [(t, scratch.vocab.get(t, UNK_ID) == UNK_ID) for t in tokens],
            "total": len(tokens), "limit": scratch.max_length,
            "unknown": sum(1 for t in tokens if scratch.vocab.get(t, UNK_ID) == UNK_ID),
        }
    if bert is not None:
        pieces = bert.tokenizer.tokenize(prepare_text(text))
        # [CLS] and [SEP] take two of the available positions.
        out["bert"] = {"tokens": pieces, "total": len(pieces) + 2, "limit": bert.max_length}
    return out


def analyze_message(text: str, scratch: ModelBundle | None, bert: ModelBundle | None, on_stage=None) -> dict:
    """Pass the identical message to every available model. `on_stage(key, state)` reports real progress."""
    result: dict = {"text": text, "scratch": None, "bert": None, "tokens": {}}
    for key, bundle in (("scratch", scratch), ("bert", bert)):
        if bundle is None:
            continue
        if on_stage:
            on_stage(key, "running", None)
        result[key] = predict(bundle, text)
        if on_stage:
            on_stage(key, "done", result[key])
    try:
        result["tokens"] = describe_tokens(text, scratch, bert)
    except Exception:  # noqa: BLE001 - token view is optional
        result["tokens"] = {}
    return result
