import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts import build_priority1_acceptance_test as acc
from scripts import evaluate_priority1 as ev
from scripts.check_priority1_leakage import similar


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 14, 11, tzinfo=acc.LOCAL)
        self.rows = pd.DataFrame([dict(platform='tiki', product_id=f'new-{i}', product_name='Máy',
            review_id=f'new-id-{i}', rating=rating, comment_text_raw=f'Mẫu thử mới {i}',
            comment_text_segmented=f'mẫu_thử mới {i}', is_valid_for_text_analysis=True,
            created_at='2026-12-13T17:00:00Z', collected_at='2026-12-14 08:00:00',
            raw_payload=json.dumps({'created_at': int(self.now.replace(hour=0).timestamp())}))
            for i, rating in enumerate([1, 3, 5])])

    def test_collection_and_posting_are_distinct(self):
        verify = lambda df: acc.verify_collection(df, acc.MIN_CREATED_AT, self.now)
        self.assertEqual(len(verify(self.rows)), 3)
        with self.assertRaisesRegex(ValueError, 'collected_at'):
            verify(self.rows.drop(columns='collected_at'))
        for stamp in ['2026-12-13 23:59:59', '2026-12-14 12:00:00', '', '14/12/2026']:
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                verify(self.rows.assign(collected_at=stamp))
        with self.assertRaises(ValueError):
            verify(self.rows.assign(created_at='2026-12-14 09:00:00', platform='other'))
        for payload in ('{}', 'invalid', '{"created_at": 1}', None):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                verify(self.rows.assign(raw_payload=payload))

    def test_offset_and_cutoff(self):
        source = self.rows.assign(created_at=['2026-12-13T17:00:00Z', '2026-12-14T00:00:00+08:00', 'bad'])
        self.assertEqual(acc.reviews_on_or_after(source).index.tolist(), [0])
        with self.assertRaisesRegex(ValueError, 'cutoff'):
            acc.reviews_on_or_after(source, date(2026, 12, 13))
        source = self.rows.drop(columns='collected_at').assign(crawled_at_utc='2026-12-13 17:00:01')
        self.assertEqual(len(acc.verify_collection(source, acc.MIN_CREATED_AT, self.now)), 3)

    def test_duplicate_identity(self):
        with self.assertRaisesRegex(ValueError, 'Trùng'):
            acc.build_acceptance_test(pd.concat([self.rows, self.rows.iloc[:1]], ignore_index=True),
                                      pd.DataFrame(), pd.DataFrame(), count=3)

    def test_partial_failure_and_existing_files(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b, c = [Path(folder) / key for key in ('check', 'manifest', 'data')]
            b.write_bytes(b'preserve')
            with self.assertRaises(FileExistsError):
                acc.export_files({a: b'a', b: b'b', c: b'c'})
            self.assertEqual(list(Path(folder).iterdir()), [b])
            self.assertEqual(b.read_bytes(), b'preserve')
            link = os.link
            def fail(src, dest):
                if dest == c:
                    raise OSError('simulated failure')
                link(src, dest)
            with patch.object(acc.os, 'link', fail), self.assertRaises(OSError):
                acc.export_files({a: b'a', c: b'c'})
            self.assertEqual(list(Path(folder).iterdir()), [b])

    def test_successful_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            source, dest, ref = path/'source.csv', path/'test.csv', path/'ref.csv'
            self.rows.to_csv(source, index=False)
            pd.DataFrame([dict(platform='tiki', product_id='ref', review_id='old', text='Old')]).to_csv(ref, index=False)
            argv = ['builder', '--reviews', str(source), '--training', str(ref), '--reference', str(ref),
                    '--count', '3', '--output', str(dest)]
            with (
                patch.object(sys, 'argv', argv),
                patch.object(acc, '_active_split_files', return_value=(ref, ref)),
                patch.object(acc, 'prior_examples', return_value=pd.DataFrame()),
                patch.object(acc, 'AUDIT_MASTER', ref), patch.object(acc, 'AUDIT_CROSSWALK', ref),
                patch.object(acc, 'AUDIT_SNAPSHOT', ref), patch.object(acc, 'DIAGNOSTIC', path),
                patch.object(acc, 'audit_pilot_reference', return_value=pd.DataFrame()),
                patch.object(acc, 'datetime', wraps=datetime) as clock,
            ):
                clock.now.return_value = self.now
                for name in ['proposals.csv', 'baseline.csv']:
                    (path / name).write_bytes(b'test')
                self.assertEqual(acc.main(), 0)
            check = json.loads((path/'test_check.json').read_text('utf8'))
            manifest = json.loads((path/'test_manifest.json').read_text('utf8'))
            self.assertEqual(check['output_sha256'], acc.sha256(dest))
            self.assertTrue(check['verified_collection'])
            self.assertEqual(manifest['check'], check)
            self.assertEqual(len(manifest['selected_created_at_by_review']), 3)
            self.assertFalse({'rating', 'raw_payload', 'created_at'} & set(acc.read_csv(dest)))
            self.assertEqual(len(acc.read_csv(dest)), 3)


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.r = dict(sample_id='a', status='completed', overall='positive', dataset='challenge',
                      text='máy chạy êm', label_source='ai_synthetic', focus_group='context', notes='ghi chú',
                      **dict.fromkeys(ev.ASPECTS, 'not_present'), evidence_json='{}')
        self.p = dict(text_sha256=ev.digest(self.r['text']), sentiment_predicted='positive',
                      sentiment_status='predicted', absa_prediction_status='predicted',
                      **{f'pred_{a}_sentiment': '' for a in ev.ASPECTS})

    def test_mixed_requires_both_spans(self):
        self.r.update(quality='mixed', evidence_json=json.dumps({'quality': {'positive': 'êm'}}))
        with self.assertRaises(ValueError):
            ev.validate_label(self.r)
        self.r.update(quality='positive', evidence_json=json.dumps({'quality': {'positive': 'Êm'}}))
        with self.assertRaises(ValueError):
            ev.validate_label(self.r)

    def test_routing_not_silent_abstention(self):
        self.r.update(status='needs_review', overall='')
        self.p.update(sentiment_predicted='', sentiment_status='no_vocabulary')
        self.assertEqual(ev.evaluate_row(self.r, self.p)['routing_ok'], 0)
        self.p.update(sentiment_status='needs_review')
        self.assertEqual(ev.evaluate_row(self.r, self.p)['routing_ok'], 1)
        self.r.update(status='excluded')
        self.p.update(sentiment_status='not_eligible', pred_quality_sentiment='positive')
        self.assertEqual(ev.evaluate_row(self.r, self.p)['routing_ok'], 0)

    def test_wrong_polarity_and_empty_predictions(self):
        self.r.update(quality='positive')
        self.p.update(pred_quality_sentiment='negative')
        row = ev.evaluate_row(self.r, self.p)
        self.assertEqual((row['fp'], row['fn'], row['wrong_polarity'], row['extra']), (1, 1, 1, 0))
        self.r.update(quality='not_present')
        self.p.update(pred_quality_sentiment='', absa_prediction_status='no_vocabulary')
        self.assertEqual(ev.evaluate_row(self.r, self.p)['exact_absa'], 0)

    def test_unknown_output_rejected(self):
        with self.assertRaises(ValueError):
            ev.evaluate_row(self.r, dict(self.p, sentiment_status='unavailable', sentiment_predicted=''))
        with self.assertRaises(ValueError):
            ev.evaluate_row(self.r, dict(self.p, text_sha256='other'))

    def test_pair_and_similarity(self):
        r = dict(full_ok=1, focus_group='context', text='Mua lần đầu', review_id='a')
        self.assertEqual(ev.compare_pair('MV02', 'scope', r, r)['pair_ok'], '')
        self.assertEqual(ev.compare_pair('X', 'scope', r, dict(r, full_ok=0))['pair_ok'], 0)
        self.assertEqual(len(similar([r], [dict(r, review_id='b')])), 1)

    @unittest.skipUnless(ev.PRED.is_file() and (ev.inv.queue.ACTIVE_SHARED_DIR / 'test_data.csv').exists(), 'Local snapshots')
    def test_reproducible_outputs(self):
        for name, content in ev.artifacts().items():
            self.assertEqual((ev.OUT / name).read_bytes(), content, name)
        self.assertEqual(len(ev.inv.read(ev.OUT / 'needs_review.csv')), 25)
        self.assertEqual(set(ev.inv.read(ev.OUT / 'blinded.csv')[0]), {'blind_id', 'context', 'text'})
