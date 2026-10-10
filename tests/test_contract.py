"""Engineering fixtures only: these are not disease training/evaluation images."""
import copy
import io
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from maize_common import (CLASS_NAMES, SOURCE_FOLDERS, PREPROCESSING,
                          prepare_image, collect_unique, split_rows, sha256_file)
from inference import ModelUnavailable, load_artifacts, predict_image, validate_metadata

class ContractTests(unittest.TestCase):
    def test_rgb_resize_and_raw_range(self):
        arr = prepare_image(Image.new("L", (17, 31), 255))
        self.assertEqual(arr.shape, (256, 256, 3))
        self.assertEqual(arr.dtype, np.float32)
        self.assertTrue(np.all(arr == 255))

    def test_bytes_and_pil_share_preprocessing(self):
        source = Image.fromarray(np.arange(60 * 70 * 3, dtype=np.uint8).reshape(60, 70, 3))
        buffer = io.BytesIO()
        source.save(buffer, format="PNG")
        np.testing.assert_array_equal(prepare_image(source), prepare_image(buffer.getvalue()))

    def test_missing_model_blocks_without_tensorflow(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ModelUnavailable):
                load_artifacts(directory)

    def test_metadata_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "maize_disease_detection_model.keras"
            path.write_bytes(b"unit test fixture; not a model")
            metadata = {"schema_version": 1, "training_completed": True,
                "class_names": CLASS_NAMES, "input_shape": [None, 256, 256, 3],
                "preprocessing": PREPROCESSING, "output_activation": "softmax",
                "model_file": path.name, "model_sha256": sha256_file(path)}
            validate_metadata(metadata, path)  # Metadata validation only; not loading weights.
            changes = {"class_names": list(reversed(CLASS_NAMES)),
                       "model_sha256": "bad", "training_completed": False,
                       "input_shape": [None, 224, 224, 3], "preprocessing": {}}
            for key, value in changes.items():
                bad = copy.deepcopy(metadata)
                bad[key] = value
                with self.subTest(key=key), self.assertRaises(ModelUnavailable):
                    validate_metadata(bad, path)

    def test_deduplicate_before_reproducible_split(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for label, name in enumerate(SOURCE_FOLDERS):
                folder = root / name
                folder.mkdir()
                for i in range(12):
                    Image.new("RGB", (5, 6), (label * 40, i * 15, 2)).save(folder / f"{i:02}.png")
            first = root / SOURCE_FOLDERS[0] / "00.png"
            (first.parent / "copy.png").write_bytes(first.read_bytes())
            with Image.open(first) as image:
                image.save(first.parent / "different_encoding.png", compress_level=0)
            rows, duplicates = collect_unique(root)
            self.assertEqual(len(rows), 48)
            self.assertEqual(len(duplicates), 2)
            split = split_rows(rows)
            self.assertEqual(split, split_rows(rows))
            for a, b in (("train", "test"), ("train", "validation"), ("validation", "test")):
                for key in ("sha256", "pixel_sha256"):
                    self.assertFalse({r[key] for r in split[a]} & {r[key] for r in split[b]})
            for entries in split.values():
                self.assertEqual({r["label"] for r in entries}, {0, 1, 2, 3})
            (root / SOURCE_FOLDERS[1] / "conflict.png").write_bytes(first.read_bytes())
            with self.assertRaisesRegex(ValueError, "Conflicting"):
                collect_unique(root)

    def test_invalid_probabilities_rejected(self):
        class InvalidOutput:
            def __init__(self, result):
                self.result = result
            def __call__(self, batch, training=False):
                return self.result
        for result in ([[float("nan"), 0, 0, 1]], [[1, 1, 1, 1]], [[0, 1]], [[-1, 0, 0, 2]]):
            with self.subTest(result=result), self.assertRaises(ModelUnavailable):
                predict_image(InvalidOutput(result), Image.new("RGB", (8, 8)))

if __name__ == "__main__":
    unittest.main()
