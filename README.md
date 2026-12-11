<div align="center">

# NEURO//SCAN
### A comparative study of Transformer architectures for SMS spam detection

**From-scratch PyTorch Transformer** × **Fine-tuned BERT-Tiny**  
An interactive Streamlit lab for transparent NLP experimentation, evaluation, and side-by-side inference.

[![CI](https://github.com/mohamed-saied-1/neuro-scan-transformer-comparison/actions/workflows/ci.yml/badge.svg)](https://github.com/mohamed-saied-1/neuro-scan-transformer-comparison/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.x-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Hugging%20Face](https://img.shields.io/badge/Transformers-Hugging%20Face-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Task](https://img.shields.io/badge/Task-Text%20Classification-7C3AED)](https://en.wikipedia.org/wiki/Statistical_classification)
[![Dataset](https://img.shields.io/badge/Dataset-UCI%20SMS%20Spam-0EA5E9)](https://archive.ics.uci.edu/dataset/228/sms+spam+collection)

</div>

---

## Overview

NEURO//SCAN is an interactive NLP project that compares two fundamentally different approaches to SMS spam classification:

- **Model A — Scratch Transformer:** an encoder-only Transformer implemented in PyTorch with randomly initialized weights and manually implemented scaled dot-product multi-head self-attention.
- **Model B — BERT-Tiny:** the pretrained `google/bert_uncased_L-2_H-128_A-2` checkpoint, fine-tuned for binary spam classification.

Both models are evaluated on the **same stratified held-out test set**. The Streamlit application lets you submit one message to both models, inspect their predictions and confidence scores, compare inference latency, and explore the experiment's evaluation and architecture.

> **Reproducibility note:** benchmark numbers are read from the experiment artifacts (especially `artifacts/experiment_results.json` and `artifacts/comparison_results.csv`). Screenshots in this README are interface previews captured during an earlier local run; values visible inside those screenshots are not a substitute for the current artifact files.

## Interface preview

<table>
  <tr>
    <td width="50%"><img src="docs/assets/01-overview.png" alt="NEURO-SCAN overview dashboard" width="100%"><p align="center"><strong>Overview dashboard</strong></p></td>
    <td width="50%"><img src="docs/assets/02-live-detector.png" alt="Live spam detector" width="100%"><p align="center"><strong>Live detector</strong></p></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/assets/03-live-comparison.png" alt="Side-by-side model predictions" width="100%"><p align="center"><strong>Side-by-side inference</strong></p></td>
    <td width="50%"><img src="docs/assets/04-performance-lab.png" alt="Performance lab metrics dashboard" width="100%"><p align="center"><strong>Performance lab</strong></p></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/assets/05-scratch-architecture.png" alt="Scratch Transformer architecture visualization" width="100%"><p align="center"><strong>Scratch Transformer architecture</strong></p></td>
    <td width="50%"><img src="docs/assets/06-bert-architecture.png" alt="BERT-Tiny architecture visualization" width="100%"><p align="center"><strong>Pretrained BERT-Tiny architecture</strong></p></td>
  </tr>
</table>

## What the application includes

| Area | Capabilities |
|---|---|
| **Overview** | Experiment summary, high-level model comparison, and quick access to the live detector. |
| **Live Detector** | Submit one SMS to both models; inspect label, confidence, latency, and model agreement. |
| **Performance Lab** | Compare Accuracy, Macro-F1, inference latency, parameter counts, and available confusion-matrix/training visualizations. |
| **Model Architecture** | Explore the Scratch Transformer and BERT-Tiny components and configuration. |
| **Dataset & Methodology** | Review dataset provenance, preprocessing, class balance, and split methodology. |

## Model comparison

| Property | Model A: Scratch Transformer | Model B: BERT-Tiny |
|---|---:|---:|
| Initialization | Random | Pretrained checkpoint, then fine-tuned |
| Encoder layers | 2 | 2 |
| Hidden / embedding size | 64 | 128 |
| Attention heads | 4 | 2 |
| Feed-forward dimension | 256 | 512 |
| Tokenization | Project regex tokenizer | BERT WordPiece tokenizer |
| Vocabulary size | 7,197 (train-derived) | 30,522 (checkpoint vocabulary) |
| Sequence limit used by the scratch model | 100 tokens | Tokenizer-managed truncation |
| Pooling / classification input | Masked mean pooling | BERT `[CLS]` pooler output |
| Trainable parameters | **560,706** | **4,386,178** |

### Scratch Transformer

The custom model is an encoder-only Transformer. Its attention path is implemented directly with learned query, key, and value projections and scaled dot-product attention. It does not use `nn.MultiheadAttention` or a ready-made Transformer encoder block.

Core components:

1. Regex-based tokenization and a vocabulary built from training messages only.
2. Token embeddings plus sinusoidal positional encoding.
3. Two encoder blocks with four attention heads each.
4. Padding-aware attention masking, residual connections, and LayerNorm.
5. A position-wise feed-forward network (`64 → 256 → 64`).
6. Masked mean pooling followed by a two-class linear output layer.

### Fine-tuned BERT-Tiny

The pretrained branch uses the Hugging Face checkpoint [`google/bert_uncased_L-2_H-128_A-2`](https://huggingface.co/google/bert_uncased_L-2_H-128_A-2). Its WordPiece tokenizer maps text to the checkpoint's vocabulary. The classification model uses the final `[CLS]` representation through BERT's pooler and a two-class classification head. The model is fine-tuned for the same `ham` / `spam` labels.

## Dataset and experimental protocol

**Dataset:** [UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) — a public corpus of SMS messages labelled as `ham` or `spam`.

| Item | Value |
|---|---:|
| Original messages | 5,574 |
| Rows after duplicate cleanup | 5,160 |
| Training split | 3,612 (70%) |
| Validation split | 516 (10%) |
| Held-out test split | 1,032 (20%) |
| Split strategy | Stratified |
| Random seed | 42 |
| Text normalization | Lowercase + whitespace normalization |

Punctuation, digits, and URLs are retained during text normalization. The scratch vocabulary is learned from the training split only. Class weights for the scratch classifier are calculated from the training split only. The two models use the same labelled test examples for evaluation.

The dataset is made available by the UCI Machine Learning Repository under **CC BY 4.0**. Please retain attribution to the UCI dataset source when redistributing the dataset or derived copies. The dataset itself is not required for live inference when the model artifacts are present.

## Evaluation

The experiment reports classification quality and operational cost together:

- **Accuracy** — overall fraction of correct predictions.
- **Macro-F1** — unweighted mean of the per-class F1 scores, useful when class frequencies differ.
- **Precision and Recall** — class-level error behaviour.
- **Confusion matrix** — true versus predicted labels.
- **Inference latency** — average time per message under the measured benchmark setup.
- **Parameter count** — model size in trainable parameters.
- **Training / fine-tuning time** — reported when recorded by the notebook run.

Use the saved experiment files as the source of truth. Do not copy benchmark values from the preview screenshots into a report; screenshots show a past UI state.

## Architecture at a glance

```mermaid
flowchart LR
    A[SMS message] --> B[Lowercase + whitespace normalization]
    B --> C1[Scratch regex tokenizer]
    B --> C2[BERT WordPiece tokenizer]
    C1 --> D1[Scratch Transformer]
    C2 --> D2[Fine-tuned BERT-Tiny]
    D1 --> E1[Masked mean pooling]
    D2 --> E2[CLS pooler]
    E1 --> F1[HAM / SPAM]
    E2 --> F2[HAM / SPAM]
    F1 --> G[Side-by-side results]
    F2 --> G
    G --> H[Metrics, latency, and visualizations]
```

For the expanded design, see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/mohamed-saied-1/neuro-scan-transformer-comparison.git
cd neuro-scan-transformer-comparison
```

### 2. Create an environment and install dependencies

**Windows PowerShell:**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Launch the app

```powershell
streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`).

> **Artifacts:** the application expects the trained model files and experiment metadata under `artifacts/`. The repository preparation script copies the relevant files found in the local project. Before publishing, check its report and make sure the required checkpoints are present. Do not commit private credentials, `.env` files, or Streamlit secrets.

## Repository layout

```text
NEURO-SCAN/
├── app.py
├── src/                         # Streamlit pages, model loading, and inference
├── assets/                      # Application artwork and static assets
├── artifacts/                   # Model checkpoints and experiment outputs
│   ├── bert_tiny/
│   ├── scratch_transformer.pth
│   ├── scratch_vocab.json
│   ├── experiment_results.json
│   └── comparison_results.csv
├── data/                        # Prepared dataset files, if included
├── docs/
│   ├── ARCHITECTURE.md
│   └── assets/                   # README screenshots
├── .github/                     # CI, issue forms, and Dependabot
├── .githooks/                   # Conventional commit message hook
├── .pre-commit-config.yaml
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Engineering quality gates

This repository includes several layers of checks to keep contributions consistent:

- **Pre-commit hooks:** whitespace, file endings, YAML/JSON/TOML validity, merge-conflict markers, private-key detection, large-file checks, Ruff linting, and formatting checks.
- **Git commit-msg hook:** validates Conventional Commit-style messages.
- **GitHub Actions:** runs Python syntax checks, linting, and available tests on pushes and pull requests.
- **Dependabot:** checks Python and GitHub Actions dependencies weekly.
- **Issue and pull-request templates:** guide bug reports, feature requests, and code reviews.

Install the local hooks after cloning:

```powershell
pip install -r requirements-dev.txt
pre-commit install
pre-commit run --all-files
git config core.hooksPath .githooks
```

## Reproducibility checklist

- [ ] Both models use the same train / validation / test partition.
- [ ] The test set is not used for model selection.
- [ ] The scratch vocabulary is built from training text only.
- [ ] The scratch model uses randomly initialized parameters.
- [ ] BERT-Tiny is fine-tuned from the documented checkpoint.
- [ ] Evaluation metrics are generated from the saved held-out predictions.
- [ ] Latency is measured with a clearly stated device and benchmark procedure.
- [ ] The published artifacts correspond to one consistent experiment run.

## Dataset and model references

- **Dataset:** [UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection)
- **Pretrained model:** [Google BERT-Tiny checkpoint](https://huggingface.co/google/bert_uncased_L-2_H-128_A-2)
- **Frameworks:** [PyTorch](https://pytorch.org/), [Hugging Face Transformers](https://huggingface.co/docs/transformers), [Streamlit](https://docs.streamlit.io/)

## Limitations

This is an academic comparison on one public SMS dataset, not a production spam-filtering service. Dataset-specific results may not generalize to other languages, message channels, or modern spam campaigns. Confidence scores are model outputs and should not be interpreted as calibrated probabilities unless calibration has been evaluated separately. Latency depends on hardware, warm-up, batch size, and measurement procedure.

---

<div align="center">

**NEURO//SCAN — inspect the models, compare the evidence, and understand the trade-offs.**

</div>
