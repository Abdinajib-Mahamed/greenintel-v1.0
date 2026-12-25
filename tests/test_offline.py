"""Session and weather isolation tests. Image/weather fixtures are not field evidence."""
from contextlib import contextmanager, ExitStack
from dataclasses import replace
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
import streamlit as st
from streamlit.testing.v1 import AppTest
from weather_service import WeatherUnavailable
from weather_risk import assess_forecast
from weather_fixtures import forecast_fixture
from translations import translate, WEATHER_UNAVAILABLE

ROOT = Path(__file__).resolve().parents[1]
PROBS = np.array([.0006, .0004, .9984, .0006], dtype=np.float32)


def source(seed=42):
    image = Image.fromarray(np.random.default_rng(seed).integers(0, 256, (180, 300, 3), dtype=np.uint8))
    stream = io.BytesIO()
    image.save(stream, format='PNG')
    return stream, image


@contextmanager
def flow(*, attention_failure=False, live=False):
    st.cache_resource.clear()
    stream, image = source()
    with ExitStack() as stack:
        upload = stack.enter_context(patch.object(st, 'file_uploader', return_value=stream))
        camera = stack.enter_context(patch.object(st, 'camera_input', return_value=None))
        stack.enter_context(patch('inference.load_artifacts', return_value=(object(), {'architecture': 'fixture'})))
        infer = stack.enter_context(patch('inference.predict_probabilities', return_value=PROBS.copy()))
        cam = stack.enter_context(patch('gradcam.GradCAM'))
        cam.return_value.generate.return_value = SimpleNamespace(original=image, overlay=image, has_positive_signal=True)
        if attention_failure:
            cam.return_value.generate.side_effect = RuntimeError('test failure')
        weather = stack.enter_context(patch('weather_ui.get_weather', return_value=forecast_fixture(),
                                           side_effect=None if live else WeatherUnavailable('test outage')))
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
        app.sidebar.selectbox(key='navigation').select('Check a Maize Leaf').run()
        app.checkbox[0].check().run()
        app.button[0].click().run()
        yield SimpleNamespace(app=app, upload=upload, camera=camera, infer=infer, cam=cam.return_value.generate, weather=weather)


class OfflineTests(unittest.TestCase):
    def test_real_local_prediction_and_gradcam_with_network_blocked(self):
        import requests
        from inference import load_artifacts, predict_probabilities
        from gradcam import GradCAM
        from weather_ui import get_weather
        stream, image = source()
        model, metadata = load_artifacts(ROOT)
        expected = predict_probabilities(model, stream.getvalue())
        expected_attention = GradCAM(model).generate(stream.getvalue(), int(np.argmax(expected)))
        st.cache_resource.clear()
        get_weather.clear()
        with patch.object(st, 'file_uploader', return_value=stream), \
             patch.object(st, 'camera_input', return_value=None), \
             patch('inference.load_artifacts', return_value=(model, metadata)), \
             patch('requests.sessions.Session.request', side_effect=requests.ConnectionError('offline')) as network:
            app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=60).run()
            app.sidebar.selectbox(key='navigation').select('Check a Maize Leaf').run()
            app.checkbox[0].check().run()
            app.button[0].click().run()
            self.assertFalse(app.exception)
            saved = app.session_state['accepted_result']
            np.testing.assert_array_equal(saved['probabilities'], expected)
            np.testing.assert_array_equal(saved['attention'].heatmap, expected_attention.heatmap)
            np.testing.assert_array_equal(saved['attention'].overlay, expected_attention.overlay)
            self.assertEqual(len(app.metric), 2)
            self.assertEqual(len(app.get('imgs')), 3)
            self.assertIn(WEATHER_UNAVAILABLE, [x.value for x in app.info])
            self.assertFalse(app.expander)
            network.assert_called_once()
        get_weather.clear()
        st.cache_resource.clear()

    def assert_result(self, app, language='English'):
        self.assertFalse(app.exception)
        self.assertEqual([(m.label, m.value) for m in app.metric], [
            (translate('AI Screening Result', language), translate('Gray Leaf Spot', language)),
            (translate('Model Score', language), '99.84%')])
        np.testing.assert_array_equal(app.session_state['accepted_result']['probabilities'], PROBS)

    def test_language_switch_reuses_probabilities_and_gradcam(self):
        with flow() as f:
            original = f.app.session_state['accepted_result']['attention']
            for language in ['Soomaali', 'English', 'Soomaali']:
                f.app.sidebar.selectbox(key='language').select(language).run()
                self.assert_result(f.app, language)
                self.assertIs(f.app.session_state['accepted_result']['attention'], original)
                self.assertTrue(f.app.checkbox[0].value)
            f.infer.assert_called_once()
            f.cam.assert_called_once()

    def test_image_change_invalidates_result(self):
        with flow() as f:
            f.upload.return_value = source(43)[0]
            f.app.run()
            self.assertFalse(f.app.metric)
            self.assertNotIn('accepted_result', f.app.session_state)
            self.assertFalse(f.app.checkbox[0].value)
            f.infer.assert_called_once()

    def test_source_change_invalidates_even_identical_bytes(self):
        with flow() as f:
            f.camera.return_value = f.upload.return_value
            f.app.run()
            self.assertNotIn('accepted_result', f.app.session_state)
            self.assertFalse(f.app.metric)
            self.assertFalse(f.app.checkbox[0].value)

    def test_removing_image_invalidates_result(self):
        with flow() as f:
            f.upload.return_value = None
            f.app.run()
            self.assertNotIn('accepted_result', f.app.session_state)
            self.assertFalse(f.app.metric)

    def test_confirmation_revocation_invalidates_result(self):
        with flow() as f:
            f.app.checkbox[0].uncheck().run()
            self.assertNotIn('accepted_result', f.app.session_state)
            self.assertFalse(f.app.metric)
            f.app.checkbox[0].check().run()
            self.assertFalse(f.app.metric)
            f.infer.assert_called_once()

    def test_policy_and_model_identity_invalidate_without_file_edits(self):
        for filename in ['prediction_policy.json', 'model_metadata.json', 'maize_disease_detection_model.keras']:
            with self.subTest(filename=filename), flow() as f:
                original = Path.read_bytes
                def read(path):
                    value = original(path)
                    return value + b' ' if path.name == filename else value
                with patch.object(Path, 'read_bytes', read):
                    f.app.run()
                self.assertFalse(f.app.exception)
                self.assertNotIn('accepted_result', f.app.session_state)
                self.assertFalse(f.app.metric)
                f.infer.assert_called_once()

    def test_weather_failure_preserves_result_gradcam_guidance_no_fake_weather(self):
        with flow() as f:
            self.assert_result(f.app)
            self.assertIn(WEATHER_UNAVAILABLE, [x.value for x in f.app.info])
            self.assertEqual(len(f.app.get('imgs')), 3)  # preview, original, real flow's overlay fixture
            text = '\n'.join(x.value for x in f.app.markdown)
            self.assertIn('What You Can Do', text)
            self.assertIn('Cercospora zeae-maydis', text)
            self.assertFalse(f.app.expander)
            self.assertNotIn('weather favorability', text)
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            self.assert_result(f.app, 'Soomaali')
            self.assertIn(translate(WEATHER_UNAVAILABLE, 'Soomaali'), [x.value for x in f.app.info])

    def test_weather_recovers_without_new_prediction(self):
        with flow() as f:
            f.weather.side_effect = None
            f.app.button(key='refresh_weather').click().run()
            self.assert_result(f.app)
            self.assertEqual(len(f.app.expander), 4)
            self.assertFalse(f.app.warning)
            f.infer.assert_called_once()
            f.cam.assert_called_once()

    def test_city_change_uses_current_city_and_same_class(self):
        with flow(live=True) as f, patch('weather_ui.assess_forecast', wraps=assess_forecast) as risk:
            f.app.selectbox(key='weather_city').select('Borama').run()
            self.assert_result(f.app)
            f.weather.assert_called_with(9.94, 43.18)
            self.assertEqual(risk.call_args.args[1], 'Gray Leaf Spot')
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            self.assertEqual(f.app.selectbox(key='weather_city').value, 'Borama')
            f.weather.assert_called_with(9.94, 43.18)
            self.assertEqual(risk.call_args.args[1], 'Gray Leaf Spot')
            f.infer.assert_called_once()

    def test_stale_weather_hidden_and_successful_assessment_unchanged(self):
        with flow(live=True) as f:
            forecast = f.weather.return_value
            before = assess_forecast(forecast, 'Gray Leaf Spot')
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            self.assertEqual(assess_forecast(forecast, 'Gray Leaf Spot'), before)
            self.assertEqual(len(f.app.expander), 4)
            f.weather.return_value = replace(forecast, fetched_at=forecast.fetched_at - 3600)
            f.app.run()
            self.assert_result(f.app, 'Soomaali')
            self.assertFalse(f.app.expander)
            self.assertTrue(f.app.warning)

    def test_gradcam_failure_is_not_retried_by_language_switch(self):
        with flow(attention_failure=True) as f:
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            self.assert_result(f.app, 'Soomaali')
            self.assertIsNone(f.app.session_state['accepted_result']['attention'])
            f.cam.assert_called_once()


if __name__ == '__main__':
    unittest.main()
