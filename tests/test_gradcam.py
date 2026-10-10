"""Actual exported-model checks using engineering images, not disease evaluation."""
import io
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from inference import load_artifacts, predict_image, predict_probabilities
from maize_common import CLASS_NAMES, prepare_image, sha256_file
from gradcam import GradCAM, GradCAMUnavailable, overlay_heatmap

ROOT = Path(__file__).resolve().parents[1]


class GradCAMTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.metadata = load_artifacts(ROOT)
        cls.explainer = GradCAM(cls.model)
        # Deterministic non-leaf fixture; never presented as a clinical result.
        cls.source = Image.fromarray(np.random.default_rng(42).integers(
            0, 256, (180, 300, 3), dtype=np.uint8))

    def test_all_four_classes_and_unchanged_model(self):
        self.assertEqual(CLASS_NAMES, ['Blight', 'Common Rust', 'Gray Leaf Spot', 'Healthy'])
        self.assertEqual(self.metadata['class_names'], CLASS_NAMES)
        batch = prepare_image(self.source)[None]
        before = np.asarray(self.model(batch, training=False)).copy()
        weights = [v.numpy().copy() for v in self.model.variables]
        flags = [layer.trainable for layer in self.model.layers]
        prediction = predict_image(self.model, self.source)
        np.testing.assert_array_equal(predict_probabilities(self.model, self.source), before[0])
        original_index = int(np.argmax(before[0]))
        self.assertEqual(prediction, (original_index, round(float(before[0, original_index]) * 100, 2)))
        maps = []
        for index in range(4):
            with self.subTest(class_name=CLASS_NAMES[index]):
                result = self.explainer.generate(self.source, index)
                self.assertEqual(result.class_index, index)
                self.assertTrue(result.layer_name.endswith('/Conv_1'))
                self.assertEqual(result.heatmap.shape, (8, 8))
                self.assertTrue(np.isfinite(result.heatmap).all())
                self.assertGreaterEqual(float(result.heatmap.min()), 0)
                self.assertLessEqual(float(result.heatmap.max()), 1)
                self.assertEqual(result.overlay.size, self.source.size)
                self.assertEqual(result.overlay.mode, 'RGB')
                maps.append(result.heatmap)
        self.assertTrue(any(not np.array_equal(maps[0], m) for m in maps[1:]))
        self.assertEqual(self.explainer.generate(self.source).class_index, prediction[0])
        np.testing.assert_array_equal(before, self.model(batch, training=False))
        self.assertEqual(prediction, predict_image(self.model, self.source))
        for old, current in zip(weights, self.model.variables):
            np.testing.assert_array_equal(old, current.numpy())
        self.assertEqual(flags, [layer.trainable for layer in self.model.layers])
        self.assertEqual(self.model.layers[-1].get_config()['activation'], 'softmax')
        self.assertEqual(sha256_file(ROOT / self.metadata['model_file']), self.metadata['model_sha256'])

    def test_bytes_and_pil_match(self):
        stream = io.BytesIO()
        self.source.save(stream, format='PNG')
        stream.seek(0, 2)  # Upload may already have been read by prediction.
        a = self.explainer.generate(stream)
        b = self.explainer.generate(self.source)
        np.testing.assert_array_equal(a.heatmap, b.heatmap)
        np.testing.assert_array_equal(a.overlay, b.overlay)

    def test_invalid_class_and_image(self):
        for index in [-1, 4, True, 0.5]:
            with self.subTest(index=index), self.assertRaises(GradCAMUnavailable):
                self.explainer.generate(self.source, index)
        with self.assertRaises(Exception):
            self.explainer.generate(b'not an image')

    def test_zero_and_invalid_overlays(self):
        np.testing.assert_array_equal(self.source, overlay_heatmap(self.source, np.zeros((8, 8))))
        for heatmap in [np.full((8, 8), np.nan), np.ones((8, 8)) * 2, np.zeros((0, 0))]:
            with self.assertRaises(GradCAMUnavailable):
                overlay_heatmap(self.source, heatmap)

    def test_no_positive_signal_is_explicit(self):
        # Zero gradients exercise the edge case without altering trained weights.
        import tensorflow as tf
        with patch.object(tf.GradientTape, 'gradient',
                          side_effect=lambda target, sources: tf.zeros_like(sources)):
            result = self.explainer.generate(self.source)
        self.assertFalse(result.has_positive_signal)
        self.assertTrue(np.all(result.heatmap == 0))
        np.testing.assert_array_equal(result.original, result.overlay)

    def test_disconnected_gradients_fail(self):
        import tensorflow as tf
        with patch.object(tf.GradientTape, 'gradient', return_value=None):
            with self.assertRaises(GradCAMUnavailable):
                self.explainer.generate(self.source)

    def test_streamlit_success_and_failure_preserve_downstream_sections(self):
        from streamlit.testing.v1 import AppTest
        import streamlit as st
        stream = io.BytesIO()
        self.source.save(stream, format='PNG')
        from weather_fixtures import forecast_fixture
        from weather_service import WeatherUnavailable
        generate = GradCAM.generate
        for fail, weather_fail in ((False, False), (True, False), (False, True)):
            with self.subTest(gradcam_failure=fail, weather_failure=weather_fail):
                app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=90).run()
                self.assertEqual(len(app.exception), 0)
                with patch.object(st, 'file_uploader', return_value=stream), \
                     patch.object(st, 'camera_input', return_value=None), \
                     patch.object(st, 'button', return_value=True), \
                     patch.object(st, 'checkbox', return_value=True), \
                     patch('weather_ui.get_weather', return_value=forecast_fixture(),
                           side_effect=WeatherUnavailable() if weather_fail else None), \
                     patch.object(GradCAM, 'generate', autospec=True,
                                  side_effect=RuntimeError('injected failure') if fail
                                  else lambda obj, source, index: generate(obj, source, index)):
                    app.sidebar.selectbox[0].select('Check a Maize Leaf').run()
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(len(app.error), 0)
                text = '\n'.join(str(item.value) for item in app.markdown)
                self.assertIn('Where the AI Focused', text)
                self.assertIn('What You Can Do', text)
                self.assertIn('Weather (', text)
                self.assertEqual(any(w.value == 'Live weather unavailable' for w in app.warning), weather_fail)
                self.assertNotIn('Contact on WhatsApp', text)
                infos = '\n'.join(str(item.value) for item in app.info)
                self.assertTrue(any(m.label == 'Model Score' for m in app.metric))
                self.assertEqual('could not be generated' in infos, fail)
                self.assertEqual(len(app.get('imgs')), 1 if fail else 3)

if __name__ == '__main__':
    unittest.main()
