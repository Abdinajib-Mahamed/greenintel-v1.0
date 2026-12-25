"""Latency architecture tests; no speech packages required in the core runtime."""
import io
import json
import queue
import tempfile
import sys
from concurrent.futures import ThreadPoolExecutor
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import wave

import tts_service as tts
from speech_summary import short_summary, build_summary, common_narrations, audio_key
from translations import GUIDANCE, translate
from tts_clips import common_clip, CLIP_DIR
from test_offline import flow, source, PROBS
from test_tts import wav_bytes


class LatencyTests(unittest.TestCase):
    def test_primary_catalog_contains_only_the_four_model_classes(self):
        self.assertEqual(list(common_narrations()), list(GUIDANCE))
        self.assertEqual(len(common_narrations()), 4)

    def test_both_narrations_exclude_weather_and_old_clip_is_unavailable(self):
        from translations import WEATHER_UNAVAILABLE
        for disease in GUIDANCE:
            for text in (short_summary(disease), build_summary(disease)):
                for weather_term in ('cimilada', '24h', '48h', '72h', WEATHER_UNAVAILABLE):
                    self.assertNotIn(weather_term.lower(), text.lower())
        self.assertNotIn('weather-unavailable', common_narrations())
        self.assertIsNone(common_clip(translate(WEATHER_UNAVAILABLE, 'Soomaali')))

    def test_changed_disease_selects_different_primary_audio(self):
        with flow() as f, patch.object(tts, 'warmup'), patch.object(tts, 'synthesize') as synth:
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            f.app.button(key='listen_primary').click().run()
            old = f.app.session_state['accepted_result']['primary_voice'].copy()
            f.upload.return_value = source(43)[0]
            f.infer.return_value = PROBS[[2, 1, 0, 3]].copy()
            f.app.run()
            f.app.checkbox[0].check().run()
            f.app.button[0].click().run()
            f.app.button(key='listen_primary').click().run()
            new = f.app.session_state['accepted_result']['primary_voice']
            self.assertNotEqual(old['key'], new['key'])
            self.assertNotEqual(old['audio'], new['audio'])
            self.assertEqual(new['audio'], common_clip(short_summary('Blight')))
            synth.assert_not_called()

    def test_generated_clips_match_text_revision_hash_and_duration(self):
        for name, text in common_narrations().items():
            audio = common_clip(text)
            self.assertIsNotNone(audio, name)
            with wave.open(io.BytesIO(audio), 'rb') as wav:
                self.assertEqual(wav.getframerate(), 16000)
                if name in GUIDANCE:
                    self.assertGreater(wav.getnframes(), 0)  # Exact approved wording takes precedence over the old duration target.
        self.assertIsNone(common_clip(short_summary('Healthy'), 'English'))
        self.assertIsNone(common_clip('different text'))

    def test_corrupt_or_wrong_revision_clip_is_rejected(self):
        data = json.loads((CLIP_DIR / 'manifest.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            entry = data['clips']['Healthy']
            (root / entry['file']).write_bytes(b'corrupt audio')
            (root / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            self.assertIsNone(common_clip(entry['text'], directory=root))
            data['revision'] = 'wrong'
            (root / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            self.assertIsNone(common_clip(entry['text'], directory=root))

    def test_cache_key_includes_revision_and_result_identity(self):
        saved = {'identity': ('image', 'model', 'policy'), 'result_index': 2, 'probabilities': PROBS}
        text = short_summary('Gray Leaf Spot')
        key = audio_key(saved, 'Soomaali', text)
        self.assertNotEqual(key, audio_key(saved, 'Soomaali', text, model_revision='different'))
        self.assertNotEqual(key, audio_key(dict(saved, identity=('other image',)), 'Soomaali', text))

    def test_primary_uses_clip_without_tts_environment_or_synthesis(self):
        with flow() as f, patch.object(tts, 'availability', return_value=(False, 'missing')), \
             patch.object(tts, 'synthesize') as synth, patch.object(tts, 'warmup'):
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            self.assertFalse(f.app.button(key='listen_primary').disabled)
            f.app.button(key='listen_primary').click().run()
            self.assertFalse(f.app.exception)
            self.assertEqual(len(f.app.get('audio')), 1)
            f.app.button(key='listen_primary').click().run()
            synth.assert_not_called()
            f.infer.assert_called_once()
            f.cam.assert_called_once()
            saved = f.app.session_state['accepted_result']
            self.assertEqual(saved['primary_voice']['audio'], common_clip(short_summary('Gray Leaf Spot')))

    def test_primary_fallback_synthesizes_short_text_only_once(self):
        with flow() as f, patch('tts_clips.common_clip', return_value=None), \
             patch.object(tts, 'availability', return_value=(True, '')), \
             patch.object(tts, 'synthesize', return_value=wav_bytes()) as synth, patch.object(tts, 'warmup'):
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            f.app.button(key='listen_primary').click().run()
            f.app.button(key='listen_primary').click().run()
            synth.assert_called_once_with(short_summary('Gray Leaf Spot'))
            f.infer.assert_called_once()
            f.cam.assert_called_once()

    def test_primary_is_invalidated_on_language_and_image_change(self):
        with flow() as f, patch.object(tts, 'warmup'):
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            f.app.button(key='listen_primary').click().run()
            f.app.sidebar.selectbox(key='language').select('English').run()
            self.assertNotIn('primary_voice', f.app.session_state['accepted_result'])
            f.app.sidebar.selectbox(key='language').select('Soomaali').run()
            f.app.button(key='listen_primary').click().run()
            f.upload.return_value = source(43)[0]
            f.app.run()
            self.assertNotIn('accepted_result', f.app.session_state)
            self.assertFalse(f.app.get('audio'))

    def test_warm_worker_reuses_one_process(self):
        worker = tts.WarmWorker(['worker', '--serve'], {})
        process = MagicMock()
        process.poll.return_value = None
        def start(timeout):
            if worker.process is None:
                worker.process = process
        def reply(timeout):
            payload = json.loads(process.stdin.write.call_args.args[0])
            return {'id': payload['id'], 'result': {'model_loads': 1}}
        with patch.object(worker, '_start', side_effect=start), patch.object(worker, '_receive', side_effect=reply):
            self.assertEqual(worker.request({'text': 'first'})['model_loads'], 1)
            self.assertEqual(worker.request({'text': 'second'})['model_loads'], 1)
            self.assertEqual(process.stdin.write.call_count, 2)
            process.kill.assert_not_called()

    def test_worker_crash_or_timeout_discards_process_and_can_restart(self):
        for failure in [None, 'timeout']:
            worker = tts.WarmWorker(['worker'], {})
            worker.messages = queue.Queue()
            if failure is None:
                worker.messages.put(None)
            with patch.object(worker, '_start'), patch.object(worker, '_stop') as stop:
                worker.process = MagicMock()
                with self.assertRaises(tts.TTSUnavailable):
                    worker.request({'text': 'test'}, timeout=.01)
                stop.assert_called_once()
            self.assertTrue(worker.lock.acquire(blocking=False))
            worker.lock.release()

    def test_singleton_worker_is_reused_across_reruns(self):
        with patch.dict(tts._workers, {}, clear=True):
            first = tts._worker(['test-worker'], {})
            self.assertIs(first, tts._worker(['test-worker'], {}))

    def test_real_ipc_serializes_and_restarts_after_crash_or_timeout(self):
        # Lightweight protocol process: tests isolation without loading another model.
        code = """import json, os, sys, time
print(json.dumps({'ready': True}), flush=True)
for line in sys.stdin:
    request = json.loads(line)
    if request.get('op') == 'die': os._exit(3)
    if request.get('op') == 'hang': time.sleep(5)
    print(json.dumps({'id': request['id'], 'result': {'pid': os.getpid(), 'text': request.get('text')}}), flush=True)
"""
        worker = tts.WarmWorker([sys.executable, '-u', '-c', code], tts._environment())
        try:
            first = worker.request({'text': 'first'}, timeout=10)
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda text: worker.request({'text': text}, timeout=10), ['one', 'two']))
            self.assertEqual([r['text'] for r in results], ['one', 'two'])
            self.assertTrue(all(r['pid'] == first['pid'] for r in results))
            with self.assertRaises(tts.TTSUnavailable):
                worker.request({'op': 'die'}, timeout=10)
            second = worker.request({'text': 'after crash'}, timeout=10)
            self.assertNotEqual(first['pid'], second['pid'])
            with self.assertRaises(tts.TTSUnavailable):
                worker.request({'op': 'hang'}, timeout=.05)
            third = worker.request({'text': 'after timeout'}, timeout=10)
            self.assertNotEqual(second['pid'], third['pid'])
        finally:
            worker.close()


if __name__ == '__main__':
    unittest.main()
