"""Explicit opt-in installer. Never called by the application.

Run with --accept-noncommercial only for the experimental CC BY-NC 4.0 backend.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
import venv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tts_service import MODEL_DIR, MODEL_SOURCE, MODEL_REVISION, PYTHON, ASSETS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--accept-noncommercial', action='store_true')
    args = parser.parse_args()
    if not args.accept_noncommercial:
        parser.error('Requires explicit acceptance of experimental CC BY-NC 4.0 assets; not approved for commercial deployment')
    if not PYTHON.is_file():
        venv.create(ROOT / '.tts-venv', with_pip=True)
    subprocess.run([str(PYTHON), '-m', 'pip', 'install', '-r', str(ROOT / 'requirements-tts.txt')], check=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name in (*ASSETS, 'README.md'):
        target = MODEL_DIR / name
        if not target.is_file():
            url = f'https://huggingface.co/{MODEL_SOURCE}/resolve/{MODEL_REVISION}/{name}'
            temporary = target.with_suffix(target.suffix + '.part')
            with urllib.request.urlopen(url, timeout=120) as response, temporary.open('wb') as output:
                while block := response.read(1024 * 1024):
                    output.write(block)
            temporary.replace(target)
    manifest = {'source': MODEL_SOURCE, 'revision': MODEL_REVISION, 'license': 'CC BY-NC 4.0',
                'sha256': {name: hashlib.sha256((MODEL_DIR / name).read_bytes()).hexdigest() for name in ASSETS},
                'asset_bytes': sum((MODEL_DIR / name).stat().st_size for name in ASSETS)}
    (MODEL_DIR / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
