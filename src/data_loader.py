"""Readers for the notebook's saved files. Everything shown in the dashboards comes from here."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from . import config

CLASSES = ["ham", "spam"]


@dataclass
class Loaded:
    data: Any = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.data is not None


def _mtime(path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


# `stamp` is the file modification time: re-running the notebook invalidates the cache.
@st.cache_data(show_spinner=False)
def _json(path_str: str, stamp: float) -> Loaded:
    from pathlib import Path
    try:
        return Loaded(json.loads(Path(path_str).read_text(encoding="utf-8")))
    except FileNotFoundError:
        return Loaded(error="missing")
    except (OSError, ValueError) as exc:
        return Loaded(error=f"unreadable: {exc}")


@st.cache_data(show_spinner=False)
def _csv(path_str: str, stamp: float) -> Loaded:
    try:
        return Loaded(pd.read_csv(path_str))
    except FileNotFoundError:
        return Loaded(error="missing")
    except Exception as exc:  # noqa: BLE001
        return Loaded(error=f"unreadable: {exc}")


def load(key: str) -> Loaded:
    art = config.ARTIFACTS[key]
    fn = _csv if art.path.suffix == ".csv" else _json
    loaded = fn(str(art.path), _mtime(art.path))
    if key == "test_predictions" and loaded.ok and "text" not in loaded.data.columns and "message" in loaded.data.columns:
        loaded = Loaded(loaded.data.rename(columns={"message": "text"}))  # the notebook export names the column "message"
    return loaded


# --------------------------------------------------------------------------- #
# Metrics
# --------------------------------------------------------------------------- #
METRIC_ROWS = [
    # (column, label, unit kind, higher is better)
    ("Accuracy", "Accuracy", "pct", True),
    ("Macro F1", "Macro-F1", "pct", True),
    ("Macro Precision", "Macro precision", "pct", True),
    ("Macro Recall", "Macro recall", "pct", True),
    ("Spam Precision", "Spam precision", "pct", True),
    ("Spam Recall", "Spam recall", "pct", True),
    ("Average Inference Latency (ms/message)", "Inference latency", "ms", False),
    ("Parameters", "Parameters", "count", False),
    ("Training Time (seconds)", "Training / fine-tuning time", "sec", False),
]


def metrics_frame() -> tuple[pd.DataFrame | None, list[str]]:
    """Two-row metrics table (Scratch, BERT) from experiment_results.json, cross-checked with the CSV."""
    warnings: list[str] = []
    exp, comp = load("experiment_results"), load("comparison_results")
    frame = None
    if exp.ok and exp.data.get("test_metrics"):
        frame = pd.DataFrame(exp.data["test_metrics"])
    elif comp.ok:
        frame = comp.data.copy()
    if frame is None or len(frame) < 2:
        return None, warnings
    if exp.ok and comp.ok and exp.data.get("test_metrics"):
        a = pd.DataFrame(exp.data["test_metrics"]).set_index("Model")
        b = comp.data.set_index("Model")
        shared = [c for c in a.columns if c in b.columns and c != "Model"]
        try:
            if not np.allclose(a.loc[b.index, shared].astype(float).to_numpy(), b[shared].astype(float).to_numpy(), atol=1e-9):
                warnings.append("comparison_results.csv and experiment_results.json contain different numbers. "
                                "They were probably written by different notebook runs; the JSON values are shown.")
        except (KeyError, ValueError):
            warnings.append("comparison_results.csv could not be compared with experiment_results.json.")
    frame = frame.reset_index(drop=True)
    return frame, warnings


def split_pair(frame: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """(scratch_row, bert_row) regardless of row order."""
    names = frame["Model"].str.lower()
    scratch = frame[names.str.contains("scratch")].iloc[0]
    bert = frame[names.str.contains("bert")].iloc[0]
    return scratch, bert


# --------------------------------------------------------------------------- #
# Test predictions: validation, confusion matrices, error categories
# --------------------------------------------------------------------------- #
PRED_COLUMNS = ["text", "true_label", "scratch_prediction", "bert_prediction"]


def check_test_predictions(df: pd.DataFrame, exp: dict | None) -> list[str]:
    """Return problems that make the file unsafe to present as this run's results."""
    problems: list[str] = []
    absent = [c for c in PRED_COLUMNS if c not in df.columns]
    if absent:
        return [f"test_predictions.csv is missing columns: {', '.join(absent)}."]
    for col in PRED_COLUMNS[1:]:
        if not set(df[col].unique()) <= set(CLASSES):
            problems.append(f"Column '{col}' contains labels other than ham/spam.")
    if problems or not exp:
        return problems
    expected = exp.get("split", {}).get("test_count")
    if expected and len(df) != expected:
        problems.append(f"test_predictions.csv has {len(df):,} rows but experiment_results.json reports {expected:,} test messages.")
    for col, name in (("scratch_prediction", "scratch"), ("bert_prediction", "bert")):
        try:
            recorded = float(next(m["Accuracy"] for m in exp["test_metrics"] if name in str(m["Model"]).lower()))
        except (KeyError, StopIteration, TypeError, ValueError):
            continue
        measured = float((df[col] == df["true_label"]).mean())
        if abs(measured - recorded) > 1e-6:
            problems.append(f"Accuracy computed from test_predictions.csv ({measured:.4f}, {col.split('_')[0]}) "
                            f"differs from experiment_results.json ({recorded:.4f}). The files come from different runs.")
    return problems


def confusion(df: pd.DataFrame, pred_col: str) -> np.ndarray:
    """[[ham→ham, ham→spam], [spam→ham, spam→spam]] (rows = true class)."""
    out = np.zeros((2, 2), dtype=int)
    for t, p in zip(df["true_label"], df[pred_col]):
        out[CLASSES.index(t), CLASSES.index(p)] += 1
    return out


ERROR_CATEGORIES = ["Both correct", "Only Scratch wrong", "Only BERT wrong", "Both wrong"]


def add_error_category(df: pd.DataFrame) -> pd.DataFrame:
    s_ok = df["scratch_prediction"] == df["true_label"]
    b_ok = df["bert_prediction"] == df["true_label"]
    cat = np.select([s_ok & b_ok, ~s_ok & b_ok, s_ok & ~b_ok], ERROR_CATEGORIES[:3], default=ERROR_CATEGORIES[3])
    return df.assign(category=cat)


# --------------------------------------------------------------------------- #
# Dataset splits
# --------------------------------------------------------------------------- #
def class_weights(train_counts: dict[str, int]) -> dict[str, float]:
    """The notebook's formula: n_samples / (n_classes * class_count), from the training split."""
    n = sum(train_counts.values())
    return {c: n / (2.0 * max(train_counts.get(c, 0), 1)) for c in CLASSES}


# --------------------------------------------------------------------------- #
# Model configs (for the Architecture page; no model is instantiated here)
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner=False)
def _scratch_cfg(path_str: str, stamp: float) -> Loaded:
    try:
        import torch

        checkpoint = torch.load(path_str, map_location="cpu", weights_only=True)
        return Loaded(dict(checkpoint["config"]))
    except FileNotFoundError:
        return Loaded(error="missing")
    except Exception as exc:  # noqa: BLE001
        return Loaded(error=f"unreadable: {exc}")


def scratch_config() -> Loaded:
    path = config.ARTIFACTS["scratch_checkpoint"].path
    return _scratch_cfg(str(path), _mtime(path))


def bert_config() -> Loaded:
    path = config.BERT_DIR / "config.json"
    return _json(str(path), _mtime(path))


def bert_param_breakdown(cfg: dict) -> dict[str, int] | None:
    """Parameter count per BERT component from config.json (None if keys are missing)."""
    try:
        h, ff, n = cfg["hidden_size"], cfg["intermediate_size"], cfg["num_hidden_layers"]
        v, p, t = cfg["vocab_size"], cfg["max_position_embeddings"], cfg["type_vocab_size"]
    except KeyError:
        return None
    attention = 4 * (h * h + h)
    return {
        "Embeddings": (v + p + t) * h + 2 * h,
        "Self-attention": n * attention,
        "Feed-forward": n * ((h * ff + ff) + (ff * h + h)),
        "Layer norm": n * 2 * (2 * h),
        "Pooler": h * h + h,
        "Classifier head": h * 2 + 2,
    }


def check_history(hist: dict, exp: dict | None) -> list[str]:
    """Flag a training_history.json that was written by a different notebook run than experiment_results.json."""
    problems: list[str] = []
    for key in ("scratch_transformer", "bert_tiny"):
        if not isinstance(hist.get(key), dict) or not hist[key].get("train_loss"):
            problems.append(f"training_history.json has no usable '{key}' entry.")
    if problems or not exp:
        return problems
    pairs = (("scratch_transformer", exp.get("scratch_model", {}), "training_time_seconds", "Scratch Transformer"),
             ("bert_tiny", exp.get("pretrained_model", {}), "fine_tuning_time_seconds", "BERT-Tiny"))
    for key, rec, time_key, name in pairs:
        h = hist[key]
        if rec.get("best_epoch") is not None and h.get("best_epoch") is not None and int(rec["best_epoch"]) != int(h["best_epoch"]):
            problems.append(f"{name}: best epoch is {h['best_epoch']} in training_history.json but {rec['best_epoch']} in experiment_results.json.")
        if h.get("training_time_seconds") is not None and rec.get(time_key) is not None \
                and abs(float(h["training_time_seconds"]) - float(rec[time_key])) > 1e-6 * max(1.0, float(rec[time_key])):
            problems.append(f"{name}: training time is {h['training_time_seconds']:.1f} s in training_history.json but {rec[time_key]:.1f} s in experiment_results.json.")
    return problems
