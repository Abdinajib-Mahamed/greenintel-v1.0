"""Presentation contracts; no disease accuracy claims."""
import unittest
from unittest.mock import patch
from pathlib import Path
import streamlit as st
from streamlit.testing.v1 import AppTest
from maize_common import CLASS_NAMES
from translations import translate, SOMALI, GUIDANCE, WEATHER_UNAVAILABLE

ROOT = Path(__file__).resolve().parents[1]


class TranslationTests(unittest.TestCase):
    def setUp(self):
        st.cache_resource.clear()

    def test_english_default_and_fallback(self):
        self.assertEqual(translate('Model Score'), 'Model Score')
        self.assertEqual(translate('new English copy', 'Soomaali'), 'new English copy')
        self.assertEqual(translate('Model Score', 'unknown'), 'Model Score')
        self.assertEqual(translate('Weather ({city})', 'Soomaali', city='Borama'), 'Cimilada (Borama)')

    def test_classes_remain_internal_identifiers(self):
        self.assertEqual(CLASS_NAMES, ['Blight', 'Common Rust', 'Gray Leaf Spot', 'Healthy'])
        for name in CLASS_NAMES:
            self.assertNotEqual(translate(name, 'Soomaali'), name)
            self.assertIn(name, GUIDANCE)
            self.assertIn(GUIDANCE[name], SOMALI)

    def test_language_switch_home_navigation_and_about(self):
        with patch('inference.load_artifacts') as load, patch('inference.predict_probabilities') as infer:
            app = AppTest.from_file(str(ROOT / 'app.py')).run()
            self.assertEqual(app.sidebar.selectbox(key='language').value, 'English')
            self.assertEqual(app.button[0].label, 'Check a Maize Leaf')
            app.sidebar.selectbox(key='language').select('Soomaali').run()
            self.assertFalse(app.exception)
            self.assertEqual(app.button[0].label, translate('Check a Maize Leaf', 'Soomaali'))
            self.assertIn('Baaritaanka cudurrada galleyda', '\n'.join(x.value for x in app.markdown))
            app.sidebar.selectbox(key='navigation').select('About GreenIntel').run()
            self.assertIn('Sababta GreenIntel', '\n'.join(x.value for x in app.markdown))
            app.sidebar.selectbox(key='language').select('English').run()
            self.assertEqual(app.sidebar.selectbox(key='navigation').value, 'About GreenIntel')
            self.assertIn('Why GreenIntel exists', '\n'.join(x.value for x in app.markdown))
            load.assert_not_called()
            infer.assert_not_called()

    def test_weather_failure_exact_translation(self):
        self.assertEqual(translate(WEATHER_UNAVAILABLE, 'Soomaali'),
            'Xogta cimilada tooska ah lama heli karo. Baaritaanka caleenta galleydu wuu sii shaqaynayaa, laakiin qiimeynta xaaladaha cimilada ee cudurka u roon waxay u baahan tahay isku-xir adeegga cimilada.')


if __name__ == '__main__':
    unittest.main()
