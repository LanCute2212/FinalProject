"""SQL is authoritative; CSV snapshots isolate each training or testing run."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.storage.annotation_store import AnnotationStore, clean_annotations


FILENAMES = {"train": "training_data.csv", "test": "test_data.csv",
             "reference": "manual_labels_test.csv", "processed": "reviews_processed.csv"}
LEGACY_FILENAMES = {"train": "manual_labels.csv", "test": "manual_labels_test_independent.csv"}


class SharedAnnotations:
    def __init__(self, root, *, store_factory=AnnotationStore):
        self.root = Path(root)
        self.store_factory = store_factory

    @contextmanager
    def open(self):
        with self.store_factory() as store:
            frames = {}
            missing = store.missing_annotation_datasets()
            for name in missing:
                path = self.root / "data" / "processed" / FILENAMES[name]
                if not path.exists() and name in LEGACY_FILENAMES:
                    path = path.with_name(LEGACY_FILENAMES[name])
                frames[name] = pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False,
                                           dtype=dict.fromkeys(("platform", "product_id", "review_id"), "string")) if path.exists() else pd.DataFrame()
            if missing:
                store.initialize_annotations(frames)
            yield store

    def load_bundle(self, *, include_reviews=False):
        with self.open() as store:
            return store.load_annotation_bundle(include_reviews=include_reviews)

    def save_training(self, record, expected_version):
        with self.open() as store:
            return store.save_annotation("train", record, expected_version=expected_version)

    def save_test(self, row, sentiment, *, excluded=False, labelled_at="", expected_version):
        record = dict(row)
        record.update(sentiment_manual="" if excluded else sentiment, sentiment_source="" if excluded else "manual",
                      annotation_status="excluded" if excluded else "labelled", labelled_at=labelled_at)
        with self.open() as store:
            return store.save_annotation("test", record, expected_version=expected_version)

    def create_test(self, frame):
        with self.open() as store:
            store.create_annotation_test(frame)

    @contextmanager
    def snapshot(self, *, processed_frame=None):
        bundle = self.load_bundle(include_reviews=processed_frame is None)
        if processed_frame is not None:
            bundle["processed"] = processed_frame.copy(deep=False)
        with TemporaryDirectory(prefix="customer_voice_annotations_") as directory:
            paths = {}
            for name, filename in FILENAMES.items():
                frame = clean_annotations(bundle[name])
                if frame.empty and len(frame.columns) == 0:
                    frame = pd.DataFrame(columns=["platform", "product_id", "review_id", "text", "sentiment_manual", "sentiment_source", "annotation_status"])
                paths[name] = Path(directory) / filename
                frame.to_csv(paths[name], index=False, encoding="utf-8-sig")
            yield paths
