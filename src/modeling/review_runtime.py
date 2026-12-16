"""Review-level inference shared by the website, typed examples and P2 checks.

The low-level trained predictors stay available for the frozen P1 baseline.
Preparation columns belong to the source and are never edited or persisted here.
"""
from __future__ import annotations

import json

import pandas as pd

from src.modeling.absa_runtime import ASPECTS, apply_absa_model
from src.modeling.partial_aspects import partial_opinions
from src.modeling.sentiment_runtime import apply_sentiment_model
from src.preprocessing.review_routing import ANALYZE, REASONS, ReviewDecision, decide_review, has_opinion


SOURCE_TEXT = ('comment_text_raw', 'comment_text', 'text')
ROUTING_INPUTS = (*SOURCE_TEXT, 'platform', 'is_valid_for_text_analysis', 'is_valid_for_analysis',
                  'is_spam', 'spam_reason', 'is_duplicate', 'filter_status')
BLOCKED = ReviewDecision('not_eligible')
PARTIAL_SOURCE = 'explicit_review_evidence'


def _strings(frame, key, default=''):
    if key not in frame:
        return pd.Series(default, index=frame.index, dtype='string')
    return frame[key].astype('string').fillna('')


def _true(frame, key, default=False):
    return _strings(frame, key, str(default)).str.strip().str.casefold().isin(('true', '1', '1.0'))


def _inputs(frame):
    """Build an inference-only eligibility mask by position, including legacy flags."""
    inputs = frame.reset_index(drop=True)
    raw = _strings(inputs, SOURCE_TEXT[0])
    for key in SOURCE_TEXT[1:]:
        if key in inputs:
            raw = raw.where(raw.str.strip().ne(''), _strings(inputs, key))
    nonblank = raw.str.strip().ne('')
    blocked = (_true(inputs, 'is_duplicate')
               | _strings(inputs, 'platform').str.strip().str.casefold().str.startswith('mock_')
               | _strings(inputs, 'filter_status').str.strip().str.upper().isin(
                   ('PENDING_PREPARATION', 'DUPLICATE_REVIEW')))
    valid_key = 'is_valid_for_text_analysis' if 'is_valid_for_text_analysis' in inputs else 'is_valid_for_analysis'
    old_spam = _true(inputs, 'is_spam')
    old_valid = _true(inputs, valid_key, True)
    legacy = _strings(inputs, 'spam_reason').str.strip().str.upper()
    decisions = []
    restored = []
    has_source = any(k in inputs for k in SOURCE_TEXT)
    for text, present, technical, spam, valid, old_reason in zip(
            raw, nonblank, blocked, old_spam, old_valid, legacy, strict=True):
        restore = False
        if technical or (has_source and not present):
            decision = BLOCKED
        elif spam or not valid:
            decision = BLOCKED
            if spam and present:
                if old_reason in ('DEFAULT_PLATFORM_TEMPLATE', 'COIN_FARMING_SPAM'):
                    # Some historical templates are complete opinions. The mere
                    # presence of a reward disclaimer cannot erase a real defect.
                    candidate = decide_review(text)
                    if candidate.status == 'excluded':
                        decision = candidate
                    elif has_opinion(text.casefold()) or old_reason == 'DEFAULT_PLATFORM_TEMPLATE':
                        decision, restore = candidate, True
                    else:
                        decision = ReviewDecision('excluded', 'reward')
                elif old_reason == 'EMPTY_TEXT':
                    # The cleaner can strip a URL, emoji, or unusual script completely.
                    # Inspect the original and never score a stale segmented value.
                    candidate = decide_review(text)
                    decision = candidate if candidate != ANALYZE else ReviewDecision('needs_review', 'unrecognized')
                elif old_reason == 'REPETITIVE_CHAR_NOISE':
                    decision = ReviewDecision('excluded', 'noise')
        else:
            decision = decide_review(text) if present else ANALYZE
        decisions.append(decision)
        restored.append(restore)
    inputs['is_valid_for_text_analysis'] = [d.status == 'analyze' for d in decisions]
    inputs['is_spam'] = False  # All technical and content exclusions are in the mask above.
    return inputs, raw, decisions, restored


def _restore_columns(result, frame):
    for column in ('is_valid_for_text_analysis', 'is_spam'):
        if column in frame:
            result[column] = frame[column].array
        else:
            result.drop(columns=column, inplace=True)
    result.index = frame.index
    return result


def apply_bamibert_overall(frame: pd.DataFrame, *, max_rows: int | None = None) -> pd.DataFrame:
    """Apply the approved BamiBERT model to a complete, bounded scope.

    The dashboard uses this after its filters have reduced the population. A
    broad scope is returned unchanged so a CPU-only model cannot block the
    first page for hours. Offline P2/P5 callers keep the unbounded default.
    """
    from src.modeling.bamibert_runtime import apply_overall, enabled

    if enabled():
        return apply_overall(frame, max_rows=max_rows)
    return frame


def classify_reviews(frame: pd.DataFrame, paths: dict, *, use_bamibert: bool = True) -> pd.DataFrame:
    """Route before Overall. Human review never creates a fourth model class."""
    inputs, raw, decisions, restored = _inputs(frame)
    result = apply_sentiment_model(inputs, paths)
    codes = []
    for i, (decision, state) in enumerate(zip(decisions, result['sentiment_status'], strict=True)):
        if decision.status == 'analyze' and state in ('no_vocabulary', 'not_eligible') and raw.iat[i].strip():
            decision = ReviewDecision('needs_review', 'unrecognized')
        codes.append(decision.reason)
        if decision.status in ('excluded', 'needs_review'):
            result.at[i, 'sentiment_status'] = decision.status
            result.at[i, 'sentiment_display'] = ('Cần người nhận định' if decision.status == 'needs_review'
                                                  else 'Đã loại khỏi phân tích')
            result.at[i, 'sentiment_source'] = 'review_routing'
            result.at[i, 'sentiment_model_sha256'] = ''
    result['sentiment_reason'] = codes
    result['routing_reason_vn'] = [REASONS.get(code, '') for code in codes]
    result['review_restored'] = restored
    if use_bamibert:
        result = apply_bamibert_overall(result)
    return _restore_columns(result, frame)


def predict_review_aspects(
    frame: pd.DataFrame, bundle, *, bamibert_max_rows: int | None = None,
    use_bamibert: bool = True,
) -> pd.DataFrame:
    """Route before ABSA. On a referral only clear spans may emit an aspect."""
    inputs, raw, decisions, _ = _inputs(frame)
    # A model vocabulary miss is also a referral. Only a stricter restriction
    # can be propagated from Overall, never a polarity or a positive eligibility.
    if 'sentiment_status' in inputs:
        for i, state in enumerate(_strings(inputs, 'sentiment_status')):
            if state in ('excluded', 'needs_review') and decisions[i].status == 'analyze':
                decisions[i] = ReviewDecision(state)
                inputs.at[i, 'is_valid_for_text_analysis'] = False
    result = apply_absa_model(inputs, bundle)
    from src.modeling.bamibert_runtime import apply_aspects, enabled
    if use_bamibert and enabled():
        result = apply_aspects(result, max_rows=bamibert_max_rows)
    result['review_evidence_json'] = ''
    for i, decision in enumerate(decisions):
        if decision.status in ('excluded', 'needs_review'):
            result.at[i, 'absa_prediction_source'] = 'review_routing'
        if decision.status == 'excluded':
            result.at[i, 'absa_prediction_status'] = 'excluded'
        elif decision.status == 'needs_review':
            proof = partial_opinions(raw.iat[i])
            result.at[i, 'absa_prediction_status'] = 'predicted' if proof else 'needs_review'
            if not proof:
                continue
            pairs = []
            for aspect in ASPECTS:
                if aspect in proof:
                    sign = 'mixed' if len(proof[aspect]) == 2 else next(iter(proof[aspect]))
                    result.at[i, f'pred_{aspect}_sentiment'] = sign
                    pairs.append(f'{aspect}={sign}')
            result.at[i, 'aspect_sentiment_predicted'] = '; '.join(pairs)
            result.at[i, 'absa_prediction_source'] = PARTIAL_SOURCE
            result.at[i, 'review_evidence_json'] = json.dumps(proof, ensure_ascii=False)
    return _restore_columns(result, frame)
