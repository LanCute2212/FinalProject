"""P3 contracts. No SQL, checkpoint files, training or external services are required."""
from collections import Counter
import copy
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from scripts import evaluate_priority3 as ev, priority3_runtime as runtime
from scripts.priority3_data import targets
from src.modeling.absa_data import ASPECTS, apply_review_mask
from src.modeling.absa_baseline import _evaluate_arrays
from src.modeling.absa_workflow import REVIEW_MASK
from src.modeling.context_review import resolve
from src.sentiment_schema import LABELS
from ui import priority3_report as ui


def baseline(status='predicted', overall='negative', **opinions):
    record = dict(sentiment_predicted=overall, sentiment_status=status, sentiment_reason='',
                  absa_prediction_status='predicted', absa_prediction_source='test', review_evidence_json='')
    record.update({f'pred_{key}_sentiment': opinions.get(key, '') for key in ASPECTS})
    return record


class ContextTests(unittest.TestCase):
    def check(self, raw, overall, **opinions):
        initial = {'design': 'negative'}
        before = initial.copy()
        result = resolve(raw, 'negative' if overall != 'negative' else 'positive', initial)
        self.assertEqual(initial, before)
        self.assertEqual((result.overall, result.aspects), (overall, opinions))
        self.assertTrue(result.trace)
        for reading in result.trace:
            self.assertTrue(reading.span)
            self.assertIn(reading.span, raw)

    def test_delivery_timing_and_irony(self):
        self.check('Giao hàng siêu nhanh, chưa kịp trở tay.', 'positive', delivery='positive')
        for text in ('Giao nhanh đến nỗi chờ hai tháng mới nhận được hàng',
                     'Giao hàng nhanh đến mức phải đợi 4 tuần mới nhận được.',
                     'Giao hàng rất nhanh, đợi mãi 45 ngày mới tới.'):
            with self.subTest(text=text):
                self.check(text, 'negative', delivery='negative')

    def test_negative_scope(self):
        self.check('Chất lượng không tệ.', 'positive', quality='positive')
        self.check('Chất lượng không tốt.', 'negative', quality='negative')

    def test_two_targets_and_two_clauses(self):
        self.check('Giao hàng nhanh, nhưng đóng gói rất tệ', 'mixed', delivery='positive', packaging='negative')
        self.check('Đóng gói cẩn thận, giá quá đắt.', 'mixed', packaging='positive', price='negative')
        self.check('Đóng gói chắc chắn, shop không nhiệt tình', 'mixed', packaging='positive', service='negative')

    def test_untried_and_reported_claim(self):
        self.check('Chưa dùng. Giao hàng nhanh.', 'positive', delivery='positive')
        self.check('Shop bảo sản phẩm tốt, nhưng máy này bị hỏng.', 'negative', quality='negative')

    def test_unknown_and_unscored_remain_unchanged(self):
        for status in ('needs_review', 'excluded', 'not_eligible', 'unavailable'):
            result = resolve('Giao hàng nhanh, giá rẻ', '', {'price': 'negative'}, status=status)
            self.assertEqual((result.overall, result.aspects, result.trace), ('', {'price': 'negative'}, ()))
        for raw in ('', 'Chưa dùng nên chưa biết.', 'Giao hàng rất nhanh. ' * 70):
            self.assertFalse(resolve(raw, 'mixed', {}).trace)


class InferenceTests(unittest.TestCase):
    def test_skip_held_rows_and_keep_alignment(self):
        rows = [baseline(), baseline('needs_review', '', delivery='positive'), baseline(), baseline('excluded', '')]
        before = copy.deepcopy(rows)
        def infer(texts):
            self.assertEqual(texts, ['một', 'ba'])
            yield 'positive', {'delivery':'positive'}, False
            yield 'mixed', {'service':'mixed'}, True
        results = list(runtime.compare(['một', 'hai', 'ba', 'bốn'], rows, SimpleNamespace(predict=infer)))
        self.assertEqual(len(results), 4)
        self.assertEqual(rows, before)
        for i in (1, 3):
            self.assertTrue(all(y == rows[i] for y in results[i][0].values()))
            self.assertEqual(results[i][1:], ({}, False))
        self.assertEqual(results[0][0]['C']['sentiment_predicted'], 'positive')
        self.assertEqual(results[2][0]['C']['sentiment_predicted'], 'mixed')
        self.assertTrue(results[2][2])
        self.assertEqual(runtime.aspects(results[2][0]['C']), {'service':'mixed'})

    def test_model_does_not_receive_annotations(self):
        import pandas as pd
        rows = [dict(text=f'text{i}', text_model=f'clean{i}', annotation_status='excluded',
                     sentiment_manual='never', rating='never', review_id=str(i)) for i in range(300)]
        samples = [dict(text=str(i), sample_id=str(i), overall='never') for i in range(201)]
        diag = ev.csv_bytes([dict(baseline(), sample_id=s['sample_id'], text_sha256=ev.p1.digest(s['text']))
                             for s in samples])
        def check(frame, paths, bundle):
            self.assertEqual(list(frame.columns), ['comment_text_raw', 'text', 'text_model'])
            self.assertEqual(frame['text'].tolist(), [r['text'] for r in rows])
            self.assertTrue(frame['comment_text_raw'].equals(frame['text']))
            return pd.DataFrame([baseline()] * len(rows))
        with (patch.object(runtime, 'load_source', return_value=(rows, None)),
              patch.object(runtime.p2.p1.inv, 'read', return_value=samples),
              patch.object(runtime, 'locked_p2', return_value=(None, None)),
              patch.object(runtime.p2, 'infer', side_effect=check),
              patch.object(runtime.p2, 'diagnostic', return_value=diag)):
            self.assertEqual(len(runtime.p2_batch()[-1]), 501)
            samples.reverse()
            with self.assertRaisesRegex(ValueError, 'Diagnostic row mismatch'):
                runtime.p2_batch()

    def test_wrong_number_of_predictions_raises(self):
        for values in ([], [('positive', {}, False)] * 2):
            with self.subTest(count=len(values)), self.assertRaises((ValueError, RuntimeError)):
                list(runtime.compare(['ngắn'], [baseline()], SimpleNamespace(predict=lambda texts: values)))
        with self.assertRaises(ValueError):
            list(runtime.compare(['ngắn'], [], None))

    def test_invalid_predictions_fail_closed(self):
        for overall, aspects in [('neutral', {}), ('mixed', {'quality': 'neutral'}), ('positive', {'battery':'negative'})]:
            with self.assertRaises(ValueError):
                runtime.prediction(baseline(), overall, aspects, 'test')

    def test_check_and_write_never_replace_an_existing_report(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            files = {'A/test.csv': b'new', 'summary.json': b'summary'}
            with self.assertRaises(ValueError):
                ev.save(files, folder, check=True)
            self.assertFalse(list(folder.iterdir()))
            ev.save(files, folder, check=False)
            ev.save(files, folder, check=True)
            ev.save(files, folder, check=False)
            changed = {'not-created/new': b'data', 'summary.json': b'different'}
            with self.assertRaises(ValueError):
                ev.save(changed, folder, check=False)
            self.assertFalse((folder/'not-created').exists())
            self.assertEqual((folder/'summary.json').read_bytes(), b'summary')
            with self.assertRaises(ValueError):
                ev.save({'../elsewhere': b''}, folder, check=False)

    def test_wrong_polarity_counts_as_both(self):
        v = ev.pair_stats([('positive', 'negative'), ('', 'mixed'), ('mixed', ''), ('negative', 'negative'), ('','')])
        self.assertEqual([v[k] for k in ('tp', 'fp', 'fn', 'extra', 'missing', 'wrong_polarity')], [1,2,2,1,1,1])
        self.assertAlmostEqual(v['f1'], 1/3)
        self.assertIsNone(ev.pair_stats([])['f1'])

    def test_abstention_keeps_denominator_and_unknown_cells_stay_masked(self):
        row = dict(dataset='test', overall='positive', complete=False, aspects={}, known=['price'],
                   models={'C': dict(overall='', aspects={'quality':'negative'}, full_ok=None)},
                   route='needs_review', truncated=False)
        stats = ev.describe([row], 'C')
        self.assertEqual((stats['scored'], stats['correct'], stats['confusion']['positive']['withheld']), (1,0,1))
        self.assertEqual((stats['known_cells'], stats['complete'], stats['absa']['extra']), (1,0,0))
        self.assertIsNone(stats['macro_f1'])


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report, cls.rows, cls.csv_data = ui.read_reports()

    def test_manifest_and_input_hashes(self):
        manifest = json.loads((ev.OUT/'manifest.json').read_bytes())
        self.assertEqual(len(manifest), 35)
        for k, digest in manifest.items():
            self.assertEqual(ev.digest((ev.OUT/k).read_bytes()), digest, k)
        summary = json.loads((ev.P2/'summary.json').read_bytes())
        for name in ('holdout_predictions.csv', 'predictions.csv', 'scores.csv', 'outcomes.csv', 'pair_scores.csv',
                     'criteria.json', 'evaluation.json'):
            self.assertEqual(manifest['A/'+name], summary['outputs'][name])
        self.assertFalse(self.report['activated'])
        self.assertFalse(self.report['independent_acceptance'])
        self.assertFalse(self.report['use_for_training'])

    def test_reports_reject_unverified_change(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'manifest.json').write_bytes((ev.OUT/'manifest.json').read_bytes())
            (folder/'summary.json').write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, 'summary.json'):
                ui.read_reports(folder)

    def test_offline_viewer_matches_reports_with_literal_text(self):
        from scripts import export_priority3_html as offline
        body = offline.render()
        self.assertEqual(body, offline.OUT.read_bytes())
        start = b'<script type="application/json" id="source">'
        data = json.loads(body.split(start, 1)[1].split(b'</script>', 1)[0])
        self.assertEqual(len(data['rows']), len(self.rows))
        for row, displayed in zip(self.rows, data['rows'], strict=True):
            self.assertEqual(displayed, {key:row[key] for key in displayed})
        fake = [dict(self.rows[0], text='</script><img src=x>')]
        with patch.object(offline, 'read_reports', return_value=(self.report, fake, b'')):
            body = offline.render()
            self.assertNotIn(b'<img src=x>', body)
            self.assertIn(b'\x5cu003c/script>', body)

    def test_rows_in_original_order_and_dangerous_text_escaped_only_on_export(self):
        data = runtime.read_csv(self.csv_data)
        self.assertEqual(len(data), 501)
        original = ev.p1.inv.read(ev.p1.TEST) + ev.p1.inv.read(ev.p1.LABEL_FILE)
        for r, csv_row, source in zip(self.rows, data, original, strict=True):
            self.assertEqual(r['text'], source['text'])
            self.assertEqual(r['id'], source.get('sample_id', source['review_id']))
            self.assertEqual(r['id'], csv_row['id'])
            self.assertEqual(csv_row['text'], ev.safe_cell(r['text']))
            for n in ev.VARIANTS:
                self.assertEqual(csv_row[n], r['models'][n]['overall'])
        self.assertEqual(Counter(r['dataset'] for r in self.rows), {'test':300,'challenge':118,'regression':83})

    def test_p2_routes_and_retained_evidence(self):
        self.assertEqual(Counter(r['route'] for r in self.rows), {'predicted':455, 'needs_review':31, 'excluded':15})
        self.assertEqual(sum(len(r['evidence']) for r in self.rows[300:]), 8)
        for row in self.rows:
            for t in row['trace'].values():
                self.assertTrue(all(v['span'] and v['span'] in row['text'] for v in t))
            if row['route'] != 'predicted':
                self.assertTrue(all(v == row['models']['A'] and not v['overall'] for v in row['models'].values()))
                self.assertEqual(set(row['evidence']), set(row['models']['A']['aspects']))
                self.assertTrue(all(span in row['text'] for proof in row['evidence'].values() for span in proof.values()))
                self.assertFalse(row['trace'])
        for s in self.report['variants'].values():
            ev.p2.verify_scores(s['criteria'])
            self.assertEqual(s['criteria']['combined']['review_extra_aspects'], 0)

    def test_overall_labels_metrics_and_cross_view_consistency(self):
        from sklearn.metrics import f1_score
        for n, stats in self.report['variants'].items():
            for key, subset in [('test', self.rows[:300]), ('hard', self.rows[300:])]:
                scored = [r for r in subset if r['overall']]
                self.assertEqual(len(scored), 283 if key=='test' else 165)
                truth = [r['overall'] for r in scored]
                guesses = [r['models'][n]['overall'] for r in scored]
                self.assertAlmostEqual(stats[key]['macro_f1'], f1_score(truth, guesses, average='macro', labels=list(LABELS)))
                self.assertEqual(stats[key]['correct'], sum(a == b for a,b in zip(truth, guesses)))
                self.assertEqual(stats[key], ev.describe(subset, n))
            self.assertEqual(sum(s['rows'] for s in stats['groups'].values()), 201)
            self.assertEqual(sum(s['full_ok'] for s in stats['groups'].values()), stats['hard']['full_ok'])
            self.assertEqual(stats['observable'], 58)
            self.assertEqual(len(ev.p1.inv.read(ev.OUT/n/'test_predictions.csv')), 300)
            self.assertEqual(len(ev.p1.inv.read(ev.OUT/n/'holdout_predictions.csv')), 283)
            self.assertEqual(len(ev.p1.inv.read(ev.OUT/n/'predictions.csv')), 201)

    def test_test_absa_agrees_with_original_project_scorer(self):
        _, data = runtime.load_source(test=True)
        masked, _ = apply_review_mask(data, REVIEW_MASK)
        for name, score in self.report['variants'].items():
            rows = self.rows[:300]
            pred = np.array([[r['models'][name]['aspects'].get(a, '') for a in ASPECTS] for r in rows])
            arrays = dict(presence=pred!='', sentiment=pred, conditional_sentiment=pred,
                          covered=np.array([r['route']=='predicted' for r in rows]))
            metrics = _evaluate_arrays(masked, arrays)
            test = score['test']
            self.assertEqual(test['absa']['f1'], metrics['joint_pair_micro']['f1'])
            self.assertEqual(test['complete'], metrics['complete_rows_for_exact_match'])
            self.assertEqual(test['exact_absa'], metrics['exact_match_correct_rows'])
            for a in ASPECTS:
                self.assertEqual(test['aspects'][a]['f1'], metrics['per_aspect'][a]['joint_pair']['f1'])

    def test_examples_and_context_changes(self):
        examples = [r for r in self.rows if ui.match(r, 'Ví dụ giao hàng', 'C')]
        self.assertEqual({r['id'] for r in examples}, {'R76','R8679'})
        for row in examples:
            self.assertTrue(row['models']['C_context']['full_ok'])
            self.assertTrue(row['models']['B']['full_ok'])
        for mode, key in [('C+ sửa đúng Overall','gained'),('C+ làm sai Overall','lost')]:
            for k, rows in [('test',self.rows[:300]),('hard',self.rows[300:])]:
                self.assertEqual(sum(ui.match(r,mode,'C_context') for r in rows),
                                 self.report['variants']['C_context']['vs_C'][k]['overall_ok'][key])
        self.assertEqual(sum(ui.match(r,'Sai Overall','C') for r in self.rows[:300]), 42)
        self.assertEqual(sum(ui.match(r,'Không chấm Overall','C') for r in self.rows), 53)

    def test_html_and_feedback_csv_escape_untrusted_text(self):
        self.assertNotIn('<img', ui.html_table(['one'], [['<img>']]))
        for value in ('@formula', '  +2', '\ttext', '\r=', '-1', '=1+1'):
            data = ui.feedback_csv([dict(id='i',text=value,preferred='C',note=value)])
            self.assertTrue(data.startswith(b'\xef\xbb\xbf'))
            self.assertEqual(runtime.read_csv(data)[0]['text'], "'"+value)
            self.assertEqual(ev.safe_cell(value), "'"+value)
        self.assertEqual(ui.pct(None), '—')
        self.assertEqual(ui.pct(0), '0,00%')


@unittest.skipUnless(importlib.util.find_spec('torch'), 'Optional CPU encoder dependencies absent')
class NeuralContractTests(unittest.TestCase):
    def test_decode_independent_targets_and_check_finiteness(self):
        import torch
        from src.modeling.bamibert_experiment import decode
        overall = torch.tensor([[.05, 0., .01]])
        presence = torch.tensor([[1., -1.]])
        polarity = torch.tensor([[[2., -1., -2.], [0., 0., 5.]]])
        y, a = decode((overall,presence,polarity), .65, [-.25,0.,0.])
        self.assertEqual(y.tolist(), [2])
        self.assertEqual(a.tolist(), [[1,0]])
        with self.assertRaises(ValueError):
            decode((overall*float('nan'),presence,polarity), .65)

    def test_encoding_keeps_ends_and_restores_length_order(self):
        import torch
        from src.modeling.bamibert_experiment import encode, predict_logits
        class Tokenizer:
            padding_side = 'right'
            pad_token_id = 0
            def __call__(self, texts, **kwargs):
                return {'input_ids': [list(range(1,n+1)) for n in texts],
                        'offset_mapping': [[(j,j+1) for j in range(n)] for n in texts]}
        def prefix(input_ids, attention_mask):
            return SimpleNamespace(last_hidden_state=input_ids.float().unsqueeze(-1))
        cache = encode(Tokenizer(), prefix, [14,3,8,4], 8, batch_size=2)
        self.assertEqual([i.truncated for i in cache], [True,False,False,False])
        self.assertEqual(cache[0].states.squeeze(-1).tolist(), [1,2,3,4,11,12,13,14])
        self.assertEqual(cache[0].offsets[-1], (13,14))
        class FakeModel:
            def eval(self): pass
            def __call__(self, features, mask):
                return (features.amax(dim=1),) * 3
        logits = predict_logits(FakeModel(), cache, batch_size=2)
        self.assertEqual(logits[0].squeeze().tolist(), [14,3,8,4])

    def test_unknown_targets_are_masked(self):
        presence = np.array([[False,True,True]])
        sentiment = np.array([[False,True,False]])
        data = SimpleNamespace(frame=SimpleNamespace(sentiment_manual=['Hỗn hợp']), presence_mask=presence,
                               sentiment_mask=sentiment, sentiment_y=np.array([['','positive','']]))
        y, a = targets(data)
        self.assertEqual(y.tolist(), [1])
        self.assertEqual(a.tolist(), [[-100,3,0]])
