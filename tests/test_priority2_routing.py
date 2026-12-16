"""P2 contract tests with independent input variants, separate from the frozen P1 sets."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unicodedata
import unittest
from unittest.mock import patch

import pandas as pd

from scripts import evaluate_priority2 as evaluation
from src.modeling.absa_runtime import ASPECTS, absa_prediction_rows
from src.modeling.partial_aspects import partial_opinions
from src.modeling.review_runtime import PARTIAL_SOURCE, classify_reviews, predict_review_aspects
from src.preprocessing.review_routing import REASONS, decide_review
from src.sentiment_schema import LABELS


class RoutingTests(unittest.TestCase):
    def check(self, expected, *samples):
        for sample in samples:
            with self.subTest(text=sample):
                decision = decide_review(sample)
                self.assertEqual(decision.status, expected, decision)
                if expected != 'analyze':
                    self.assertIn(decision.reason, REASONS)
                self.assertEqual(decision, decide_review(unicodedata.normalize('NFD', sample)))

    def test_advertising_and_reward(self):
        self.check('excluded', ' [QC] GIÁ RẺ, gọi ngay 0900 000 000', 'https://example.org/deal',
                   'Nhanh tay nhập mã giảm 20% khi mua sản phẩm!', 'NHAP MA DEAL123 GIAM GIA 30%',
                   'Tuyển cộng tác viên, inbox ngay để ứng tuyển', 'Viết thêm cho đủ 50 ký tự.',
                   'Hình ảnh chỉ mang tính chất minh họa, đăng để lấy xu.', 'Đánh giá kiếm xu thôi ạ')

    def test_off_topic_without_scope(self):
        self.check('excluded', 'Hôm nay trời thật đẹp!', 'Tối qua trận chung kết có ba bàn thắng.',
                   'Thuốc này không phải là thuốc và không thể thay thế thuốc điều trị.',
                   'Cảm ơn quý khách đã mua hàng, chúc bạn dùng tốt!', 'Đội khách thắng 3-0, đẹp mắt!')

    def test_neutral_question_and_factual(self):
        self.check('excluded', 'Chưa dùng, chưa biết chất lượng.', 'Tôi mua bản màu trắng.', 'Giá 98.000đ',
                   'Đã nhận được đơn hàng rồi ạ.', 'Shop ơi, hàng bao giờ về ạ?', 'Xin hỏi máy còn màu khác không?',
                   'Tạm ổn', 'Hàng cũng bình thường thôi', 'Tạm được.', 'Bình này có bền không shop?')

    def test_noise_does_not_swallow_short_clear_reviews(self):
        self.check('excluded', 'jkhhggg dhgjkh tthgjh', '....', 'qqqqqqqqqqqq', '0123456789')
        self.check('analyze', 'ok', 'ổn', 'tệ', 'êm', 'rẻ', 'Tốt!', 'ngon', 'hay', 'thất vọng', 'xinh xỉu')
        self.check('needs_review', '😐', 'T', 'rất nhẹ', 'dài quá', 'chất lượng', 'hơi nặng', 'Nhỏ ghê')

    def test_context_and_incomplete_clauses(self):
        self.check('needs_review', 'Giao hàng sớm, tuy nhiên…', 'Máy dùng vài hôm thì nó…',
                   'Bên trong hộp bị như trong hình ạ.', 'Quạt chạy hơi on.', 'Giá rẻ nhưng bao bì',
                   'Dịch vụ tốt, nhưng lúc đổi trả thì em chưa', 'Bàn phím dùng ổn nhưng tuyetttf',
                   'Độ bền rất…', 'Mùi hơi kho', 'Shop hỗ trợ tốt, còn cái kia với cái này thì sao?')

    def test_preserve_actual_experience_alongside_irrelevant_content(self):
        self.check('analyze', 'Dây bị đứt khi mở hộp, mình muốn trả lại.', 'Đang dùng bị sập nguồn, shop hỗ trợ giúp?',
                   'Shop ơi sao giao sai màu?', 'Tôi mua ngay lúc giảm giá, dùng tốt.',
                   'Đóng gói tốt, mua ngay đợt sale nên còn được tặng kèm đồ.', 'Mình nhập mã giảm 20%, rất ưng.',
                   'Tuy trời mưa, đôi giày này chống nước rất tốt.', 'Đội nhà thắng 2-1, áo đấu đẹp!',
                   'Chưa dùng thử nhưng giao hàng nhanh.', 'Shop đóng hàng kỹ. Hình ảnh chỉ để nhận xu.',
                   'Tạm ổn nhưng pin yếu', 'Tôi đã nhận được hàng, hộp vỡ.', 'Máy ồn quá, khó ngủ!',
                   'Mình bị giao sai màu. Cảm ơn quý khách là tin nhắn duy nhất của shop.',
                   'Mặt kính bị xước như vậy, sao lại giao hàng?', 'Cảm ơn shop tư vấn kỹ.',
                   'Máy chạy rất ổn.', 'Sản phẩm có vẻ không hiệu quả với mình.', 'Hàng chuẩn ;D')

    def test_repeated_text_and_short_codes(self):
        self.check('analyze', 'Bộ sạc USB-C hoạt động tốt', 'sp ok', 'tốt ' * 200)
        self.check('excluded', 'Đã nhận hàng. ' * 120)


class PartialEvidenceTests(unittest.TestCase):
    def test_clear_aspects_are_literal_and_locally_bound(self):
        text = ('Giao Hàng sớm, bao gói rất cẩn thận. Giá đắt. Thiết kế đẹp. Dịch vụ kém. '
                'Độ bền tốt. Chất lượng kém, nhưng em thấy…')
        actual = partial_opinions(text)
        self.assertEqual(set(actual), set(ASPECTS))
        self.assertEqual(actual['delivery'], {'positive': 'Giao Hàng sớm'})
        self.assertEqual(actual['quality'], {'negative': 'Chất lượng kém'})
        for opinions in actual.values():
            for phrase in opinions.values():
                self.assertIn(phrase, text)

    def test_quotes_conditions_questions_negation_and_bare_adjectives(self):
        for raw in ('Chưa thấy giao hàng nhanh', 'Nếu chất lượng tốt', 'Shop hứa giao sớm',
                    'Giao hàng nhanh?', 'Nghe nói thiết kế đẹp', 'Rất đẹp, nhanh, giá...',
                    'Giá rẻ đâu có đúng', 'Hình như chất lượng kém', '“Dịch vụ tốt”', 'Không gọn nhẹ'):
            with self.subTest(raw=raw):
                self.assertEqual(partial_opinions(raw), {})

    def test_order_fulfilment_is_separate_from_transit(self):
        result = partial_opinions('Giao hàng sớm, shop gửi nhầm mẫu, còn…')
        self.assertEqual(result, {'delivery': {'positive': 'Giao hàng sớm'},
                                  'service': {'negative': 'gửi nhầm mẫu'}})
        self.assertEqual(partial_opinions('Giao sai hàng, nhưng…'), {'service': {'negative': 'Giao sai hàng'}})

    def test_explicit_damage_does_not_create_multiple_aspects(self):
        result = partial_opinions('Hộp bị vỡ do vận chuyển, còn phần bên trong thì…')
        self.assertEqual(result, {'delivery': {'negative': 'Hộp bị vỡ do vận chuyển'}})


class ReviewRuntimeTests(unittest.TestCase):
    def fake_paths(self):
        return dict.fromkeys(('model', 'metadata', 'approval'), __file__)

    def test_block_before_prediction_with_positional_alignment(self):
        frame = pd.DataFrame({
            'comment_text_raw': ['Bền', 'Giá đắt, tuy nhiên…', ' ', 'Trời đẹp!', 'Ổn', 'Sai mẫu', 'Chưa dùng'],
            'comment_text': ['', '', 'Máy chạy hơi on', '', '', '', ''],
            'text_model': ['bền', 'stale', 'stale', 'stale', 'ổn', 'sai', 'stale'],
            'is_duplicate': [False, False, False, False, True, False, False],
            'platform': ['tiki'] * 5 + ['  mOcK_Other ', 'tiki'], 'rating': [1] * 7,
            'review_reason': ['Cần xem lại nhãn gốc'] * 7,
            'sentiment_manual': ['mixed'] * 7, 'final_quality_sentiment': ['positive'] * 7,
        }, index=[4, 4, 4, 8, 8, 3, 2])
        before = frame.copy(deep=True)
        with patch('src.modeling.sentiment_runtime._predict', return_value=(('positive',), 'digest')) as predict:
            output = predict_review_aspects(classify_reviews(frame, self.fake_paths()), None)
        self.assertEqual(predict.call_args.args[-1], ('bền',))
        self.assertEqual(output.sentiment_status.tolist(), ['predicted', 'needs_review', 'needs_review', 'excluded',
                                                          'not_eligible', 'not_eligible', 'excluded'])
        self.assertEqual(output.sentiment_predicted.tolist(), ['positive', '', '', '', '', '', ''])
        self.assertEqual(output.pred_price_sentiment.tolist(), ['', 'negative', '', '', '', '', ''])
        self.assertEqual(output.absa_prediction_status.tolist(), ['unavailable', 'predicted', 'needs_review',
                                                                 'excluded', 'not_eligible', 'not_eligible', 'excluded'])
        self.assertTrue(output.pred_quality_sentiment.eq('').all())
        pd.testing.assert_frame_equal(frame, before)
        pd.testing.assert_frame_equal(output[frame.columns], before)
        self.assertEqual(set(LABELS), {'negative', 'mixed', 'positive'})

    def test_legacy_and_technical_flags(self):
        frame = pd.DataFrame({
            'text': ['Chất lượng sản phẩm tốt', 'Đăng để kiếm xu', 'Shop đóng gói kỹ, viết thêm để lấy xu',
                     'Hàng ổn', 'Hàng ổn', 'https://example.org', '...', '😕', None, 'Tốt'],
            'text_model': ['quality', 'reward', 'pack', 'dup', 'pending', 'url', 'punct', 'emoji', 'blank', 'other'],
            'is_spam': ['True'] * 10, 'is_valid_for_text_analysis': ['False'] * 10,
            'spam_reason': ['DEFAULT_PLATFORM_TEMPLATE'] + ['COIN_FARMING_SPAM'] * 4 + ['EMPTY_TEXT'] * 4 + ['CUSTOM'],
            'filter_status': ['', '', '', 'DUPLICATE_REVIEW', 'PENDING_PREPARATION'] + [''] * 5,
        })
        with patch('src.modeling.sentiment_runtime._predict', return_value=(('positive', 'positive'), 'digest')) as p:
            result = classify_reviews(frame, self.fake_paths())
        self.assertEqual(p.call_args.args[-1], ('quality', 'pack'))
        self.assertEqual(result.review_restored.tolist(), [True, False, True] + [False] * 7)
        self.assertEqual(result.sentiment_status.tolist(), ['predicted', 'excluded', 'predicted', 'not_eligible',
                         'not_eligible', 'excluded', 'excluded', 'needs_review', 'not_eligible', 'not_eligible'])
        pd.testing.assert_frame_equal(result[frame.columns], frame)

    def test_oov_is_explicit_referral_without_overall_or_absa_model_signature(self):
        frame = pd.DataFrame({'text': ['Một từ hiếm'], 'text_model': ['unknown']})
        with patch('src.modeling.sentiment_runtime._predict', return_value=(('',), 'digest')):
            row = predict_review_aspects(classify_reviews(frame, self.fake_paths()), None).iloc[0]
        self.assertEqual(row.sentiment_status, 'needs_review')
        self.assertEqual(row.sentiment_reason, 'unrecognized')
        self.assertEqual(row.absa_prediction_status, 'needs_review')
        self.assertFalse(row.sentiment_model_sha256 or row.sentiment_predicted or row.absa_model_sha256)

    def test_partial_pairs_have_no_model_confidence_or_stale_predictions(self):
        frame = pd.DataFrame({'text': ['Giao sớm, lần sau giao chậm, nhưng…', 'Trời đẹp!'],
                              'sentiment_predicted': ['positive', 'positive'], 'pred_service_sentiment': ['mixed'] * 2,
                              'review_evidence_json': ['stale'] * 2})
        out = predict_review_aspects(classify_reviews(frame, {}), None)
        self.assertEqual(out.sentiment_predicted.tolist(), ['', ''])
        self.assertEqual(out.pred_service_sentiment.tolist(), ['', ''])
        self.assertEqual(json.loads(out.review_evidence_json.iat[0])['delivery'],
                         {'positive': 'Giao sớm', 'negative': 'giao chậm'})
        pairs = absa_prediction_rows(out)
        self.assertEqual(pairs.sentiment.tolist(), ['mixed'])
        self.assertEqual(pairs.prediction_source.tolist(), [PARTIAL_SOURCE])
        self.assertTrue(pairs.presence_probability.isna().all())
        self.assertTrue(pairs.sentiment_probability.isna().all())
        self.assertTrue(pairs.absa_model_sha256.eq('').all())

    def test_empty_input(self):
        result = predict_review_aspects(classify_reviews(pd.DataFrame(), {}), None)
        self.assertTrue(result.empty)
        self.assertIn('sentiment_status', result)
        self.assertIn('review_evidence_json', result)

    def test_score_export_is_read_only_on_check_or_drift(self):
        with TemporaryDirectory() as folder:
            dest = Path(folder) / 'p2'
            with self.assertRaises(ValueError):
                evaluation.save({'first.csv': b'1'}, dest, check=True)
            self.assertFalse(dest.exists())
            evaluation.save({'first.csv': b'1'}, dest, check=False)
            evaluation.save({'first.csv': b'1'}, dest, check=True)
            with self.assertRaises(ValueError):
                evaluation.save({'second.csv': b'2', 'first.csv': b'changed'}, dest, check=False)
            self.assertFalse((dest / 'second.csv').exists())
            self.assertEqual((dest / 'first.csv').read_bytes(), b'1')


if __name__ == '__main__':
    unittest.main()
