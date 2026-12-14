import json
from pathlib import Path
import tempfile
import unittest

from scripts import evaluate_priority1 as ev
from scripts import priority1_criteria as criteria


class CriteriaTests(unittest.TestCase):
    def test_thresholds_use_counts_before_rounding(self):
        for n, total, percent, maximum, expected in [
            (8, 9, 90, False, False), (9, 9, 90, False, True),
            (22, 25, 90, False, False), (23, 25, 90, False, True),
            (8, 165, 5, True, True), (9, 165, 5, True, False), (0, 0, 90, False, None),
        ]:
            with self.subTest(n=n, total=total):
                self.assertIs(criteria.ratio(n, total, percent, maximum=maximum)['passed'], expected)

    def test_review_is_not_an_overall_class(self):
        row = dict(sample_id='a', status='needs_review', overall='', notes='Chưa đủ ý',
                   text='Giao trễ nhưng', dataset='regression', label_source='ai_review', focus_group='incomplete',
                   evidence_json=json.dumps({'delivery': {'negative': 'Giao trễ'}}),
                   **dict.fromkeys(ev.ASPECTS, 'not_present'))
        row['delivery'] = 'negative'
        ev.validate_label(row)
        for value in ('negative', 'mixed', 'needs_review', 'need_review'):
            with self.assertRaisesRegex(ValueError, 'Overall'):
                ev.validate_label(dict(row, overall=value))
        p = dict(text_sha256=ev.digest(row['text']), sentiment_predicted='', sentiment_status='needs_review',
                 absa_prediction_status='predicted', **{f'pred_{a}_sentiment': '' for a in ev.ASPECTS})
        self.assertEqual(ev.evaluate_row(row, p)['full_ok'], 0)
        p['pred_delivery_sentiment'] = 'negative'
        scored = ev.evaluate_row(row, p)
        self.assertEqual((scored['routing_ok'], scored['overall_ok'], scored['full_ok']), (1, '', 1))
        p['pred_service_sentiment'] = 'negative'
        self.assertEqual(ev.evaluate_row(row, p)['full_ok'], 0)
        with self.assertRaises(ValueError):
            ev.evaluate_row(row, dict(p, sentiment_predicted='negative'))

    def test_silent_and_reviewed_answers_do_not_hide_rejected_rows(self):
        decision = dict(criteria=dict(spam_block_min_percent=90, review_referral_min_percent=90,
                                      valid_false_reject_max_percent=5), excluded_without_opinion=['q'])
        item = dict(sample_id='a', status='completed', routing_ok=0, model_status='excluded')
        rows = [item, dict(item, model_status='needs_review'), dict(item, model_status='no_vocabulary'),
                dict(item, status='excluded', routing_ok=1), dict(item, status='excluded', sample_id='q')]
        measures = criteria.routing_metrics(rows, decision)
        self.assertEqual(measures['spam_block']['total'], 1)
        self.assertEqual(measures['all_excluded']['total'], 2)
        self.assertEqual(measures['valid_false_reject']['count'], 1)
        self.assertEqual(measures['valid_sent_to_review'], 1)
        self.assertEqual(measures['valid_without_prediction']['count'], 3)

    def test_drift_and_user_decision_scope(self):
        row = dict(status='needs_review', overall='', dataset='challenge')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'labels.csv'
            path.write_bytes(b'version 1')
            decision = dict(status='user_reviewed_diagnostic', independent_acceptance=False, use_for_training=False,
                            sha256={path.name: criteria.sha(path)}, counts=dict(regression={}, challenge={'needs_review': 1}),
                            excluded_without_opinion=[])
            criteria.verify_review(decision, [path], {'x': row}, [row])
            with self.assertRaisesRegex(ValueError, 'coverage'):
                criteria.verify_review(decision, [path], {'x': row}, [])
            path.write_bytes(b'version 2')
            with self.assertRaisesRegex(ValueError, 'changed'):
                criteria.verify_review(decision, [path], {'x': row}, [row])

    def test_holdout_includes_abstentions_and_checks_identity(self):
        rows = [dict(review_id=str(i), text=str(i), sentiment_manual=v, annotation_status='labelled')
                for i, v in enumerate(['Tích cực', 'Tiêu cực', 'Hỗn hợp'])]
        rows.append(dict(review_id='other', annotation_status='excluded'))
        preds = {str(i): dict(text_sha256=ev.digest(str(i)), sentiment_predicted=value)
                 for i, value in enumerate(['positive', '', 'mixed'])}
        scores = criteria.holdout_scores(rows, preds)
        self.assertEqual((scores['scored'], scores['correct']), (3, 2))
        self.assertAlmostEqual(scores['macro_f1'], 2 / 3)
        with self.assertRaisesRegex(ValueError, 'coverage'):
            criteria.holdout_scores(rows, {})
        preds['1']['text_sha256'] = 'x'
        with self.assertRaisesRegex(ValueError, 'text mismatch'):
            criteria.holdout_scores(rows, preds)

    def test_candidate_requires_its_own_holdout_and_one_point_means_absolute(self):
        decision = dict(version='test', criteria=dict(spam_block_min_percent=90, review_referral_min_percent=90,
                        valid_false_reject_max_percent=5, holdout_max_drop_percentage_points=1))
        runtime = dict(scored=283, accuracy=0.78, macro_f1=0.76)
        result = criteria.report({}, decision, runtime, None)
        self.assertIsNone(result['holdout']['accuracy']['passed'])
        test = dict(scored=283, accuracy=0.77, macro_f1=0.74999)
        result = criteria.report({}, decision, runtime, test)['holdout']
        self.assertTrue(result['accuracy']['passed'])
        self.assertFalse(result['macro_f1']['passed'])

    @unittest.skipUnless(ev.DECISION.exists(), 'Requires the local reviewed diagnostic set')
    def test_reviewed_snapshot(self):
        rows = ev.inv.read(ev.OUT / 'needs_review.csv')
        self.assertEqual((len(rows), sum(r['dataset'] == 'regression' for r in rows)), (25, 14))
        self.assertTrue(all(r['status'] == 'needs_review' and r['overall'] == '' for r in rows))
        evidence = [json.loads(r['evidence_json']) for r in rows]
        self.assertEqual((sum(bool(x) for x in evidence), sum(map(len, evidence))), (7, 8))
        data = json.loads((ev.OUT / 'criteria.json').read_text('utf8'))['combined']
        self.assertEqual([data[key]['limit'] for key in ('spam_block', 'review_referral', 'valid_false_reject')],
                         [9, 23, 8])
        self.assertEqual(data['review_forced_overall'], 25)
