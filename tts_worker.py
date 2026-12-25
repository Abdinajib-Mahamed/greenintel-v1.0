"""Isolated, persistent CPU MMS worker; approved synthesis settings unchanged."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import wave


class SpeechEngine:
    def __init__(self, model_directory):
        started = time.perf_counter()
        from tts_service import MODEL_DIR, MODEL_REVISION, MODEL_SOURCE, ASSETS
        model_dir = Path(model_directory).resolve()
        if model_dir != MODEL_DIR.resolve():
            raise ValueError('Only the pinned local model directory is supported')
        manifest = json.loads((model_dir / 'manifest.json').read_text(encoding='utf-8'))
        if manifest['revision'] != MODEL_REVISION or manifest['source'] != MODEL_SOURCE:
            raise ValueError('Model identity mismatch')
        import hashlib
        for name in ASSETS:
            if hashlib.sha256((model_dir / name).read_bytes()).hexdigest() != manifest['sha256'][name]:
                raise ValueError('Asset checksum mismatch')
        import numpy as np
        import torch
        from transformers import VitsModel, AutoTokenizer
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        model = VitsModel.from_pretrained(str(model_dir), local_files_only=True, use_safetensors=True).cpu().eval()
        tokenizer = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
        self.loaded_seconds = time.perf_counter() - started
        self.model, self.tokenizer = model, tokenizer
        self.torch, self.np = torch, np
        self.syntheses = 0

    def synthesize(self, request):
        model, tokenizer, torch, np = self.model, self.tokenizer, self.torch, self.np
        text = request['text']
        if not isinstance(text, str) or not text.strip() or len(text) > 12000:
            raise ValueError('Invalid text')
        # Bound sequence memory without changing words or inventing content.
        words = text.split()
        chunks, chunk = [], ''
        for word in words:
            if len(chunk) + len(word) > 300 and chunk:
                chunks.append(chunk)
                chunk = ''
            chunk = (chunk + ' ' + word).strip()
        if chunk:
            chunks.append(chunk)
        timings = []
        for _ in range(min(5, max(1, int(request.get('repeats', 1))))):
            begin = time.perf_counter()
            parts = []
            torch.manual_seed(42)  # Worker-only randomness; never touches TensorFlow.
            with torch.inference_mode():
                for chunk in chunks:
                    inputs = tokenizer(chunk, return_tensors='pt')
                    audio = model(**inputs).waveform.squeeze().cpu().numpy()
                    parts.extend([audio, np.zeros(int(model.config.sampling_rate * .15), dtype=np.float32)])
            samples = np.concatenate(parts)
            timings.append(time.perf_counter() - begin)
        if not np.isfinite(samples).all():
            raise ValueError('Non-finite audio')
        with wave.open(request['output'], 'wb') as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(model.config.sampling_rate)
            output.writeframes((np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes())
        self.syntheses += len(timings)
        memory = None
        try:
            import psutil
            mem = psutil.Process().memory_info()
            memory = getattr(mem, 'peak_wset', mem.rss) / 1024**2
        except ImportError:
            pass
        return {'cold_load_seconds': self.loaded_seconds, 'synthesis_seconds': timings,
                'audio_seconds': len(samples) / model.config.sampling_rate,
                'peak_worker_memory_mib': memory, 'threads': torch.get_num_threads(),
                'chunks': len(chunks), **self.stats()}

    def stats(self):
        import psutil
        process = psutil.Process()
        return {'worker_pid': os.getpid(), 'model_loads': 1,
                'syntheses': self.syntheses,
                'resident_memory_mib': process.memory_info().rss / 1024**2}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-dir', required=True)
    parser.add_argument('--block-network', action='store_true')
    parser.add_argument('--serve', action='store_true')
    args = parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', USE_TF='0', USE_TORCH='1',
                      HF_HUB_DISABLE_TELEMETRY='1')
    if args.block_network:
        import socket
        def denied(*args, **kwargs):
            raise RuntimeError('Network blocked for offline verification')
        socket.socket.connect = denied
        socket.create_connection = denied
    engine = SpeechEngine(args.model_dir)
    if not args.serve:
        result = engine.synthesize(json.load(sys.stdin))
        print(json.dumps({**result, 'network_blocked': args.block_network}))
        return
    print(json.dumps({'ready': True, 'cold_load_seconds': engine.loaded_seconds,
                      'network_blocked': args.block_network, **engine.stats()}), flush=True)
    for line in sys.stdin:
        request = {}
        try:
            request = json.loads(line)
            result = engine.stats() if request.get('op') == 'stats' else engine.synthesize(request)
            print(json.dumps({'id': request['id'], 'result': result}), flush=True)
        except Exception:
            # Keep protocol aligned and allow a later request after an input failure.
            print(json.dumps({'id': request.get('id'), 'error': 'Speech unavailable'}), flush=True)


if __name__ == '__main__':
    main()
