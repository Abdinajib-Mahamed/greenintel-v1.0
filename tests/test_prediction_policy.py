"""Focused v1.0 policy and Streamlit flow checks; fixtures are not accuracy evidence."""
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageFilter
from inference import predict_image, predict_probabilities
from maize_common import CLASS_NAMES, prepare_image, sha256_file
from prediction_policy import check_quality, accepts_prediction, QUALITY_MESSAGE, UNCERTAINTY_MESSAGE

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    return Image.fromarray(np.random.default_rng(42).integers(0, 256, (180, 300, 3), dtype=np.uint8))


def encoded(image):
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    return stream


class PolicyTests(unittest.TestCase):
    def test_quality(self):
        self.assertIsNone(check_quality(encoded(fixture()).getvalue())[1])
        for source in (b"corrupt", encoded(fixture()).getvalue()[:100],
                       Image.new("RGB", (63, 300), "white"),
                       Image.new("RGB", (100, 100), (9, 9, 9)),
                       fixture().filter(ImageFilter.GaussianBlur(20))):
            with self.subTest(source_type=type(source)):
                self.assertIsNotNone(check_quality(source)[1])

    def test_configurable_policy_preserves_probabilities(self):
        # 0.8 is a test-only boundary, not a deployment recommendation.
        probabilities = np.array([0.8, 0.1, 0.05, 0.05], dtype=np.float32)
        original = probabilities.copy()
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "policy.json"
            for threshold, expected in ((None, True), (0.8, True), (0.81, False)):
                config.write_text(json.dumps({"min_top_probability": threshold}))
                self.assertEqual(accepts_prediction(probabilities, config), expected)
            for bad in (True, "0.8", -1, 2, float("nan")):
                config.write_text(json.dumps({"min_top_probability": bad}))
                with self.assertRaises(ValueError):
                    accepts_prediction(probabilities, config)
        np.testing.assert_array_equal(probabilities, original)
        self.assertTrue(accepts_prediction(probabilities, ROOT / "prediction_policy.json"))

    def test_original_prediction_contract(self):
        output = np.array([[0.111123, 0.777765, 0.1, 0.011112]], dtype=np.float32)
        class Model:
            def __call__(self, batch, training=False):
                np.testing.assert_array_equal(batch, prepare_image(fixture())[None])
                assert training is False
                return output
        self.assertEqual(predict_image(Model(), fixture()), (1, 77.78))
        np.testing.assert_array_equal(predict_probabilities(Model(), fixture()), output[0])
        self.assertEqual(CLASS_NAMES, ["Blight", "Common Rust", "Gray Leaf Spot", "Healthy"])
        self.assertEqual(sha256_file(ROOT / "maize_disease_detection_model.keras"),
                         "45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80")


class FlowTests(unittest.TestCase):
    def test_upload_and_camera_gates_and_result_display(self):
        import streamlit as st
        from streamlit.testing.v1 import AppTest
        for source_kind in ("upload", "camera"):
            for scenario in ("unconfirmed", "corrupt", "small", "dark", "blurred", "uncertain", "accepted"):
                with self.subTest(source=source_kind, scenario=scenario):
                    st.cache_resource.clear()
                    source = encoded(fixture())
                    if scenario == "corrupt":
                        source = io.BytesIO(b"corrupt")
                    elif scenario == "small":
                        source = encoded(Image.new("RGB", (20, 20)))
                    elif scenario == "dark":
                        source = encoded(Image.new("RGB", (100, 100)))
                    elif scenario == "blurred":
                        source = encoded(fixture().filter(ImageFilter.GaussianBlur(20)))
                    attention = SimpleNamespace(original=fixture(), overlay=fixture(), has_positive_signal=True)
                    with tempfile.TemporaryDirectory() as folder:
                        config = Path(folder) / "policy.json"
                        config.write_text(json.dumps({"min_top_probability": 0.95 if scenario == "uncertain" else None}))
                        with patch.object(st, "file_uploader", return_value=source if source_kind == "upload" else None), \
                             patch.object(st, "camera_input", return_value=source if source_kind == "camera" else None), \
                             patch("inference.load_artifacts", return_value=(object(), {"architecture": "test fixture"})), \
                             patch("inference.predict_probabilities", return_value=np.array([.9, .04, .04, .02], dtype=np.float32)) as infer, \
                             patch("prediction_policy.accepts_prediction", side_effect=lambda p, _: accepts_prediction(p, config)), \
                             patch("gradcam.GradCAM") as cam, \
                             patch("weather_ui.render_weather"):
                            cam.return_value.generate.return_value = attention
                            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
                            app.sidebar.selectbox[0].select("Check a Maize Leaf").run()
                            self.assertEqual(len(app.exception), 0)
                            if scenario != "unconfirmed":
                                app.checkbox[0].check().run()
                            if len(app.button):
                                app.button[0].click().run()
                            self.assertEqual(len(app.exception), 0)
                            expected_inference = scenario in ("uncertain", "accepted")
                            self.assertEqual(infer.call_count, int(expected_inference))
                            self.assertEqual(cam.return_value.generate.call_count, int(scenario == "accepted"))
                            text = "\n".join(str(x.value) for group in (app.markdown, app.info, app.warning) for x in group)
                            self.assertEqual("What You Can Do" in text, scenario == "accepted")
                            self.assertEqual(any(m.label == "AI Screening Result" for m in app.metric), scenario == "accepted")
                            if scenario == "uncertain":
                                self.assertIn("Prediction uncertain", text)
                                self.assertIn(UNCERTAINTY_MESSAGE, text)
                                self.assertFalse(any(m.label == "Model Score" for m in app.metric))
                            elif scenario in ("corrupt", "small", "dark", "blurred"):
                                self.assertIn(QUALITY_MESSAGE, [x.value for x in app.error])
                            elif scenario == "unconfirmed":
                                self.assertIn("Please confirm", text)
                            elif scenario == "accepted":
                                self.assertEqual(app.metric[1].value, "90.00%")

    def test_new_image_requires_new_confirmation(self):
        import streamlit as st
        from streamlit.testing.v1 import AppTest
        st.cache_resource.clear()
        with patch.object(st, "file_uploader", return_value=encoded(fixture())) as upload, \
             patch.object(st, "camera_input", return_value=None), \
             patch("inference.load_artifacts", return_value=(object(), {"architecture": "test"})), \
             patch("inference.predict_probabilities") as infer:
            app = AppTest.from_file(str(ROOT / "app.py")).run()
            app.sidebar.selectbox[0].select("Check a Maize Leaf").run()
            app.checkbox[0].check().run()
            self.assertTrue(app.checkbox[0].value)
            upload.return_value = encoded(fixture().transpose(Image.Transpose.FLIP_LEFT_RIGHT))
            app.run()
            self.assertFalse(app.checkbox[0].value)
            app.button[0].click().run()
            infer.assert_not_called()
            self.assertEqual(len(app.exception), 0)


if __name__ == "__main__":
    unittest.main()
