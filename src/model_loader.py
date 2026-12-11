"""Artifact validation and cached model loading (no training, no network)."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any

import streamlit as st
import torch

from . import config
from .scratch_model import ScratchTransformerClassifier

LABELS = ("ham", "spam")


class ArtifactError(RuntimeError):
    """A required artifact is missing, corrupted or inconsistent."""


@dataclass
class ModelBundle:
    key: str
    name: str
    model: Any
    device: torch.device
    labels: dict[int, str]
    max_length: int
    param_count: int
    load_seconds: float
    vocab: dict[str, int] | None = None
    tokenizer: Any = None
    config: dict = field(default_factory=dict)


def select_device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def _read_json(path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ArtifactError(f"{path.name} could not be read ({exc}).") from exc


def _warm_up(bundle: ModelBundle) -> None:
    """Run a few throwaway inferences so the first real request is not a cold start."""
    from .inference import predict  # local import avoids a circular dependency

    for _ in range(3):
        predict(bundle, "warm up")


# Exceptions raised inside a cache_resource function are not cached, so a user who
# fixes a missing file only needs to rerun the app to retry the load.
@st.cache_resource(show_spinner="Loading Scratch Transformer from local artifacts…")
def _load_scratch() -> ModelBundle:
    ckpt_path = config.ARTIFACTS["scratch_checkpoint"].path
    vocab_path = config.ARTIFACTS["scratch_vocab"].path
    absent = [a for a in (config.ARTIFACTS["scratch_checkpoint"], config.ARTIFACTS["scratch_vocab"]) if not a.exists]
    if absent:
        raise ArtifactError("Missing " + ", ".join(a.rel for a in absent))

    started = time.perf_counter()
    device = select_device()
    try:
        # weights_only=True: the checkpoint holds tensors and plain dicts, so the
        # restricted unpickler is enough and cannot execute arbitrary code.
        checkpoint = torch.load(ckpt_path, map_location="cpu", weights_only=True)
        cfg = dict(checkpoint["config"])
        state = checkpoint["model_state_dict"]
    except Exception as exc:  # noqa: BLE001 - any failure means a bad checkpoint
        raise ArtifactError(f"{ckpt_path.name} is corrupted or not a NEURO//SCAN checkpoint ({exc}).") from exc

    vocab = _read_json(vocab_path)
    if not isinstance(vocab, dict) or not vocab:
        raise ArtifactError("scratch_vocab.json is empty or malformed.")
    if len(vocab) != int(cfg["vocab_size"]):
        raise ArtifactError(
            f"Vocabulary has {len(vocab)} entries but the checkpoint expects {cfg['vocab_size']}. "
            "They come from different notebook runs."
        )

    model = ScratchTransformerClassifier(
        vocab_size=cfg["vocab_size"], d_model=cfg["d_model"], num_heads=cfg["num_heads"],
        num_layers=cfg["num_layers"], ff_dim=cfg["ff_dim"], max_length=cfg["max_length"],
        dropout=cfg["dropout"],
    )
    try:
        model.load_state_dict(state, strict=True)
    except RuntimeError as exc:
        raise ArtifactError(f"Checkpoint weights do not match the Scratch Transformer architecture: {exc}") from exc
    model.to(device).eval()

    labels = {int(i): str(name) for name, i in cfg["labels"].items()}
    bundle = ModelBundle(
        key="scratch", name=config.SCRATCH_NAME, model=model, device=device, labels=labels,
        max_length=int(cfg["max_length"]), param_count=sum(p.numel() for p in model.parameters()),
        load_seconds=0.0, vocab=vocab, config=cfg,
    )
    _warm_up(bundle)
    bundle.load_seconds = time.perf_counter() - started
    return bundle


@st.cache_resource(show_spinner="Loading fine-tuned BERT-Tiny from local artifacts…")
def _load_bert() -> ModelBundle:
    gaps = config.bert_missing_files()
    if gaps:
        raise ArtifactError("artifacts/bert_tiny is incomplete: missing " + ", ".join(gaps))

    from transformers import AutoModelForSequenceClassification, AutoTokenizer  # heavy import, load lazily

    started = time.perf_counter()
    device = select_device()
    try:
        # local_files_only=True: never contact the Hugging Face Hub.
        tokenizer = AutoTokenizer.from_pretrained(str(config.BERT_DIR), local_files_only=True)
        model = AutoModelForSequenceClassification.from_pretrained(str(config.BERT_DIR), local_files_only=True)
    except Exception as exc:  # noqa: BLE001
        raise ArtifactError(f"artifacts/bert_tiny could not be loaded ({exc}).") from exc
    model.to(device).eval()

    labels = {int(i): str(n).lower() for i, n in model.config.id2label.items()}
    if set(labels.values()) != set(LABELS):
        mapping_path = config.ARTIFACTS["label_mapping"].path
        if not mapping_path.is_file():
            raise ArtifactError("The saved BERT config has no ham/spam label names and label_mapping.json is missing.")
        saved = _read_json(mapping_path).get("id_to_label", {})
        labels = {int(i): str(n).lower() for i, n in saved.items()}
        if set(labels.values()) != set(LABELS):
            raise ArtifactError("label_mapping.json does not describe a ham/spam classifier.")

    max_length = 100
    exp_path = config.ARTIFACTS["experiment_results"].path
    if exp_path.is_file():
        try:
            max_length = int(_read_json(exp_path)["pretrained_model"]["max_length"])
        except (KeyError, TypeError, ValueError, ArtifactError):
            pass

    bundle = ModelBundle(
        key="bert", name=config.BERT_NAME, model=model, device=device, labels=labels, max_length=max_length,
        param_count=sum(p.numel() for p in model.parameters()), load_seconds=0.0,
        tokenizer=tokenizer, config=model.config.to_dict(),
    )
    _warm_up(bundle)
    bundle.load_seconds = time.perf_counter() - started
    return bundle


def _safe(loader) -> tuple[ModelBundle | None, str | None]:
    try:
        return loader(), None
    except ArtifactError as exc:
        return None, str(exc)
    except Exception as exc:  # noqa: BLE001 - never crash the app because of a model
        return None, f"Unexpected error while loading: {exc}"


def get_scratch() -> tuple[ModelBundle | None, str | None]:
    return _safe(_load_scratch)


def get_bert() -> tuple[ModelBundle | None, str | None]:
    return _safe(_load_bert)
