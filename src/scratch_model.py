"""Scratch Transformer — architecture and preprocessing copied from the notebook.

The classes below reproduce the notebook's SinusoidalPositionalEncoding,
ManualMultiHeadAttention, TransformerEncoderBlock and ScratchTransformerClassifier
operation-for-operation, with identical attribute names, so that
`scratch_transformer.pth` loads with `strict=True`.  Do not "simplify" them.
"""
from __future__ import annotations

import math
import re

import torch
import torch.nn as nn

PAD_ID = 0
UNK_ID = 1


# --------------------------------------------------------------------------- #
# Text preparation (notebook sections 3-4)
# --------------------------------------------------------------------------- #
def prepare_text(text: str) -> str:
    """Normalize casing and whitespace without deleting useful message signals."""
    text = str(text).lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize_text(text: str) -> list[str]:
    """Word-and-punctuation tokenizer used by the scratch model."""
    return re.findall(r"\w+|[^\w\s]", prepare_text(text), flags=re.UNICODE)


def encode_scratch_text(text: str, vocab: dict[str, int], max_length: int):
    """Convert one message to fixed-length token IDs and an attention mask."""
    tokens = tokenize_text(text)
    token_ids = [vocab.get(token, UNK_ID) for token in tokens]
    if len(token_ids) == 0:
        token_ids = [UNK_ID]
    token_ids = token_ids[:max_length]
    attention_mask = [1] * len(token_ids)
    padding_length = max_length - len(token_ids)
    token_ids += [PAD_ID] * padding_length
    attention_mask += [0] * padding_length
    return token_ids, attention_mask


# --------------------------------------------------------------------------- #
# Architecture (notebook section 5)
# --------------------------------------------------------------------------- #
class SinusoidalPositionalEncoding(nn.Module):
    """Add fixed sine/cosine position information to token embeddings."""

    def __init__(self, d_model, max_length, dropout=0.1):
        super().__init__()
        position = torch.arange(max_length, dtype=torch.float32).unsqueeze(1)
        div_term = torch.exp(
            torch.arange(0, d_model, 2, dtype=torch.float32)
            * (-math.log(10000.0) / d_model)
        )

        position_encoding = torch.zeros(max_length, d_model)
        position_encoding[:, 0::2] = torch.sin(position * div_term)
        position_encoding[:, 1::2] = torch.cos(position * div_term[: position_encoding[:, 1::2].shape[1]])

        self.register_buffer("position_encoding", position_encoding.unsqueeze(0))
        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        x = x + self.position_encoding[:, :x.size(1), :]
        return self.dropout(x)


class ManualMultiHeadAttention(nn.Module):
    """Multi-head self-attention written with basic PyTorch operations."""

    def __init__(self, d_model, num_heads, dropout=0.1):
        super().__init__()
        if d_model % num_heads != 0:
            raise ValueError("d_model must be divisible by num_heads")

        self.d_model = d_model
        self.num_heads = num_heads
        self.head_dim = d_model // num_heads

        # Learnable projections for Query, Key, and Value.
        self.query = nn.Linear(d_model, d_model)
        self.key = nn.Linear(d_model, d_model)
        self.value = nn.Linear(d_model, d_model)
        self.output = nn.Linear(d_model, d_model)
        self.attention_dropout = nn.Dropout(dropout)

    def forward(self, x, attention_mask):
        batch_size, sequence_length, _ = x.shape

        # Project and split into multiple heads: [batch, heads, length, head_dim].
        q = self.query(x).view(batch_size, sequence_length, self.num_heads, self.head_dim).transpose(1, 2)
        k = self.key(x).view(batch_size, sequence_length, self.num_heads, self.head_dim).transpose(1, 2)
        v = self.value(x).view(batch_size, sequence_length, self.num_heads, self.head_dim).transpose(1, 2)

        # Scaled dot-product attention: Q * K^T / sqrt(head_dim).
        scores = torch.matmul(q, k.transpose(-2, -1)) / math.sqrt(self.head_dim)

        # Mask PAD positions as keys before softmax.
        key_mask = attention_mask[:, None, None, :].bool()
        scores = scores.masked_fill(~key_mask, torch.finfo(scores.dtype).min)

        attention_weights = torch.softmax(scores, dim=-1)
        attention_weights = self.attention_dropout(attention_weights)

        # Weighted sum of values, then join all heads.
        context = torch.matmul(attention_weights, v)
        context = context.transpose(1, 2).contiguous().view(
            batch_size, sequence_length, self.d_model
        )
        return self.output(context)


class TransformerEncoderBlock(nn.Module):
    """One Encoder block: attention, then feed-forward, with Add & Norm."""

    def __init__(self, d_model, num_heads, ff_dim, dropout=0.1):
        super().__init__()
        self.attention = ManualMultiHeadAttention(d_model, num_heads, dropout)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.dropout1 = nn.Dropout(dropout)
        self.dropout2 = nn.Dropout(dropout)

        self.feed_forward = nn.Sequential(
            nn.Linear(d_model, ff_dim),
            nn.ReLU(),
            nn.Linear(ff_dim, d_model),
        )

    def forward(self, x, attention_mask):
        attention_output = self.attention(x, attention_mask)
        x = self.norm1(x + self.dropout1(attention_output))

        feed_forward_output = self.feed_forward(x)
        x = self.norm2(x + self.dropout2(feed_forward_output))
        return x


class ScratchTransformerClassifier(nn.Module):
    """Small Encoder-only Transformer for ham / spam classification."""

    def __init__(
        self,
        vocab_size,
        d_model=64,
        num_heads=4,
        num_layers=2,
        ff_dim=256,
        max_length=100,
        dropout=0.1,
    ):
        super().__init__()
        self.token_embedding = nn.Embedding(vocab_size, d_model, padding_idx=PAD_ID)
        self.position_encoding = SinusoidalPositionalEncoding(d_model, max_length, dropout)
        self.encoder_layers = nn.ModuleList([
            TransformerEncoderBlock(d_model, num_heads, ff_dim, dropout)
            for _ in range(num_layers)
        ])
        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(d_model, 2),
        )

    def forward(self, input_ids, attention_mask):
        # Scale token embeddings and add positional information.
        x = self.token_embedding(input_ids) * math.sqrt(self.token_embedding.embedding_dim)
        x = self.position_encoding(x)

        for encoder_layer in self.encoder_layers:
            x = encoder_layer(x, attention_mask)

        # Mean-pool only real tokens; ignore right-padding positions.
        mask = attention_mask.unsqueeze(-1).to(x.dtype)
        pooled = (x * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1.0)

        # Return two raw logits: ham (0) and spam (1).
        return self.classifier(pooled)


# --------------------------------------------------------------------------- #
# Analytical parameter budget (used by the Architecture page)
# --------------------------------------------------------------------------- #
def scratch_param_breakdown(cfg: dict) -> dict[str, int]:
    """Parameter count per component, derived from the checkpoint config."""
    v, d, ff, n = cfg["vocab_size"], cfg["d_model"], cfg["ff_dim"], cfg["num_layers"]
    attention = 4 * (d * d + d)
    feed_forward = (d * ff + ff) + (ff * d + d)
    norms = 2 * (2 * d)
    return {
        "Token embedding": v * d,
        "Multi-head attention": n * attention,
        "Feed-forward": n * feed_forward,
        "Layer norm": n * norms,
        "Classifier head": d * 2 + 2,
    }
