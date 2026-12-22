"""Turn the choices of one annotator into the stored aspect-label fields."""
from __future__ import annotations

from src.modeling.absa_data import ASPECTS, GUIDELINE_VERSION, POLARITIES, UNRESOLVED_STATES
from src.storage.absa_store import ABSA_COLUMNS, absa_patch, original_text


NOT_MENTIONED = "not_mentioned"
UNRESOLVED = "unresolved"
WHOLE_REVIEW_NOTE = "Bằng chứng là cả nhận xét."


def _text(value) -> str:
    return value if isinstance(value, str) else ""


def has_aspect_labels(record) -> bool:
    return bool(record) and bool(_text(record.get("absa_guideline_version")).strip())


def aspect_choices(record) -> dict[str, str]:
    """What the stored label says about each aspect; a new review mentions none."""
    choices = dict.fromkeys(ASPECTS, NOT_MENTIONED)
    if has_aspect_labels(record):
        for aspect in ASPECTS:
            status = _text(record.get(f"absa_{aspect}_status"))
            if status == "confirmed":
                choices[aspect] = _text(record.get(f"absa_{aspect}_sentiment"))
            elif status in UNRESOLVED_STATES:
                choices[aspect] = UNRESOLVED
    return choices


def aspect_label_fields(text: str, choices: dict, previous=None, *, annotator: str = "", labelled_at: str = "") -> dict:
    """Return the full, validated aspect label, or nothing when there is nothing to store.

    A review without any chosen aspect gets no aspect label: the annotator may have
    judged only the overall sentiment, and "no aspect" would teach the model a claim
    nobody made. Unchanged aspects keep their original evidence.
    """
    before = aspect_choices(previous)
    labelled = has_aspect_labels(previous)
    choices = {aspect: choices.get(aspect, before[aspect]) for aspect in ASPECTS}
    same_text = labelled and original_text(previous) == text
    if choices == before and (same_text or not labelled):
        return {}
    # The separator between two pieces of evidence may also occur in a review.
    evidence = max(text.split(" || "), key=len)
    fields = {name: _text((previous or {}).get(name)) for name in ABSA_COLUMNS}
    pairs = []
    for aspect in ASPECTS:
        prefix, choice = f"absa_{aspect}_", choices[aspect]
        if choice in POLARITIES:
            pairs.append(f"{aspect}={choice}")
        if same_text and choice == before[aspect]:
            continue
        if choice in POLARITIES:
            fields.update({
                prefix + "status": "confirmed", prefix + "sentiment": choice, prefix + "notes": WHOLE_REVIEW_NOTE,
                prefix + "evidence_positive": evidence if choice != "negative" else "",
                prefix + "evidence_negative": evidence if choice != "positive" else "",
            })
        else:
            fields.update({
                prefix + "status": "needs_review" if choice == UNRESOLVED else "not_present",
                prefix + "sentiment": "", prefix + "notes": "",
                prefix + "evidence_positive": "", prefix + "evidence_negative": "",
            })
    complete = UNRESOLVED not in choices.values()
    fields.update(
        aspect_sentiment="; ".join(pairs), absa_guideline_version=GUIDELINE_VERSION,
        absa_complete="true" if complete else "false",
        absa_annotation_status="completed" if complete else "needs_review",
        absa_annotator_id=annotator, absa_label_source="manual", absa_annotated_at=labelled_at,
    )
    return absa_patch({**fields, "text": text})
