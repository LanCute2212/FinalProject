"""Offline P3 research model. No deployment, SQL, examples or label files here.

The frozen BamiBERT prefix is evaluated once per example for CPU training.
Only hidden states of the raw review and the padding mask enter the learned
model. Targets and optional span supervision are used solely in the loss.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

from src.modeling.absa_data import ASPECTS
from src.sentiment_schema import LABELS


@dataclass(frozen=True)
class Encoded:
    states: torch.Tensor
    offsets: tuple[tuple[int, int], ...]
    truncated: bool


def batches(lengths, size, *, rng=None):
    """Group similar lengths, varying minibatches during training without dropping rows."""
    if size <= 0:
        raise ValueError('Batch size must be positive')
    if rng is None:
        order = sorted(range(len(lengths)), key=lengths.__getitem__)
    else:
        order = sorted(range(len(lengths)), key=lambda i: lengths[i] * rng.uniform(.7, 1.3))
    result = [order[i:i + size] for i in range(0, len(order), size)]
    if rng is not None:
        rng.shuffle(result)
    return result


def collate(cache, positions):
    states = [cache[i].states for i in positions]
    padded = nn.utils.rnn.pad_sequence(states, batch_first=True).float()
    valid = torch.arange(padded.shape[1])[None, :] < torch.tensor([len(x) for x in states])[:, None]
    return padded, valid


def split_encoder(folder: Path, tune_layers: int):
    """Load the pinned encoder offline. Verify decomposed inference against the full encoder."""
    from transformers import AutoTokenizer, AutoModel
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    model, info = AutoModel.from_pretrained(folder, add_pooling_layer=False, local_files_only=True,
                                           use_safetensors=True, output_loading_info=True)
    extras = [k for k in info['unexpected_keys'] if not k.startswith('lm_head.')]
    if extras or info['missing_keys'] or info['mismatched_keys'] or info['error_msgs']:
        raise ValueError('Incomplete BamiBERT weights')
    model.eval()
    layers = model.encoder.layer
    if not 1 <= tune_layers < len(layers) or tokenizer.padding_side != 'right':
        raise ValueError('Invalid encoder split or padding side')
    trial = tokenizer(['Thử tách bộ mã hóa.', 'Hai câu có độ dài khác nhau để kiểm tra mặt nạ.'],
                      padding=True, return_tensors='pt')
    with torch.no_grad():
        reference = model(**trial).last_hidden_state
        tail = layers[-tune_layers:]
        model.encoder.layer = layers[:-tune_layers]
        model.requires_grad_(False)
        prefix = model(**trial).last_hidden_state
        actual = run_tail(tail, prefix, trial.attention_mask.bool())
        torch.testing.assert_close(actual, reference, rtol=1e-4, atol=1e-4)
    return tokenizer, model, tail


def run_tail(blocks, states, valid):
    mask = states.new_zeros((valid.size(0), 1, 1, valid.size(1)))
    mask.masked_fill_(~valid[:, None, None, :], torch.finfo(states.dtype).min)
    for block in blocks:
        states = block(states, attention_mask=mask)
    return states


@torch.no_grad()
def encode(tokenizer, prefix, texts, max_length, batch_size=24, progress=None):
    """Keep the beginning and the conclusion of long reviews, including both special tokens."""
    if not 8 <= max_length <= 2048:
        raise ValueError('Invalid token budget')
    tokenized = tokenizer(list(texts), return_offsets_mapping=True, truncation=False, verbose=False)
    ids = tokenized['input_ids']
    offsets = tokenized['offset_mapping']
    result = [None] * len(ids)
    lengths = [min(len(row), max_length) for row in ids]
    count = 0
    for positions in batches(lengths, batch_size):
        width = max(lengths[i] for i in positions)
        values = torch.full((len(positions), width), tokenizer.pad_token_id, dtype=torch.long)
        for j, i in enumerate(positions):
            sequence = ids[i]
            if len(sequence) > max_length:
                mid = max_length // 2
                sequence = sequence[:mid] + sequence[mid-max_length:]
                offsets[i] = offsets[i][:mid] + offsets[i][mid-max_length:]
            values[j, :len(sequence)] = torch.tensor(sequence)
        mask = torch.arange(width)[None, :] < torch.tensor([lengths[i] for i in positions])[:, None]
        states = prefix(input_ids=values, attention_mask=mask.long()).last_hidden_state.half()
        if not torch.isfinite(states).all():
            raise FloatingPointError('Invalid hidden states')
        for j, i in enumerate(positions):
            result[i] = Encoded(states[j, :lengths[i]].clone(), tuple(offsets[i]), len(ids[i]) > max_length)
        count += len(positions)
        if progress and (count % (batch_size * 25) == 0 or count == len(ids)):
            progress(count, len(ids))
    return result


class ReviewNetwork(nn.Module):
    """A sentence head and seven independently pooled targets, allowing mixed polarity."""
    def __init__(self, blocks, width=768, dropout=.18):
        super().__init__()
        self.blocks = blocks
        self.norm = nn.LayerNorm(width)
        self.dropout = nn.Dropout(dropout)
        self.focus = nn.Sequential(nn.Linear(width, 128), nn.GELU(), nn.Linear(128, len(ASPECTS)))
        self.overall = nn.Sequential(nn.Linear(width * 2, 192), nn.GELU(), nn.Dropout(dropout),
                                     nn.Linear(192, len(LABELS)))
        self.aspect_hidden = nn.Sequential(nn.Linear(width, 192), nn.GELU(), nn.Dropout(dropout))
        self.presence = nn.Linear(192, 1)
        self.polarity = nn.Linear(192, len(LABELS))
        self.adjust = nn.Parameter(torch.zeros(len(ASPECTS), 192))
        nn.init.normal_(self.adjust, std=.03)
        self.local = nn.ModuleList(nn.Linear(192, 1 + len(LABELS)) for _ in ASPECTS)

    def forward(self, states, valid):
        states = self.norm(run_tail(self.blocks, states, valid))
        # Exclude padding and the outer two special tokens from token pooling.
        positions = torch.arange(states.size(1), device=states.device)[None, :]
        inside = valid & (positions > 0) & (positions < valid.sum(1, keepdim=True) - 1)
        inside = torch.where(inside.any(1, keepdim=True), inside, valid)
        mean = (states * inside.unsqueeze(-1)).sum(1) / inside.sum(1, keepdim=True)
        overall = self.overall(self.dropout(torch.cat([states[:, 0], mean], dim=-1)))
        scores = self.focus(self.dropout(states)).transpose(1, 2).masked_fill(~inside[:, None, :], -1e4)
        pooled = scores.softmax(dim=-1) @ states
        hidden = self.aspect_hidden(self.dropout(pooled)) + self.adjust
        shared = torch.cat((self.presence(hidden), self.polarity(hidden)), dim=-1)
        local = torch.stack([head(hidden[:, j]) for j, head in enumerate(self.local)], dim=1)
        logits = shared + local
        return overall, logits[:, :, 0], logits[:, :, 1:], scores


def span_targets(item: Encoded, raw: str, annotation):
    """Align confirmed training evidence to offsets. Never synthesize missing evidence."""
    target = torch.zeros(len(ASPECTS), len(item.offsets), dtype=torch.bool)
    for j, aspect in enumerate(ASPECTS):
        if annotation[f'absa_{aspect}_status'] != 'confirmed':
            continue
        for sign in ('positive', 'negative'):
            for span in annotation[f'absa_{aspect}_evidence_{sign}'].split(' || '):
                if not span:
                    continue
                start = raw.index(span)
                end = start + len(span)
                for k, (a, b) in enumerate(item.offsets):
                    if a < end and start < b and raw[max(a, start):min(end, b)].strip():
                        target[j, k] = True
    return target


def loss_for_batch(output, y, aspect, span, class_weights):
    overall, present, polarity, scores = output
    known = aspect.ne(-100)
    positive = aspect.gt(0)
    sentence = F.cross_entropy(overall, y, weight=class_weights[0])
    detection = F.binary_cross_entropy_with_logits(present, positive.float(), reduction='none',
                                                   pos_weight=class_weights[1])
    detection = (detection * known).sum() / known.sum().clamp_min(1)
    sign = (F.cross_entropy(polarity[positive], aspect[positive] - 1, weight=class_weights[2])
            if positive.any() else polarity.sum() * 0)
    mass = (scores.softmax(-1) * span).sum(-1)
    supervised = span.any(-1) & positive
    align = (-mass.clamp_min(1e-7).log() * supervised).sum() / supervised.sum().clamp_min(1)
    return sentence + 1.4 * detection + .8 * sign + .25 * align


@torch.no_grad()
def predict_logits(model, cache, batch_size=24):
    model.eval()
    output = []
    order = []
    for positions in batches([len(item.states) for item in cache], batch_size):
        output.append(model(*collate(cache, positions))[:3])
        order.extend(positions)
    original = torch.tensor(order).argsort()
    return tuple(torch.cat(parts)[original] for parts in zip(*output, strict=True))


def decode(logits, threshold, bias=(0., 0., 0.)):
    overall, present, polarity = logits
    if not all(torch.isfinite(tensor).all() for tensor in logits):
        raise ValueError('Non-finite predictions')
    prediction = (overall + overall.new_tensor(bias)).argmax(-1)
    aspects = (1 + polarity.argmax(-1)) * present.sigmoid().ge(threshold)
    return prediction.numpy(), aspects.numpy()
