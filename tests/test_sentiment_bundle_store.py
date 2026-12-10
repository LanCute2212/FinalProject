"""A second machine receives the same confirmed datasets and frozen model."""
import hashlib
import tempfile
import unittest
from pathlib import Path

from src.storage.sentiment_bundle_store import materialize_bundle, pack_bundle


class SentimentBundleTests(unittest.TestCase):
    def bundle(self):
        files = {
            "training_data.csv": "review_id,sentiment_manual\nr1,Tích cực\n".encode("utf-8-sig"),
            "test_data.csv": b"review_id,sentiment_manual\nr2,negative\n",
            "training_snapshot.csv": b"review_id,text,label\nr1,good,positive\n",
            "sentiment_model.joblib": b"frozen model fixture",
            "sentiment_model_metadata.json": b"{}",
        }
        payload, manifest = pack_bundle(files, {"human_confirmed": True})
        digest = hashlib.sha256(payload).hexdigest()
        return files, (digest, digest, payload, manifest)

    def test_clean_machine_receives_canonical_datasets_and_original_model_inputs(self):
        files, bundle = self.bundle()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = materialize_bundle(root, bundle)
            self.assertEqual(paths["training"].name, "training_data.csv")
            self.assertEqual(paths["test"].name, "test_data.csv")
            self.assertNotEqual(paths["training"], paths["model_training"])
            self.assertTrue(paths["human_confirmed"])
            approval_time = paths["approval"].stat().st_mtime_ns
            for name, expected in files.items():
                self.assertEqual((paths["evaluation"] / name).read_bytes(), expected)
            self.assertEqual(materialize_bundle(root, bundle)["model"], paths["model"])
            self.assertEqual(paths["approval"].stat().st_mtime_ns, approval_time)

    def test_altered_archive_is_rejected_before_using_files(self):
        _, (digest, archive_hash, payload, manifest) = self.bundle()
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "mã kiểm tra"):
                materialize_bundle(Path(directory), (digest, archive_hash, payload + b"changed", manifest))

    def test_file_manifest_must_match_archive(self):
        _, (digest, archive_hash, payload, manifest) = self.bundle()
        manifest["files"].pop("training_data.csv")
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "Danh sách"):
                materialize_bundle(Path(directory), (digest, archive_hash, payload, manifest))

    def test_parent_paths_are_not_valid_bundle_filenames(self):
        with self.assertRaises(ValueError):
            pack_bundle({"../training_data.csv": b"unexpected"}, {})


if __name__ == "__main__":
    unittest.main()
