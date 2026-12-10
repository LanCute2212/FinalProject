"""Masked ABSA TF-IDF baseline with product-grouped, train-only selection.

An aspect's presence target means a polarized opinion pair, not every mention.
Unresolved targets are ignored independently, rather than turned into negatives.
Only review text enters the vectorizer; labels, stars and evidence never do.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import FeatureUnion


ASPECTS = ("quality", "price", "design", "durability", "packaging", "delivery", "service")
POLARITIES = ("positive", "negative", "mixed")
SCHEMA_ID = "absa_v3_20261211"


@dataclass
class ConstantHead:
    """Honest fallback: predict the only observed class, never invent a class."""

    value: Any

    @property
    def classes_(self):
        return np.asarray([self.value])

    def predict(self, features):
        return np.full(features.shape[0], self.value)

    def predict_proba(self, features):
        return np.ones((features.shape[0], 1), dtype=float)


def make_features():
    return FeatureUnion([
        ("word", TfidfVectorizer(
            analyzer="word", token_pattern=r"(?u)\b\w+\b", ngram_range=(1, 2),
            min_df=1, max_features=30000, sublinear_tf=True, dtype=np.float32,
        )),
        ("char", TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), min_df=1,
            max_features=30000, sublinear_tf=True, dtype=np.float32,
        )),
    ])


def _validate_dataset(dataset):
    n = len(dataset.texts)
    shape = (n, len(ASPECTS))
    for field in ("presence_y", "presence_mask", "sentiment_y", "sentiment_mask"):
        if np.asarray(getattr(dataset, field)).shape != shape:
            raise ValueError(f"ABSA {field} must have shape {shape}.")
    if len(dataset.products) != n or len(dataset.complete) != n or len(dataset.keys) != n:
        raise ValueError("ABSA identity, text and target lengths differ.")
    sy = np.asarray(dataset.sentiment_y, dtype=object)
    sm = np.asarray(dataset.sentiment_mask, dtype=bool)
    pm = np.asarray(dataset.presence_mask, dtype=bool)
    py = np.asarray(dataset.presence_y)
    if np.any(~np.isin(py[pm], [0, 1])):
        raise ValueError("Known opinion-presence targets must be binary.")
    if np.any(~np.isin(sy[sm], POLARITIES)):
        raise ValueError("Known ABSA sentiment target outside three polarities.")
    if np.any(sm & (~pm | (py != 1))):
        raise ValueError("Sentiment supervision requires known positive presence.")
    if np.any(pm & (py == 1) & ~sm):
        raise ValueError("A confirmed opinion pair must have sentiment supervision.")


def _head(features, targets, *, class_weight, random_state):
    classes = np.unique(targets)
    if not len(classes):
        return None
    if len(classes) == 1:
        return ConstantHead(classes[0])
    model = LogisticRegression(
        C=1.0, class_weight=class_weight, solver="lbfgs", max_iter=1000,
        tol=1e-3, random_state=random_state,
    )
    model.fit(features, targets)
    return model


def _class_counts(values, classes):
    return {str(label): int(np.sum(values == label)) for label in classes}


@dataclass
class AbsaBaselineModel:
    features: Any
    presence_heads: list
    sentiment_heads: list
    training_support: dict
    class_weight: str | None
    presence_threshold: float = 0.5
    guideline_version: str = SCHEMA_ID

    def _predict_features(self, features):
        n = features.shape[0]
        covered = np.asarray(features.getnnz(axis=1)).ravel() > 0
        presence_prob = np.zeros((n, len(ASPECTS)), dtype=float)
        polarity_prob = np.zeros((n, len(ASPECTS), len(POLARITIES)), dtype=float)
        conditional = np.full((n, len(ASPECTS)), "", dtype=object)
        for j, (presence_head, sentiment_head) in enumerate(zip(self.presence_heads, self.sentiment_heads)):
            if presence_head is not None:
                classes = list(presence_head.classes_)
                if 1 in classes:
                    presence_prob[:, j] = presence_head.predict_proba(features)[:, classes.index(1)]
            if sentiment_head is not None:
                values = sentiment_head.predict_proba(features)
                for k, label in enumerate(sentiment_head.classes_):
                    polarity_prob[:, j, POLARITIES.index(str(label))] = values[:, k]
                conditional[:, j] = np.asarray(POLARITIES, dtype=object)[np.argmax(polarity_prob[:, j], axis=1)]
        # No vocabulary is an explicit abstention, not a fabricated label.
        conditional[~covered] = ""
        presence = (presence_prob >= self.presence_threshold) & (conditional != "") & covered[:, None]
        sentiments = np.where(presence, conditional, "")
        return {
            "presence": presence, "sentiment": sentiments,
            "conditional_sentiment": conditional,
            "presence_probability": presence_prob,
            "polarity_probability": polarity_prob,
            "covered": covered,
        }

    def predict_arrays(self, texts):
        values = np.asarray(texts, dtype=str)
        if not len(values):
            # sklearn's vectorizers reject empty input batches.
            return {
                "presence": np.zeros((0, 7), dtype=bool),
                "sentiment": np.empty((0, 7), dtype=object),
                "conditional_sentiment": np.empty((0, 7), dtype=object),
                "presence_probability": np.zeros((0, 7)),
                "polarity_probability": np.zeros((0, 7, 3)),
                "covered": np.zeros(0, dtype=bool),
            }
        return self._predict_features(self.features.transform(values))

    def predict_texts(self, texts):
        """Infer opinion pairs from raw text alone; probabilities are uncalibrated."""
        values = np.asarray(texts, dtype=str)
        return prediction_frame(self.predict_arrays(values), values)


def _fit_heads(dataset, features, matrix, *, class_weight, random_state):
    presence_heads, sentiment_heads, support = [], [], {}
    for j, a in enumerate(ASPECTS):
        pm = np.asarray(dataset.presence_mask[:, j], dtype=bool)
        sm = np.asarray(dataset.sentiment_mask[:, j], dtype=bool)
        presence_values = np.asarray(dataset.presence_y[:, j], dtype=int)[pm]
        sentiment_values = np.asarray(dataset.sentiment_y[:, j], dtype=str)[sm]
        presence_head = _head(matrix[pm], presence_values, class_weight=class_weight, random_state=random_state)
        sentiment_head = _head(matrix[sm], sentiment_values, class_weight=class_weight, random_state=random_state)
        presence_heads.append(presence_head)
        sentiment_heads.append(sentiment_head)
        support[a] = {
            "known_presence_rows": int(pm.sum()),
            "opinion_presence": _class_counts(presence_values, (0, 1)),
            "sentiment": _class_counts(sentiment_values, POLARITIES),
            "unobserved_sentiment_classes": [s for s in POLARITIES if not np.any(sentiment_values == s)],
            "presence_estimator": "unavailable" if presence_head is None else "constant" if isinstance(presence_head, ConstantHead) else "logistic_regression",
            "sentiment_estimator": "unavailable" if sentiment_head is None else "constant" if isinstance(sentiment_head, ConstantHead) else "logistic_regression",
        }
    return AbsaBaselineModel(features, presence_heads, sentiment_heads, support, class_weight)


def _fit_features(dataset):
    # Pending whole-row spam is not allowed to contribute even a vocabulary.
    eligible = np.any(dataset.presence_mask, axis=1) | np.any(dataset.sentiment_mask, axis=1)
    eligible &= np.asarray([bool(str(t).strip()) for t in dataset.texts])
    if not np.any(eligible):
        raise ValueError("No known ABSA training targets with nonempty text.")
    features = make_features()
    features.fit(np.asarray(dataset.texts, dtype=str)[eligible])
    return features, features.transform(np.asarray(dataset.texts, dtype=str))


def fit_baseline(dataset, *, class_weight=None, random_state=42):
    """Fit one specified baseline on a training dataset, without loading test."""
    _validate_dataset(dataset)
    if class_weight not in (None, "balanced"):
        raise ValueError("Only prespecified None/balanced class-weight candidates are supported.")
    features, matrix = _fit_features(dataset)
    return _fit_heads(dataset, features, matrix, class_weight=class_weight, random_state=random_state)


def _division(numerator, denominator):
    return float(numerator / denominator) if denominator else None


def _prf(tp, fp, fn):
    return {
        "true_positive": int(tp), "false_positive": int(fp), "false_negative": int(fn),
        "precision": _division(tp, tp + fp), "recall": _division(tp, tp + fn),
        "f1": _division(2 * tp, 2 * tp + fp + fn),
        "support": int(tp + fn), "predicted": int(tp + fp),
    }


def _mean_zero_filled(values):
    return float(np.mean([0.0 if value is None else value for value in values])) if values else None


def _sentiment_metrics(truth, predicted):
    per_class = {}
    for label in POLARITIES:
        is_true, is_pred = truth == label, predicted == label
        per_class[label] = _prf(np.sum(is_true & is_pred), np.sum(~is_true & is_pred), np.sum(is_true & ~is_pred))
    supported = [v["f1"] for v in per_class.values() if v["support"] > 0]
    return {
        "rows": int(len(truth)),
        "accuracy": float(np.mean(truth == predicted)) if len(truth) else None,
        "macro_f1_all_three_zero_filled": _mean_zero_filled([v["f1"] for v in per_class.values()]),
        "macro_f1_supported_classes": _mean_zero_filled(supported),
        "per_class": per_class,
        "confusion_labels": list(POLARITIES),
        "confusion_matrix": [[int(np.sum((truth == t) & (predicted == p))) for p in POLARITIES] for t in POLARITIES],
        "no_prediction_rows": int(np.sum(predicted == "")),
    }


def _evaluate_arrays(dataset, prediction):
    """Score only known targets; review exact match requires all targets known."""
    _validate_dataset(dataset)
    per_aspect, joint_classes = {}, {}
    total_tp = total_fp = total_fn = 0
    present = prediction["presence"]
    predicted_sentiment = prediction["sentiment"]
    conditional = prediction["conditional_sentiment"]
    for j, a in enumerate(ASPECTS):
        mask = np.asarray(dataset.presence_mask[:, j], dtype=bool)
        truth_presence = np.asarray(dataset.presence_y[:, j], dtype=int)[mask] == 1
        pred_presence = present[mask, j]
        presence_metric = _prf(
            np.sum(truth_presence & pred_presence),
            np.sum(~truth_presence & pred_presence),
            np.sum(truth_presence & ~pred_presence),
        )
        presence_metric["known_rows"] = int(mask.sum())
        presence_metric["true_negative"] = int(np.sum(~truth_presence & ~pred_presence))
        gold = np.where(truth_presence, np.asarray(dataset.sentiment_y, dtype=object)[mask, j], "")
        pred = predicted_sentiment[mask, j]
        same_pair = (gold == pred) & (gold != "")
        tp = int(np.sum(same_pair))
        fp = int(np.sum((pred != "") & ~same_pair))
        fn = int(np.sum((gold != "") & ~same_pair))
        joint_metric = _prf(tp, fp, fn)
        total_tp += tp
        total_fp += fp
        total_fn += fn
        for label in POLARITIES:
            gt, pr = gold == label, pred == label
            joint_classes[f"{a}={label}"] = _prf(np.sum(gt & pr), np.sum(~gt & pr), np.sum(gt & ~pr))
        sentiment_mask = np.asarray(dataset.sentiment_mask[:, j], dtype=bool)
        per_aspect[a] = {
            "presence": presence_metric,
            "joint_pair": joint_metric,
            "sentiment_given_gold_aspect": _sentiment_metrics(
                np.asarray(dataset.sentiment_y, dtype=object)[sentiment_mask, j], conditional[sentiment_mask, j],
            ),
            "unresolved_presence_targets_masked": int(np.sum(~mask)),
        }
    complete = np.asarray(dataset.complete, dtype=bool)
    # Defensive check: incomplete annotation must never enter exact-match scoring.
    if np.any(complete & ~np.all(dataset.presence_mask, axis=1)):
        raise ValueError("Complete ABSA rows contain unknown presence targets.")
    gold_pairs = np.where(np.asarray(dataset.presence_y) == 1, np.asarray(dataset.sentiment_y, dtype=object), "")
    exact = np.all(gold_pairs == predicted_sentiment, axis=1)
    aspect_f1s = [r["joint_pair"]["f1"] for r in per_aspect.values()]
    active_aspect_f1s = [r["joint_pair"]["f1"] for r in per_aspect.values() if r["joint_pair"]["support"] > 0]
    supported_class_f1s = [r["f1"] for r in joint_classes.values() if r["support"] > 0]
    return {
        "rows": int(len(dataset.texts)),
        "complete_rows_for_exact_match": int(complete.sum()),
        "exact_match_correct_rows": int(np.sum(exact & complete)),
        "exact_match_accuracy_complete_rows": _division(int(np.sum(exact & complete)), int(complete.sum())),
        "no_vocabulary_rows": int(np.sum(~prediction["covered"])),
        "joint_pair_micro": _prf(total_tp, total_fp, total_fn),
        "joint_pair_macro_aspect_f1": _mean_zero_filled(aspect_f1s),
        "joint_pair_macro_supported_aspects_f1": _mean_zero_filled(active_aspect_f1s),
        "joint_pair_macro_21_classes_zero_filled": _mean_zero_filled([v["f1"] for v in joint_classes.values()]),
        "joint_pair_macro_supported_classes_f1": _mean_zero_filled(supported_class_f1s),
        "per_aspect": per_aspect,
        "joint_pair_per_class": joint_classes,
        "metric_conventions": {
            "selection": "Mean fold joint_pair_macro_aspect_f1: equal weight for all seven aspects, undefined F1 zero-filled only in this macro.",
            "individual_undefined": "An individual PRF division with zero denominator is null; no true and no predicted examples yields null F1.",
            "supported_macro": "Average F1 only for aspects/classes with positive gold support; reported alongside fixed-label macro, never substituted silently.",
            "mask": "An unresolved aspect is excluded from all metrics for that aspect, including false positives; other known targets in that review remain usable.",
            "joint": "A wrong polarity on a present aspect counts as both a false positive and a false negative pair.",
            "sentiment_given_gold_aspect": "Conditional sentiment prediction on confirmed gold aspects, independent of predicted presence; end-to-end performance is joint_pair.",
            "exact_match": "All seven emitted pairs must match; only complete review annotations qualify.",
        },
    }


def prediction_frame(prediction, texts, keys=None):
    n = len(texts)
    result = pd.DataFrame({"text": list(texts)})
    if keys is not None:
        for j, name in enumerate(("platform", "product_id", "review_id")):
            result[name] = [key[j] for key in keys]
    result["aspect_sentiment_predicted"] = [
        "; ".join(f"{a}={prediction['sentiment'][i, j]}" for j, a in enumerate(ASPECTS) if prediction["sentiment"][i, j]) for i in range(n)
    ]
    result["prediction_status"] = np.where(prediction["covered"], "predicted", "no_vocabulary")
    for j, a in enumerate(ASPECTS):
        result[f"pred_{a}_sentiment"] = prediction["sentiment"][:, j]
        result[f"pred_{a}_presence_probability"] = prediction["presence_probability"][:, j]
        for k, s in enumerate(POLARITIES):
            result[f"pred_{a}_{s}_conditional_probability"] = prediction["polarity_probability"][:, j, k]
    return result


def evaluate_baseline(model, dataset):
    prediction = model.predict_arrays(dataset.texts)
    report = _evaluate_arrays(dataset, prediction)
    report["model_class_weight"] = model.class_weight
    report["model_training_support"] = model.training_support
    report["probability_note"] = "Classifier probabilities are uncalibrated scores, not a guarantee of correctness. Presence threshold fixed at 0.5 before evaluation."
    return report, prediction_frame(prediction, dataset.texts, dataset.keys)


def train_select_baseline(dataset, *, random_state=42, n_splits=3):
    """Compare two prespecified weights using only product-grouped train folds."""
    _validate_dataset(dataset)
    unique_groups = np.unique(dataset.products)
    folds = min(int(n_splits), len(unique_groups))
    if folds < 2:
        raise ValueError("At least two distinct training products are required for grouped selection.")
    splits = list(GroupKFold(n_splits=folds).split(dataset.texts, groups=dataset.products))
    candidates = {"unweighted": {"class_weight": None, "folds": []}, "balanced": {"class_weight": "balanced", "folds": []}}
    split_info = []
    for index, (train_index, validation_index) in enumerate(splits, start=1):
        development = dataset.subset(train_index)
        validation = dataset.subset(validation_index)
        assert not set(development.products) & set(validation.products)
        features, matrix = _fit_features(development)
        validation_matrix = features.transform(np.asarray(validation.texts, dtype=str))
        split_info.append({
            "fold": index,
            "train_rows": int(len(train_index)), "validation_rows": int(len(validation_index)),
            "train_products": sorted(set(map(str, development.products))),
            "validation_products": sorted(set(map(str, validation.products))),
            "feature_fit_scope": "Only outer-train rows with any known target; no validation or held-out test text.",
        })
        for name, candidate in candidates.items():
            model = _fit_heads(development, features, matrix, class_weight=candidate["class_weight"], random_state=random_state)
            report = _evaluate_arrays(validation, model._predict_features(validation_matrix))
            candidate["folds"].append({"fold": index, "metrics": report, "training_support": model.training_support})
    for candidate in candidates.values():
        scores = [r["metrics"]["joint_pair_macro_aspect_f1"] for r in candidate["folds"]]
        candidate["mean_joint_pair_macro_aspect_f1"] = float(np.mean(scores))
        candidate["std_joint_pair_macro_aspect_f1"] = float(np.std(scores, ddof=1)) if folds > 1 else 0.0
        candidate["mean_joint_pair_micro_f1"] = _mean_zero_filled([r["metrics"]["joint_pair_micro"]["f1"] for r in candidate["folds"]])
    # Insertion order deterministically favors unweighted when scores tie.
    selected = max(candidates, key=lambda name: candidates[name]["mean_joint_pair_macro_aspect_f1"])
    final = fit_baseline(dataset, class_weight=candidates[selected]["class_weight"], random_state=random_state)
    report = {
        "protocol": "product_grouped_train_only_model_selection",
        "fold_count": folds, "random_state": int(random_state),
        "selection_metric": "mean_joint_pair_macro_aspect_f1",
        "selected_candidate": selected, "selected_class_weight": candidates[selected]["class_weight"],
        "candidate_results": candidates, "splits": split_info,
        "feature_spec": {"word_ngram": [1, 2], "char_wb_ngram": [3, 5], "max_word_features": 30000, "max_char_features": 30000, "text_only": True},
        "classifier": {"name": "LogisticRegression", "C": 1.0, "presence_threshold": 0.5, "class_weight_candidates": [None, "balanced"]},
        "final_training_support": final.training_support,
        "test_used_for_selection": False,
        "interpretation": "Development model-selection scores, not an unbiased independent test result. One shared feature fit per fold is reused for both candidates. Missing sentiment classes cannot be learned or emitted. Constants are documented fallbacks, not learned multi-class models.",
    }
    return final, report
