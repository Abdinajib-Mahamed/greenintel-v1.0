"""Measure isolated worker loading and first/repeated synthesis; block network."""
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from speech_summary import build_summary
from tts_service import PYTHON, MODEL_DIR, MODEL_REVISION, synthesize, TTSUnavailable


def main():
    folder = ROOT / '.tts-benchmark'
    folder.mkdir(exist_ok=True)
    text = build_summary('Gray Leaf Spot')
    request = {'text': text, 'output': str(folder / 'benchmark.wav'), 'repeats': 3}
    begin = time.perf_counter()
    completed = subprocess.run([str(PYTHON), str(ROOT / 'tts_worker.py'), '--model-dir', str(MODEL_DIR), '--block-network'],
                               input=json.dumps(request, ensure_ascii=False), text=True, encoding='utf-8',
                               capture_output=True, timeout=600, check=True,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    result = json.loads(completed.stdout)
    result.update(total_process_seconds=time.perf_counter() - begin, revision=MODEL_REVISION,
                  text_characters=len(text), text=text)
    # Retain completed offline measurements even if the app's shorter timeout fires.
    (folder / 'results.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    begin = time.perf_counter()
    try:
        audio = synthesize(text)
        result['app_audio_bytes'] = len(audio)
    except TTSUnavailable as exc:
        result['app_failure'] = type(exc.__cause__).__name__
    result['app_uncached_request_seconds'] = time.perf_counter() - begin
    (folder / 'results.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'text'}, indent=2))


if __name__ == '__main__':
    main()
