"""Verified pre-generated MMS clips; works without the optional TTS environment."""
import hashlib
import io
import json
from pathlib import Path
import wave
from tts_service import ROOT, MODEL_REVISION

CLIP_DIR = ROOT / 'assets' / 'somali-voice' / MODEL_REVISION


def common_clip(text, language='Soomaali', directory=CLIP_DIR):
    if language != 'Soomaali':
        return None
    try:
        manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
        if manifest['revision'] != MODEL_REVISION:
            return None
        for entry in manifest['clips'].values():
            if entry['text'] != text or entry['language'] != language:
                continue
            filename = entry['file']
            if Path(filename).name != filename or not filename.endswith('.wav'):
                return None
            audio = (directory / filename).read_bytes()
            if hashlib.sha256(audio).hexdigest() != entry['sha256']:
                return None
            with wave.open(io.BytesIO(audio), 'rb') as wav:
                if wav.getframerate() != 16000 or wav.getnchannels() != 1 or wav.getsampwidth() != 2 or wav.getnframes() <= 0:
                    return None
            return audio
    except (OSError, ValueError, KeyError, TypeError, wave.Error, EOFError):
        pass
    return None
