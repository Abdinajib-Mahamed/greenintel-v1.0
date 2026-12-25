"""Candidate routing, exported-model contracts and opt-in app integration."""
import io
import json
from pathlib import Path
import tempfile
import zipfile
import unittest
from unittest.mock import Mock, patch
import numpy as np
from PIL import Image
from inference import (load_hierarchical_artifacts, predict_hierarchical, ModelUnavailable,
                       STAGE2_CLASSES, HIERARCHICAL_CLASS_MAP, HIERARCHICAL_FILES, _load_candidate_model)
from maize_common import prepare_image, sha256_file
from gradcam import GradCAM, GradCAMUnavailable
from test_offline import flow

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'models/v1_2e/hierarchical_config.json').read_text())


def source():
    image = Image.fromarray(np.random.default_rng(19).integers(0, 256, (180, 300, 3), dtype=np.uint8))
    stream = io.BytesIO()
    image.save(stream, format='PNG')
    return stream.getvalue()


class RoutingTests(unittest.TestCase):
    def test_compatibility_adapter_preserves_weights_and_rejects_quantization(self):
        import tensorflow as tf
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.keras'
            config = {'class_name': 'Dense', 'config': {'units': 1, 'quantization_config': None}}
            def write():
                with zipfile.ZipFile(path, 'w') as archive:
                    archive.writestr('config.json', json.dumps(config))
                    archive.writestr('model.weights.h5', b'exact original weight bytes')
            write()
            original = path.read_bytes()
            def inspect(path, **kwargs):
                self.assertEqual(kwargs, {'compile': False, 'safe_mode': True})
                with zipfile.ZipFile(path) as archive:
                    self.assertEqual(archive.read('model.weights.h5'), b'exact original weight bytes')
                    self.assertEqual(json.loads(archive.read('config.json')), {'class_name': 'Dense', 'config': {'units': 1}})
                return 'loaded'
            with patch.object(tf.keras.models, 'load_model', side_effect=inspect):
                self.assertEqual(_load_candidate_model(path), 'loaded')
            self.assertEqual(path.read_bytes(), original)
            config['config']['quantization_config'] = {'mode': 'int8'}
            write()
            with self.assertRaises(ModelUnavailable):
                _load_candidate_model(path)

    def test_healthy_stops_at_stage1_and_raw_input(self):
        first, second = Mock(return_value=np.array([[.2]], dtype=np.float32)), Mock()
        image = source()
        result = predict_hierarchical(first, second, image, CONFIG)
        self.assertEqual(result['result_index'], 3)
        self.assertEqual(result['attention_stage'], 1)
        self.assertAlmostEqual(result['score'], .8)
        second.assert_not_called()
        np.testing.assert_array_equal(first.call_args.args[0], prepare_image(image)[None])
        self.assertEqual(first.call_args.args[0].dtype, np.float32)
        self.assertGreater(first.call_args.args[0].max(), 1)

    def test_disease_routes_each_explicit_class(self):
        self.assertEqual(STAGE2_CLASSES, ('Northern_Leaf_Blight', 'Common_Rust', 'Gray_Leaf_Spot'))
        self.assertEqual(list(HIERARCHICAL_CLASS_MAP.values()), ['Blight', 'Common Rust', 'Gray Leaf Spot', 'Healthy'])
        for index in range(3):
            probabilities = np.full((1, 3), .1, dtype=np.float32)
            probabilities[0, index] = .8
            first, second = Mock(return_value=np.array([[.6]])), Mock(return_value=probabilities)
            result = predict_hierarchical(first, second, source(), CONFIG)
            self.assertEqual(result['result_index'], index)
            self.assertEqual(result['attention_index'], index)
            self.assertEqual(result['status'], 'needs_confirmation')
            np.testing.assert_array_equal(first.call_args.args[0], second.call_args.args[0])
            self.assertAlmostEqual(result['score'], .8)  # conditional, not joint .48

    def test_exact_ties_uncertain_without_new_threshold(self):
        second = Mock()
        result = predict_hierarchical(Mock(return_value=np.array([[.5]])), second, source(), CONFIG)
        self.assertIsNone(result['result_index'])
        second.assert_not_called()
        result = predict_hierarchical(Mock(return_value=np.array([[.9]])), Mock(return_value=np.array([[.4, .4, .2]])), source(), CONFIG)
        self.assertEqual(result['status'], 'uncertain')
        self.assertIsNone(result['result_index'])

    def test_invalid_images_and_outputs_fail_closed(self):
        first = Mock()
        with self.assertRaises(Exception):
            predict_hierarchical(first, Mock(), b'corrupt', CONFIG)
        first.assert_not_called()
        for value in (np.array([[np.nan]]), np.array([[1.1]]), np.array([[.1, .9]])):
            with self.assertRaises(ModelUnavailable):
                predict_hierarchical(Mock(return_value=value), Mock(), source(), CONFIG)
        with self.assertRaises(ModelUnavailable):
            predict_hierarchical(Mock(return_value=np.array([[.9]])), Mock(return_value=np.array([[.2, .2, .2]])), source(), CONFIG)

    def test_missing_corrupt_and_incompatible_bundles(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ModelUnavailable):
                load_hierarchical_artifacts(folder)
            root = Path(folder)
            for name in HIERARCHICAL_FILES:
                (root / name).write_bytes(b'corrupt')
            with self.assertRaises(ModelUnavailable):
                load_hierarchical_artifacts(folder)
        changed = json.loads(json.dumps(CONFIG))
        changed['stage1']['threshold'] = .7
        with self.assertRaises(ModelUnavailable):
            predict_hierarchical(Mock(), Mock(), source(), changed)


class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first, cls.second, cls.config, cls.metadata = load_hierarchical_artifacts(ROOT / 'models/v1_2e')

    def test_both_real_models_loaded_and_preprocessing(self):
        self.assertEqual(self.first.output_shape, (None, 1))
        self.assertEqual(self.second.output_shape, (None, 3))
        image = source()
        batch = prepare_image(image)[None]
        result = predict_hierarchical(self.first, self.second, image, self.config)
        first = np.asarray(self.first(batch, training=False))[0, 0]
        self.assertEqual(result['stage1_probabilities'][1], first)
        if result['stage2_probabilities'] is not None:
            np.testing.assert_array_equal(result['stage2_probabilities'], np.asarray(self.second(batch, training=False))[0])

    def test_real_gradcam_all_candidate_outputs_and_unchanged_weights(self):
        image = source()
        for model, count, binary in ((self.first, 2, True), (self.second, 3, False)):
            before = np.asarray(model(prepare_image(image)[None], training=False)).copy()
            weights = [weight.numpy().copy() for weight in model.variables]
            flags = [layer.trainable for layer in model.layers]
            cam = GradCAM(model, class_count=count, binary_sigmoid=binary)
            for index in range(count):
                result = cam.generate(image, index)
                self.assertEqual(result.class_index, index)
                self.assertTrue(np.isfinite(result.heatmap).all())
                self.assertEqual(result.overlay.size, (300, 180))
            with self.assertRaises(GradCAMUnavailable):
                cam.generate(image, count)
            np.testing.assert_array_equal(before, model(prepare_image(image)[None], training=False))
            self.assertEqual(flags, [layer.trainable for layer in model.layers])
            for expected, weight in zip(weights, model.variables):
                np.testing.assert_array_equal(expected, weight.numpy())
        for name, expected in self.metadata['sha256'].items():
            self.assertEqual(sha256_file(ROOT / 'models/v1_2e' / name), expected)


class AppTests(unittest.TestCase):
    def test_uncertain_result_survives_language_change(self):
        first, second = Mock(return_value=np.array([[.5]], dtype=np.float32)), Mock()
        with flow() as f, patch('inference.load_hierarchical_artifacts', return_value=(first, second, CONFIG, {})):
            f.app.selectbox(key='inference_version').select('v1.2e').run()
            f.app.button[0].click().run()
            self.assertFalse(f.app.metric)
            self.assertEqual(f.app.session_state['accepted_result']['hierarchical']['status'], 'uncertain')
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            self.assertFalse(f.app.exception)
            self.assertFalse(f.app.metric)
            self.assertEqual(f.app.selectbox(key='inference_version').value, 'v1.2e')
            first.assert_called_once()
            second.assert_not_called()

    def test_opt_in_confirmation_language_cache_and_rollback(self):
        first = Mock(return_value=np.array([[.8]], dtype=np.float32))
        second = Mock(return_value=np.array([[.1, .8, .1]], dtype=np.float32))
        with flow() as f, patch('inference.load_hierarchical_artifacts', return_value=(first, second, CONFIG, {})):
            self.assertEqual(f.app.selectbox(key='inference_version').value, 'stable')
            f.app.selectbox(key='inference_version').select('v1.2e').run()
            self.assertNotIn('accepted_result', f.app.session_state)
            f.app.button[0].click().run()
            self.assertFalse(f.app.exception)
            self.assertEqual(f.app.metric[0].value, 'Possible Common Rust — confirmation recommended')
            self.assertEqual(f.app.metric[1].label, 'Stage 2 conditional disease score')
            self.assertEqual(len(f.app.get('imgs')), 3)
            self.assertTrue(f.app.session_state['accepted_result']['hierarchical'])
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            self.assertFalse(f.app.exception)
            self.assertIn('xaqiijin', f.app.metric[0].value)
            self.assertFalse(f.app.button(key='listen_primary').disabled)
            first.assert_called_once()
            second.assert_called_once()
            f.app.selectbox(key='inference_version').select('stable').run()
            self.assertNotIn('accepted_result', f.app.session_state)
            f.infer.assert_called_once()  # No automatic fallback/new prediction

    def test_missing_candidate_keeps_stable_available(self):
        with flow() as f, patch('inference.load_hierarchical_artifacts', side_effect=ModelUnavailable('missing')):
            f.app.selectbox(key='inference_version').select('v1.2e').run()
            self.assertFalse(f.app.exception)
            self.assertTrue(f.app.button[0].disabled)
            self.assertNotIn('accepted_result', f.app.session_state)
            f.app.selectbox(key='inference_version').select('stable').run()
            self.assertFalse(f.app.button[0].disabled)


if __name__ == '__main__':
    unittest.main()
