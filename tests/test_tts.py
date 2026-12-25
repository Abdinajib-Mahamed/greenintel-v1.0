"""Optional speech boundary tests; no speech dependencies needed in core venv."""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave

from speech_summary import build_summary, audio_key
from translations import translate, GUIDANCE, WEATHER_UNAVAILABLE
import tts_service as tts
from test_offline import flow, source, PROBS
import numpy as np


def wav_bytes():
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b'\0\0' * 1600)
    return buffer.getvalue()


class TTSTests(unittest.TestCase):
    def test_detailed_narration_rejects_unknown_class(self):
        with self.assertRaises(ValueError):
            build_summary('invented disease')

    def test_core_environment_has_no_speech_packages(self):
        self.assertIsNone(importlib.util.find_spec('torch'))
        self.assertIsNone(importlib.util.find_spec('transformers'))

    def test_cache_key_includes_exact_result_and_guidance(self):
        saved = {'identity': ('image', 'model', 'policy'), 'result_index': 2, 'probabilities': PROBS.copy()}
        text = build_summary('Gray Leaf Spot')
        key = audio_key(saved, 'Soomaali', text)
        self.assertNotEqual(key, audio_key(saved, 'Soomaali', text + ' changed guidance'))
        self.assertNotEqual(key, audio_key(saved, 'English', text))
        changed = dict(saved, probabilities=PROBS.copy())
        changed['probabilities'][0] += .00001
        self.assertNotEqual(key, audio_key(changed, 'Soomaali', text))

    def test_missing_environment_and_assets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(tts.availability(root / 'missing.exe', root)[1], 'environment missing')
            python = root / 'python.exe'
            python.touch()
            self.assertEqual(tts.availability(python, root)[1], 'model assets missing')
            with self.assertRaises(tts.TTSUnavailable):
                tts.synthesize('test', python=python, model_dir=root)

    def test_wrong_revision_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in (*tts.ASSETS, 'python.exe'):
                (root / name).touch()
            (root / 'manifest.json').write_text(json.dumps({'source': tts.MODEL_SOURCE, 'revision': 'wrong'}))
            self.assertFalse(tts.availability(root / 'python.exe', root)[0])

    def test_timeout_cleans_up_worker_tree(self):
        with patch.object(tts.subprocess, 'Popen') as popen, patch.object(tts.subprocess, 'run') as killtree:
            process = popen.return_value.__enter__.return_value
            process.pid = 12345
            process.communicate.side_effect = [subprocess.TimeoutExpired('worker', 1), ('', '')]
            with self.assertRaises(subprocess.TimeoutExpired):
                tts._run_worker(['worker'], input='{}', timeout=1, env={})
            process.kill.assert_called_once()
            if tts.os.name == 'nt':
                self.assertEqual(killtree.call_args.args[0], ['taskkill', '/PID', '12345', '/T', '/F'])

    def test_subprocess_failure_timeout_and_corrupt_audio(self):
        for failure in [subprocess.CalledProcessError(1, 'worker'), subprocess.TimeoutExpired('worker', 1), OSError('missing runtime')]:
            with self.subTest(failure=failure), patch.object(tts, 'availability', return_value=(True, '')), \
                 patch.object(tts, '_run_worker', side_effect=failure):
                with self.assertRaises(tts.TTSUnavailable):
                    tts.synthesize('test')
        def corrupt(*args, **kwargs):
            Path(json.loads(kwargs['input'])['output']).write_bytes(b'not audio')
        with patch.object(tts, 'availability', return_value=(True, '')), patch.object(tts, '_run_worker', side_effect=corrupt):
            with self.assertRaises(tts.TTSUnavailable):
                tts.synthesize('test')

    def test_worker_contract_enforces_offline_and_returns_audio(self):
        def run(*args, **kwargs):
            self.assertEqual(kwargs['env']['HF_HUB_OFFLINE'], '1')
            self.assertEqual(kwargs['env']['TRANSFORMERS_OFFLINE'], '1')
            self.assertEqual(kwargs['timeout'], 180)
            Path(json.loads(kwargs['input'])['output']).write_bytes(wav_bytes())
        with patch.object(tts, 'availability', return_value=(True, '')), patch.object(tts, '_run_worker', side_effect=run):
            self.assertEqual(tts.synthesize('test'), wav_bytes())

    def test_audio_button_never_repeats_inference_or_gradcam(self):
        with flow() as f, patch.object(tts, 'availability', return_value=(True, '')), \
             patch.object(tts, 'synthesize', return_value=wav_bytes()) as synth:
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            f.app.button(key='listen_result').click().run()
            self.assertFalse(f.app.exception)
            self.assertEqual(len(f.app.get('audio')), 1)
            f.app.button(key='listen_result').click().run()
            synth.assert_called_once()
            f.infer.assert_called_once()
            f.cam.assert_called_once()
            np.testing.assert_array_equal(f.app.session_state['accepted_result']['probabilities'], PROBS)
            self.assertEqual(build_summary('Gray Leaf Spot'), synth.call_args.args[0])
            self.assertNotIn(translate(WEATHER_UNAVAILABLE, 'Soomaali'), synth.call_args.args[0])

    def test_missing_or_failed_tts_keeps_all_results(self):
        for ready in [False, True]:
            with self.subTest(ready=ready), flow(live=True) as f, \
                 patch.object(tts, 'availability', return_value=(ready, '')), \
                 patch.object(tts, 'synthesize', side_effect=tts.TTSUnavailable('failure')):
                f.app.sidebar.selectbox(key='language').select('Soomaali').run()
                if ready:
                    f.app.button(key='listen_result').click().run()
                self.assertFalse(f.app.exception)
                self.assertEqual(len(f.app.metric), 2)
                self.assertEqual(len(f.app.get('imgs')), 3)
                self.assertEqual(len(f.app.expander), 4)
                self.assertIn(translate('Somali audio is unavailable. The text result still works.', 'Soomaali'), [x.value for x in f.app.caption])

    def test_language_change_discards_audio(self):
        with flow() as f, patch.object(tts, 'availability', return_value=(True, '')), \
             patch.object(tts, 'synthesize', return_value=wav_bytes()) as synth:
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            f.app.button(key='listen_result').click().run()
            f.app.sidebar.selectbox(key='language').select('English').run()
            self.assertNotIn('voice', f.app.session_state['accepted_result'])
            self.assertFalse(f.app.get('audio'))
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            f.app.button(key='listen_result').click().run()
            self.assertEqual(synth.call_count, 2)
            f.infer.assert_called_once()
            f.cam.assert_called_once()

    def test_image_change_discards_audio(self):
        with flow() as f, patch.object(tts, 'availability', return_value=(True, '')), \
             patch.object(tts, 'synthesize', return_value=wav_bytes()):
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            f.app.button(key='listen_result').click().run()
            f.upload.return_value = source(43)[0]
            f.app.run()
            self.assertNotIn('accepted_result', f.app.session_state)
            self.assertFalse(f.app.get('audio'))

    def test_weather_change_preserves_disease_audio_and_visual_weather(self):
        with flow() as f, patch.object(tts, 'availability', return_value=(True, '')), \
             patch.object(tts, 'synthesize', return_value=wav_bytes()) as synth:
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            f.app.button(key='listen_result').click().run()
            voice = f.app.session_state['accepted_result']['voice'].copy()
            f.weather.side_effect = None
            f.app.button(key='refresh_weather').click().run()
            self.assertEqual(f.app.session_state['accepted_result']['voice'], voice)
            self.assertEqual(len(f.app.get('audio')), 1)
            self.assertEqual(len(f.app.expander), 4)
            f.app.button(key='listen_result').click().run()
            from weather_service import WeatherUnavailable
            f.weather.side_effect = WeatherUnavailable('test outage')
            f.app.button(key='refresh_weather').click().run()
            self.assertEqual(f.app.session_state['accepted_result']['voice'], voice)
            self.assertFalse(f.app.expander)
            self.assertEqual(len(f.app.get('imgs')), 3)
            self.assertEqual(len(f.app.metric), 2)
            synth.assert_called_once_with(build_summary('Gray Leaf Spot'))
            self.assertNotIn(translate(WEATHER_UNAVAILABLE, 'Soomaali'), synth.call_args.args[0])


if __name__ == '__main__':
    unittest.main()
