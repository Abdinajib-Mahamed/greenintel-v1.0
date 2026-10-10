"""Focused navigation, presentation and lazy-work regression checks."""
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
import streamlit as st
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


class UITests(unittest.TestCase):
    def setUp(self):
        st.cache_resource.clear()

    def test_navigation_lazy_work_and_cached_model(self):
        with patch('inference.load_artifacts', return_value=(object(), {'architecture': 'fixture'})) as load, \
             patch('inference.predict_probabilities') as infer, \
             patch('gradcam.GradCAM') as cam, \
             patch('weather_ui.get_weather') as weather:
            app = AppTest.from_file(str(ROOT / 'app.py')).run()
            self.assertEqual(app.sidebar.selectbox[0].options,
                             ['Home', 'Check a Maize Leaf', 'Disease Guide', 'About GreenIntel'])
            for page in ['About GreenIntel', 'Disease Guide', 'Home']:
                app.sidebar.selectbox[0].select(page).run()
                self.assertFalse(app.exception)
                text = '\n'.join(str(item.value) for item in app.markdown)
                if page == 'About GreenIntel':
                    self.assertIn('mailto:Abdinajib406@gmail.com', text)
                    self.assertIn('Smallholder maize farmers', text)
                    self.assertIn('96.2%', text)
                elif page == 'Disease Guide':
                    self.assertEqual([item.value for item in app.subheader],
                                     ['Blight', 'Common Rust', 'Gray Leaf Spot', 'Healthy'])
                    self.assertIn('Exserohilum turcicum', text)
                    self.assertIn('Puccinia sorghi', text)
                    self.assertIn('Cercospora zeae-maydis', text)
                else:
                    self.assertIn('Smallholder maize farmers', text)
                    self.assertEqual(app.button[0].label, 'Check a Maize Leaf')
            load.assert_not_called()
            app.button[0].click().run()
            self.assertEqual(app.sidebar.selectbox[0].value, 'Check a Maize Leaf')
            self.assertEqual(load.call_count, 1)
            for page in ['Home', 'About GreenIntel', 'Disease Guide', 'Check a Maize Leaf']:
                app.sidebar.selectbox[0].select(page).run()
                self.assertFalse(app.exception)
            self.assertEqual(load.call_count, 1)
            infer.assert_not_called()
            cam.assert_not_called()
            weather.assert_not_called()

    def test_gray_leaf_spot_score_display_without_warning(self):
        # Display fixture only, not the unavailable known real leaf image.
        source = Image.fromarray(np.random.default_rng(42).integers(0, 256, (180, 300, 3), dtype=np.uint8))
        stream = io.BytesIO()
        source.save(stream, format='PNG')
        probabilities = np.array([.0006, .0004, .9984, .0006], dtype=np.float32)
        before = probabilities.copy()
        with patch.object(st, 'file_uploader', return_value=stream), \
             patch.object(st, 'camera_input', return_value=None), \
             patch('inference.load_artifacts', return_value=(object(), {'architecture': 'fixture'})), \
             patch('inference.predict_probabilities', return_value=probabilities), \
             patch('gradcam.GradCAM') as cam, \
             patch('weather_ui.render_weather') as weather:
            cam.return_value.generate.return_value = SimpleNamespace(original=source, overlay=source, has_positive_signal=True)
            app = AppTest.from_file(str(ROOT / 'app.py')).run()
            app.sidebar.selectbox[0].select('Check a Maize Leaf').run()
            app.checkbox[0].check().run()
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.warning)
            self.assertEqual([(m.label, m.value) for m in app.metric],
                             [('AI Screening Result', 'Gray Leaf Spot'), ('Model Score', '99.84%')])
            np.testing.assert_array_equal(probabilities, before)
            weather.assert_called_once()
            cam.return_value.generate.assert_called_once()


if __name__ == '__main__':
    unittest.main()
