import unittest

from scripts import build_priority1_inventory as inv


class InventoryTests(unittest.TestCase):
    def test_pilot_supersedes_mixed_proposal(self):
        audit = dict(errors_vn=inv.ERRORS[2], proposed_overall_vn='Hỗn hợp')
        self.assertEqual(inv.flags_for('', audit, None), ['mixed', 'extra_aspect'])
        pilot = dict(final_status='completed', final_overall='positive')
        self.assertEqual(inv.flags_for('context', audit, pilot), ['context', 'extra_aspect'])
        pilot.update(final_status='needs_review', final_overall='')
        self.assertEqual(inv.flags_for('user_review', audit, pilot), ['extra_aspect', 'user_review'])

    def test_reject_unknown_group(self):
        with self.assertRaises(ValueError):
            inv.flags_for('context|invalid', {}, None)

    def test_exposure_includes_all_review_ids_and_normalized_text(self):
        case = dict(source_platform='Tiki', source_review_ids='1 | 2', source_product_id='p',
                    overlaps_train_review_id='True', overlaps_train_product='False',
                    overlaps_train_text='True', case_uid='x')
        splits = dict(train=dict(review_keys={('tiki', '2')}, product_keys=set(), texts={'rất tốt'}))
        self.assertEqual(inv.exposure(case, ' Rất_TỐT ', splits),
                         {('train', 'review_id'), ('train', 'text')})
        case['overlaps_train_text'] = 'False'
        with self.assertRaises(ValueError):
            inv.exposure(case, 'Rất tốt', splits)

    def test_unit_of_count_and_focus(self):
        a = dict(audit_uid='a', groups='context|target', source_rows=2, verdict=inv.ISSUE,
                 product_overlap='train', focus_group='context')
        b = dict(a, source_rows=1, verdict=inv.PENDING, focus_group='', product_overlap='none')
        data = inv.index(inv.summarize([a, b], [dict(focus_group='target')]), 'group')
        self.assertEqual(data['context']['audit_uids'], 1)
        self.assertEqual(data['target']['cases'], 2)
        self.assertEqual(data['target']['review_rows'], 3)
        self.assertEqual(data['target']['regression_focus'], 0)
        self.assertEqual(data['target']['challenge_pairs'], 1)
        self.assertEqual(data['context']['distinct_product_cases'], 1)
        self.assertEqual(data['context']['pending'], 1)

    @unittest.skipUnless((inv.SOURCE / 'phenomena.csv').is_file() and
                         (inv.queue.ACTIVE_SHARED_DIR / 'training_data.csv').is_file(),
                         'Requires local audit and active snapshot')
    def test_december_inventory(self):
        pool, audit, selected, pairs, meta = inv.inventory()
        self.assertEqual((len(pool), meta['unique_raw'], meta['review_rows']), (2504, 2470, 2507))
        self.assertEqual(len({r['product_id'] for r in pool if r['product_overlap'] == 'none'}), 1)
        self.assertEqual(meta['product_overlap']['none'], 57)
        self.assertEqual((len(selected), len(pairs)), (83, 59))
        self.assertTrue({'76', '8679'} <= {r['audit_uid'] for r in selected.values()})
        for row in inv.summarize(pool, pairs):
            self.assertEqual(row['cases'], row['proposed_issue'] + row['pending'])
            self.assertGreater(row['regression_focus'], 0)
            self.assertGreater(row['challenge_pairs'], 0)
        self.assertEqual([r['proposed_raw'] for r in inv.error_counts(pool, audit)],
                         [1071, 1269, 1501, 887, 85])
