"""Explicit local clip generation using the approved, unchanged MMS voice."""
import hashlib
import io
import json
from pathlib import Path
import sys
import time
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from speech_summary import common_narrations
from tts_service import synthesize, MODEL_REVISION, MODEL_SOURCE, MODEL_DIR, shutdown_workers, worker_stats
from tts_clips import CLIP_DIR, common_clip


def main():
    CLIP_DIR.mkdir(parents=True, exist_ok=True)
    records = {}
    for name, text in common_narrations().items():
        started = time.perf_counter()
        audio = common_clip(text) or synthesize(text)
        filename = name.lower().replace(' ', '-') + '.wav'
        (CLIP_DIR / filename).write_bytes(audio)
        with wave.open(io.BytesIO(audio), 'rb') as wav:
            duration = wav.getnframes() / wav.getframerate()
        records[name] = {'text': text, 'language': 'Soomaali', 'file': filename,
                         'sha256': hashlib.sha256(audio).hexdigest(), 'duration_seconds': duration}
        print(json.dumps({'clip': name, 'duration_seconds': duration,
                          'generation_seconds': time.perf_counter() - started}), flush=True)
    manifest = {'source': MODEL_SOURCE, 'revision': MODEL_REVISION, 'license': 'CC BY-NC 4.0',
                'use': 'Experimental non-commercial GreenIntel prototype only',
                'model_sha256': hashlib.sha256((MODEL_DIR / 'model.safetensors').read_bytes()).hexdigest(),
                'voice_settings': {'seed': 42, 'sample_rate': 16000, 'chunk_characters': 300, 'cpu_threads': 4},
                'clips': records}
    (CLIP_DIR / 'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(worker_stats()), flush=True)
    shutdown_workers()


if __name__ == '__main__':
    main()
