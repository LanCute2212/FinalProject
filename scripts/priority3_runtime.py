"""Run the four frozen P3 alternatives locally with the same P2 decisions."""
from __future__ import annotations

import csv
from dataclasses import asdict
import io
import json
import os
from threading import Lock

import pandas as pd
from threadpoolctl import threadpool_limits

from scripts import evaluate_priority2 as p2
from scripts.priority3_data import P2, P2_SHA, ROOT, RUNS, load_source, verified
from src.modeling.absa_data import ASPECTS
from src.modeling.context_review import resolve
from src.sentiment_schema import LABELS

RUN = RUNS / 'bami_v1'
RUN_SHA = '768b1b66c6e76d1f99a955f39add88c0635b8767d9e937fae38dfae802e8c14b'
CONTEXT_SHA = '3e854991a2f7efbdf4e94ed9303a1860d7cc1562726ec5669c96755237894848'
VARIANTS = ('A', 'B', 'C', 'C_context')


def read_csv(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'), newline='')))


def metadata():
    verified(ROOT / 'src/modeling/context_review.py', CONTEXT_SHA)
    meta = json.loads(verified(RUN / 'run.json', RUN_SHA).read_text('utf8'))
    if (meta['labels'] != list(LABELS) or meta['aspects'] != list(ASPECTS)
            or not meta['validation_replay'] or meta['selection_set'] != 'validation_pool'
            or meta['inputs'] != ['raw_review'] or meta['activated']):
        raise ValueError('Unexpected model schema or training protocol')
    for path in (ROOT / 'scripts/train_priority3.py', ROOT / 'scripts/priority3_data.py',
                 ROOT / 'src/modeling/bamibert_experiment.py'):
        verified(path, meta['training_code'][path.name])
    return meta


def locked_p2():
    summary = json.loads(verified(P2 / 'summary.json', P2_SHA).read_text('utf8'))
    paths, model_id = p2.baseline.active_paths()
    bundle = p2.load_active_absa()
    if (not bundle or model_id != summary['sentiment_bundle_id']
            or bundle['run_id'] != summary['absa_run_id'] or bundle['model_sha256'] != summary['absa_sha256']):
        raise ValueError('Active models differ from the approved P2 baseline')
    return paths, bundle


def p2_batch():
    """Use a strict input allowlist. No stars, label or product column reaches inference."""
    records, dataset = load_source(test=True)
    samples = p2.p1.inv.read(p2.p1.LABEL_FILE)
    if len(records) != 300 or len(samples) != 201:
        raise ValueError('Expected the frozen 300 + 201 rows')
    frame = pd.DataFrame([dict(comment_text_raw=r['text'], text=r['text'], text_model=r['text_model'])
                          for r in records])
    with threadpool_limits(limits=1):
        paths, bundle = locked_p2()
        test = p2.infer(frame, paths, bundle)[p2.RESULT].to_dict('records')
        diagnostic = p2.diagnostic(paths, bundle)
    diag = read_csv(diagnostic)
    if any(r['sample_id'] != s['sample_id'] or r['text_sha256'] != p2.p1.digest(s['text'])
           for r, s in zip(diag, samples, strict=True)):
        raise ValueError('Diagnostic row mismatch')
    base = test + [{k: r[k] for k in p2.RESULT} for r in diag]
    if any(r['sentiment_status'] not in ('predicted', 'needs_review', 'excluded', 'not_eligible') or
           r['absa_prediction_status'] == 'unavailable' for r in base):
        raise ValueError('An inference stage failed')
    return records, dataset, samples, base


def aspects(row):
    return {a: row[k] for a, k in zip(ASPECTS, p2.ASPECT_COLS, strict=True) if row[k]}


def prediction(row, overall, opinions, source):
    if (overall not in LABELS or not set(opinions) <= set(ASPECTS)
            or not set(opinions.values()) <= set(LABELS)):
        raise ValueError('Unexpected label')
    return dict(row, sentiment_predicted=overall, absa_prediction_status='predicted',
                absa_prediction_source=source, **{f'pred_{a}_sentiment': opinions.get(a, '') for a in ASPECTS})


def contextualize(raw, row):
    result = resolve(raw, row['sentiment_predicted'], aspects(row), status=row['sentiment_status'])
    if not result.trace:
        return row, []
    return (prediction(row, result.overall, result.aspects, row['absa_prediction_source'] + '+context'),
            [asdict(r) for r in result.trace])


class Bami:
    def __init__(self):
        os.environ['HF_HUB_OFFLINE'] = '1'
        os.environ['TOKENIZERS_PARALLELISM'] = 'false'
        self.meta = metadata()
        import torch
        import transformers
        from scripts.train_priority3 import MODEL_DIR, model_digest, source_hashes
        from src.modeling.bamibert_experiment import ReviewNetwork, split_encoder

        transformers.logging.set_verbosity_error()
        settings = self.meta['settings']
        torch.set_num_threads(settings['threads'])
        torch.use_deterministic_algorithms(True)
        if source_hashes() != self.meta['base_files']:
            raise ValueError('Unexpected base encoder')
        weights = verified(RUN / 'best.pt', self.meta['checkpoint_sha256'])
        self.tokenizer, self.prefix, blocks = split_encoder(MODEL_DIR, settings['layers'])
        self.network = ReviewNetwork(blocks)
        self.network.load_state_dict(torch.load(weights, map_location='cpu', weights_only=True))
        self.network.eval()
        if model_digest(blocks) != self.meta['selected_blocks_sha256']:
            raise ValueError('Restored encoder weights differ from the selected checkpoint')

    def predict(self, texts):
        from src.modeling.bamibert_experiment import encode, predict_logits, decode
        settings, best = self.meta['settings'], self.meta['best']
        # Limit the resident prefix cache on laptops while keeping model batches unchanged.
        for start in range(0, len(texts), 96):
            cache = encode(self.tokenizer, self.prefix, texts[start:start+96], settings['tokens'], settings['batch'])
            y, z = decode(predict_logits(self.network, cache), best['threshold'], best['bias'])
            for item, label, signs in zip(cache, y, z, strict=True):
                yield (LABELS[int(label)], {a: LABELS[int(s)-1] for a, s in zip(ASPECTS, signs, strict=True) if s},
                       item.truncated)
            del cache


def compare(texts, base, bami):
    """Retain withheld rows, including any explicitly evidenced partial aspects."""
    eligible = [raw for raw, row in zip(texts, base, strict=True) if row['sentiment_status'] == 'predicted']
    predictions = iter(bami.predict(eligible))
    for text, a in zip(texts, base, strict=True):
        if a['sentiment_status'] != 'predicted':
            yield dict.fromkeys(VARIANTS, a), {}, False
            continue
        y, signs, truncated = next(predictions)
        c = prediction(a, y, signs, 'bamibert_v1')
        b, bt = contextualize(text, a)
        d, dt = contextualize(text, c)
        yield {'A': a, 'B': b, 'C': c, 'C_context': d}, {'B': bt, 'C_context': dt}, truncated
    if next(predictions, None) is not None:
        raise ValueError('Too many BamiBERT predictions')


class LiveComparison:
    def __init__(self):
        from src.preprocessing.pipeline import PreprocessingPipeline
        self.lock = Lock()
        self.paths, self.bundle = locked_p2()
        self.pipeline = PreprocessingPipeline()
        self.model = Bami()

    def predict(self, raw):
        if not raw.strip():
            raise ValueError('Nhập một bình luận có nội dung.')
        with self.lock:
            record = self.pipeline.process_single_text(raw)
            record['comment_text_raw'] = raw
            record['is_valid_for_text_analysis'] = not record['is_spam']
            with threadpool_limits(limits=1):
                base = p2.infer(pd.DataFrame([record]), self.paths, self.bundle)[p2.RESULT].to_dict('records')
            return list(compare([raw], base, self.model))[0]
