"""Fine-tune the last BamiBERT blocks on the train pool, select on validation only.

Only creates new local experimental checkpoints. This command cannot publish a model.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import random
import re
import sys
import time

import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_bamibert import MODEL_DIR, REVISION, WEIGHTS_SHA256, FILES
from scripts.priority3_data import RUNS, json_bytes, sha, targets, training_split, verified
from src.modeling.bamibert_experiment import (
    ReviewNetwork, batches, collate, decode, encode, loss_for_batch, predict_logits,
    span_targets, split_encoder,
)
from src.modeling.absa_data import ASPECTS
from src.sentiment_schema import LABELS


def run_folder(run):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}', run):
        raise ValueError('Expected a single local run name')
    path = (RUNS / run).resolve()
    if path.parent != RUNS.resolve() or not path.is_relative_to((ROOT / 'checkpoints').resolve()):
        raise ValueError('Invalid checkpoint directory')
    return path


def source_hashes():
    verified(MODEL_DIR / 'model.safetensors', WEIGHTS_SHA256)
    return {name: sha(MODEL_DIR / name) for name in FILES}


def model_digest(module):
    h = hashlib.sha256()
    for p in module.parameters():
        h.update(p.detach().contiguous().numpy().data)
    return h.hexdigest()


def metrics(y, aspects, predictions, predicted_aspects):
    f1 = {}
    for j, label in enumerate(LABELS):
        tp = int(((y == j) & (predictions == j)).sum())
        f1[label] = 2 * tp / max(1, int((y == j).sum() + (predictions == j).sum()))
    known = aspects != -100
    gold = (aspects > 0) & known
    proposed = (predicted_aspects > 0) & known
    pair_hits = int(((aspects == predicted_aspects) & gold).sum())
    return dict(accuracy=float(np.mean(y == predictions)), macro_f1=sum(f1.values()) / len(f1), f1=f1,
                pair_micro_f1=2 * pair_hits / max(1, int(gold.sum() + proposed.sum())))


def select_validation(logits, gold):
    """Tune one shared presence threshold and small Overall offsets on validation."""
    threshold = max((.5, .45, .55, .4, .6, .35, .65, .3, .7, .25, .75),
                    key=lambda t: metrics(*gold, *decode(logits, t))['pair_micro_f1'])
    grid = (0., -.25, .25, -.5, .5)
    biases = [(n, m, 0.) for n in grid for m in grid]
    def score(bias):
        result = metrics(*gold, *decode(logits, threshold, bias))
        return result['macro_f1'] + .25 * result['accuracy'] - .004 * sum(abs(b) for b in bias)
    bias = max(biases, key=score)
    result = metrics(*gold, *decode(logits, threshold, bias))
    objective = .5 * result['macro_f1'] + .4 * result['pair_micro_f1'] + .1 * result['accuracy']
    return dict(threshold=threshold, bias=list(bias), objective=objective, **result)


def weights(y, aspects):
    def balanced(classes):
        frequency = classes.bincount(minlength=len(LABELS)).float().clamp_min(1)
        return (frequency.max() / frequency).sqrt().clamp_max(3.0)
    presence = (aspects.eq(0).sum(0) / aspects.gt(0).sum(0).clamp_min(1)).sqrt().clamp(1., 4.)
    return balanced(y), presence, balanced(aspects[aspects > 0] - 1)


def train(args):
    if not (1 <= args.epochs <= 30 and 1 <= args.layers <= 11 and 2 <= args.batch <= 128
            and 1 <= args.threads <= 16 and 8 <= args.tokens <= 2048):
        raise ValueError('Invalid experiment settings')
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    import transformers
    transformers.logging.set_verbosity_error()
    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    torch.use_deterministic_algorithms(True)
    start = time.monotonic()
    target = run_folder(args.run)
    target.mkdir(parents=True, exist_ok=False)
    def log(*message):
        print(f'{time.monotonic()-start:.1f}s', *message, flush=True)
    fit, validation, split = training_split()
    log('split', len(fit.texts), len(validation.texts))
    metadata = dict(settings=vars(args), split=split, base_revision=REVISION, base_files=source_hashes(),
                    torch=str(torch.__version__), transformers=transformers.__version__,
                    labels=list(LABELS), aspects=list(ASPECTS), cpu=True, activated=False,
                    inputs=['raw_review'], selection_set='validation_pool',
                    selection='0.5*macro_f1 + 0.4*pair_micro_f1 + 0.1*accuracy',
                    training_code={p.name: sha(p) for p in (Path(__file__), ROOT / 'scripts/priority3_data.py',
                                                          ROOT / 'src/modeling/bamibert_experiment.py')})
    (target / 'settings.json').write_bytes(json_bytes(metadata))
    tokenizer, prefix, blocks = split_encoder(MODEL_DIR, args.layers)
    initial = model_digest(blocks)
    net = ReviewNetwork(blocks)
    if any(p.requires_grad for p in prefix.parameters()) or not all(p.requires_grad for p in blocks.parameters()):
        raise ValueError('Invalid freeze boundary')
    log('Verified encoder split. Frozen prefix', len(prefix.encoder.layer), 'trainable blocks', len(blocks))
    cache = encode(tokenizer, prefix, fit.texts, args.tokens, args.batch, lambda i, n: log('encode fit', i, n))
    dev_cache = encode(tokenizer, prefix, validation.texts, args.tokens, args.batch, lambda i, n: log('encode val', i, n))
    del prefix, tokenizer
    gc.collect()
    spans = [span_targets(item, text, ann).T for item, text, ann in
             zip(cache, fit.texts, fit.frame.to_dict('records'), strict=True)]
    y, aspects = map(torch.tensor, targets(fit))
    gold = targets(validation)
    class_weights = weights(y, aspects)
    heads = [p for k, p in net.named_parameters() if not k.startswith('blocks.')]
    optimizer = torch.optim.AdamW([{'params': blocks.parameters(), 'lr': 2.5e-5},
                                   {'params': heads, 'lr': 6e-4}], weight_decay=.01, foreach=False)
    lengths = [len(item.states) for item in cache]
    steps = len(batches(lengths, args.batch)) * args.epochs
    warm = max(1, round(.08 * steps))
    def factor(i):
        return min((i + 1) / warm, .12 + .88 * (steps - i) / (steps - warm))
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, factor)
    best = None
    history = []
    for epoch in range(1, 1 + args.epochs):
        net.train()
        epoch_loss = 0.
        for step, ids in enumerate(batches(lengths, args.batch, rng=rng), start=1):
            optimizer.zero_grad(set_to_none=True)
            proof = nn.utils.rnn.pad_sequence([spans[i] for i in ids], batch_first=True).transpose(1, 2)
            logits = net(*collate(cache, ids))
            loss = loss_for_batch(logits, y[ids], aspects[ids], proof, class_weights)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1., error_if_nonfinite=True)
            optimizer.step()
            schedule.step()
            epoch_loss += loss.item() * len(ids)
            if step % 50 == 0:
                log('epoch', epoch, 'step', step)
        outcome = dict(epoch=epoch, train_loss=epoch_loss / len(cache),
                       **select_validation(predict_logits(net, dev_cache), gold))
        history.append(outcome)
        log('validation', json.dumps(outcome))
        if best is None or outcome['objective'] > best['objective']:
            best = outcome
            torch.save(net.state_dict(), target / 'candidate.tmp')
            (target / 'candidate.tmp').replace(target / 'best.pt')
        (target / 'history.json').write_bytes(json_bytes(history))
        if epoch - best['epoch'] >= 3:
            break
    net.load_state_dict(torch.load(target / 'best.pt', map_location='cpu', weights_only=True))
    if initial == model_digest(blocks):
        raise ValueError('No encoder update')
    replay = metrics(*gold, *decode(predict_logits(net, dev_cache), best['threshold'], best['bias']))
    if any(replay[k] != best[k] for k in replay):
        raise ValueError('Checkpoint validation replay failed')
    result = dict(**metadata, best=best, history=history, checkpoint_sha256=sha(target / 'best.pt'),
                  frozen_blocks=12-args.layers, trainable_parameters=sum(p.numel() for p in net.parameters()),
                  updated_block_parameters=sum(p.numel() for p in blocks.parameters()),
                  initial_blocks_sha256=initial, selected_blocks_sha256=model_digest(blocks),
                  truncated_fit=sum(item.truncated for item in cache),
                  truncated_validation=sum(item.truncated for item in dev_cache), validation_replay=True)
    with (target / 'run.json').open('xb') as fp:
        fp.write(json_bytes(result))
    log('Done. Selected epoch', best['epoch'], 'SHA-256', result['checkpoint_sha256'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', default='bami_v1')
    parser.add_argument('--seed', type=int, default=20261215)
    parser.add_argument('--epochs', type=int, default=8)
    parser.add_argument('--batch', type=int, default=24)
    parser.add_argument('--tokens', type=int, default=192)
    parser.add_argument('--threads', type=int, default=3)
    parser.add_argument('--layers', type=int, default=2)
    train(parser.parse_args())


if __name__ == '__main__':
    main()
