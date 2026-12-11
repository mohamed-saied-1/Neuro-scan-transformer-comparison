"""Project paths, constants and the registry of artifacts the app depends on."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# src/config.py -> project root is one level above src/.
BASE_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = BASE_DIR / "artifacts"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

APP_NAME = "NEURO//SCAN"
APP_TAGLINE = "Transformer Intelligence & Spam Detection Laboratory"
UCI_URL = "https://archive.ics.uci.edu/dataset/228/sms"
MAX_INPUT_CHARS = 1000

# Model identity colours (used consistently across charts and cards).
COLOR_SCRATCH = "#00D4FF"
COLOR_BERT = "#8B5CF6"
COLOR_HAM = "#22C55E"
COLOR_SPAM = "#F43F5E"

SCRATCH_NAME = "Scratch Transformer"
BERT_NAME = "Pretrained BERT-Tiny"

BERT_DIR = ARTIFACTS_DIR / "bert_tiny"
BERT_WEIGHT_FILES = ("model.safetensors", "pytorch_model.bin")
BERT_TOKENIZER_FILES = ("vocab.txt", "tokenizer.json")


def bert_missing_files() -> list[str]:
    """Names of the files missing from artifacts/bert_tiny (empty list = complete)."""
    if not BERT_DIR.is_dir():
        return ["artifacts/bert_tiny/ (folder)"]
    missing = []
    if not (BERT_DIR / "config.json").is_file():
        missing.append("config.json")
    if not any((BERT_DIR / n).is_file() for n in BERT_WEIGHT_FILES):
        missing.append("model.safetensors")
    if not any((BERT_DIR / n).is_file() for n in BERT_TOKENIZER_FILES):
        missing.append("tokenizer files (vocab.txt / tokenizer.json)")
    return missing


@dataclass(frozen=True)
class Artifact:
    key: str
    label: str
    path: Path
    used_by: str
    how_to_generate: str

    @property
    def rel(self) -> str:
        return self.path.relative_to(BASE_DIR).as_posix()

    @property
    def exists(self) -> bool:
        if self.key == "bert_model":
            return not bert_missing_files()
        return self.path.is_file()


_NB = "NLP_Transformer_Comparison.ipynb"
_EXPORT = f"Run the 'NEURO//SCAN exports' cell added after section 14 of {_NB}."
ARTIFACTS: dict[str, Artifact] = {
    a.key: a
    for a in [
        Artifact("scratch_checkpoint", "Scratch checkpoint", ARTIFACTS_DIR / "scratch_transformer.pth",
                 "Live detector", f"Run {_NB} through section 6 ('Save the best scratch checkpoint')."),
        Artifact("scratch_vocab", "Scratch vocabulary", ARTIFACTS_DIR / "scratch_vocab.json",
                 "Live detector", f"Run {_NB} through section 6 or section 14."),
        Artifact("bert_model", "Fine-tuned BERT-Tiny folder", BERT_DIR,
                 "Live detector", f"Run {_NB} through section 8 ('Save the fine-tuned BERT model and its tokenizer')."),
        Artifact("experiment_results", "Experiment results", ARTIFACTS_DIR / "experiment_results.json",
                 "Overview, Performance Lab, Methodology", f"Run section 14 of {_NB}."),
        Artifact("comparison_results", "Comparison table", ARTIFACTS_DIR / "comparison_results.csv",
                 "Performance Lab", f"Run section 11 of {_NB}."),
        Artifact("label_mapping", "Label mapping", ARTIFACTS_DIR / "label_mapping.json",
                 "Methodology", f"Run section 14 of {_NB}."),
        Artifact("splits", "Dataset split file", PROCESSED_DIR / "sms_spam_splits.csv",
                 "Dataset charts", f"Run section 3 of {_NB} ('Save the exact split assignment')."),
        Artifact("test_predictions", "Test-set predictions", ARTIFACTS_DIR / "test_predictions.csv",
                 "Confusion matrices, error analysis", _EXPORT),
        Artifact("training_history", "Training history", ARTIFACTS_DIR / "training_history.json",
                 "Training curves", _EXPORT),
        Artifact("dataset_stats", "Dataset statistics", ARTIFACTS_DIR / "dataset_stats.json",
                 "Methodology (raw message count)", _EXPORT),
    ]
}


def missing(keys: list[str]) -> list[Artifact]:
    return [ARTIFACTS[k] for k in keys if not ARTIFACTS[k].exists]
