"""Measure clip delivery and persistent synthesis separately, without network."""
import hashlib
import io
import json
from pathlib import Path
import statistics
import sys
import time
import wave
import ast
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tts_service import synthesize, worker_stats, shutdown_workers, _worker, _command, _environment
from tts_clips import common_clip
from speech_summary import short_summary, build_summary


def measure_control(result):
    """Execute the actual UI control in AppTest; no browser/audio-device latency claim."""
    from streamlit.testing.v1 import AppTest
    source = (ROOT / 'app.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    lines = source.splitlines()
    functions = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in ('t', 'render_primary_voice'):
            start = min([node.lineno] + [d.lineno for d in node.decorator_list])
            functions.append('\n'.join(lines[start - 1:node.end_lineno]))
    # State fixture is solely for control latency, not a new prediction or accuracy claim.
    script = 'import streamlit as st\nimport numpy as np\nfrom translations import translate\n' + '\n\n'.join(functions)
    script += '''
st.session_state['language'] = 'Soomaali'
if 'accepted_result' not in st.session_state:
    st.session_state['accepted_result'] = {'identity': ('latency-benchmark',), 'result_index': 2,
        'probabilities': np.array([.0016036913, .00002283659, .99836725, .0000061787723])}
render_primary_voice(st.session_state['accepted_result'], 'Gray Leaf Spot')
'''
    with patch('tts_service.warmup'), patch('tts_service.synthesize', side_effect=AssertionError('Unexpected synthesis')):
        # AppTest.from_string writes using Windows' locale encoding in Streamlit 1.44.
        app = AppTest.from_string(script.encode('ascii', 'backslashreplace').decode('ascii')).run()
        start = time.perf_counter()
        app.button(key='listen_primary').click().run()
        result['primary_control_seconds'] = time.perf_counter() - start
        assert not app.exception and len(app.get('audio')) == 1
        samples = []
        for _ in range(5):
            start = time.perf_counter()
            app.button(key='listen_primary').click().run()
            samples.append(time.perf_counter() - start)
            assert not app.exception and len(app.get('audio')) == 1
        result['cached_control_median_seconds'] = statistics.median(samples)
    return result


def main():
    folder = ROOT / '.tts-benchmark'
    if '--disease-only' in sys.argv:
        result = {'text': build_summary('Gray Leaf Spot')}
        before = worker_stats()
        try:
            start = time.perf_counter()
            audio = synthesize(result['text'])
            result['detailed_disease_only_seconds'] = time.perf_counter() - start
            with wave.open(io.BytesIO(audio), 'rb') as wav:
                result['detailed_audio_seconds'] = wav.getnframes() / wav.getframerate()
            result.update(worker_stats())
            assert before['worker_pid'] == result['worker_pid'] and result['model_loads'] == 1
            result['network_blocked'] = _worker(_command(), _environment()).startup['network_blocked']
            assert result['network_blocked']
            (folder / 'disease-only.wav').write_bytes(audio)
            measure_control(result)
            (folder / 'disease-only-results.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
            print(json.dumps(result, indent=2), flush=True)
        finally:
            shutdown_workers()
        return
    if '--control-only' in sys.argv:
        result = measure_control(json.loads((folder / 'latency-results.json').read_text()))
        (folder / 'latency-results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(json.dumps(result, indent=2))
        return
    result = {}
    short = short_summary('Gray Leaf Spot')
    start = time.perf_counter()
    clip = common_clip(short)
    assert clip is not None
    result['primary_first_clip_seconds'] = time.perf_counter() - start
    reads = []
    for _ in range(50):
        start = time.perf_counter()
        assert common_clip(short) == clip
        reads.append(time.perf_counter() - start)
    result['primary_clip_median_seconds'] = statistics.median(reads)
    result['primary_clip_p95_seconds'] = sorted(reads)[47]
    # Same session-state lookup as the primary control; excludes browser/network buffering.
    cache = {'key': 'current-result', 'audio': clip}
    reads = []
    for _ in range(1000):
        start = time.perf_counter()
        assert cache['key'] == 'current-result'
        audio = cache['audio']
        reads.append(time.perf_counter() - start)
    result['cached_bytes_median_seconds'] = statistics.median(reads)
    with wave.open(io.BytesIO(clip), 'rb') as wav:
        result['short_audio_seconds'] = wav.getnframes() / wav.getframerate()
    start = time.perf_counter()
    before = worker_stats()
    result['persistent_startup_seconds'] = time.perf_counter() - start
    result['worker_pid'] = before['worker_pid']
    start = time.perf_counter()
    dynamic = synthesize(short)
    result['short_dynamic_seconds'] = time.perf_counter() - start
    assert dynamic == clip, 'Short dynamic synthesis changed approved voice output'
    detailed = build_summary('Gray Leaf Spot')
    start = time.perf_counter()
    audio = synthesize(detailed)
    result['detailed_dynamic_seconds'] = time.perf_counter() - start
    result['detailed_text'] = detailed
    result['detailed_wav_sha256'] = hashlib.sha256(audio).hexdigest()
    after = worker_stats()
    assert before['worker_pid'] == after['worker_pid'] and after['model_loads'] == 1
    result.update(after)
    result['network_blocked'] = _worker(_command(), _environment()).startup['network_blocked']
    assert result['network_blocked']
    shutdown_workers()
    measure_control(result)
    (folder / 'latency-results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
