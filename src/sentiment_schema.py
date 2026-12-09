"""The human-labelled review task; separate from rating groups and ABSA rules."""

SCHEMA_ID = "review_sentiment_positive_negative_mixed_v1"
LABELS = ("negative", "mixed", "positive")
LABEL_NAMES = {"negative": "Tiêu cực", "mixed": "Hỗn hợp", "positive": "Tích cực"}
LABEL_MAP = {name: label for label, name in LABEL_NAMES.items()}
SENTIMENT_CHOICES = tuple(LABEL_NAMES[label] for label in LABELS)
EXCLUDE_CHOICE = "Bỏ qua: không có cảm xúc hoặc chưa đủ thông tin"
LEGACY_NEUTRAL = frozenset({"neutral", "trung tính", "trung lập"})


def label_needs_review(record):
    if record is None:
        return True
    if record.get("annotation_status") == "excluded":
        return False
    return record.get("annotation_status") == "needs_review" or record.get("sentiment_manual") not in SENTIMENT_CHOICES


def compatible_model(metadata):
    return (isinstance(metadata, dict) and metadata.get("label_schema") == SCHEMA_ID
            and isinstance(metadata.get("classes"), (list, tuple))
            and all(isinstance(value, str) for value in metadata["classes"])
            and set(metadata["classes"]) == set(LABELS))
