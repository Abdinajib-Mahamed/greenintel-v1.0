"""Optional local subprocess adapter. Standard library only in the core app."""
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import wave
import atexit
import queue
import threading
import uuid

ROOT = Path(__file__).resolve().parent
MODEL_SOURCE = 'facebook/mms-tts-som'
MODEL_REVISION = '8ddd841a6b4303b2bf778ea8ce93ea2ef349d182'
MODEL_DIR = ROOT / '.tts-models' / 'mms-tts-som' / MODEL_REVISION
PYTHON = ROOT / '.tts-venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
ASSETS = ('config.json', 'model.safetensors', 'tokenizer_config.json',
          'special_tokens_map.json', 'vocab.json')


class TTSUnavailable(RuntimeError):
    pass


class WarmWorker:
    """One serialized, restartable child process; no torch in the app process."""
    def __init__(self, command, env):
        self.command, self.env = command, env
        self.process = None
        self.lock = threading.Lock()
        self.messages = None
        self.startup = None
        self.warming = False

    @staticmethod
    def _read(stream, messages):
        try:
            for line in stream:
                messages.put(json.loads(line))
        except (OSError, ValueError):
            pass
        finally:
            messages.put(None)
            stream.close()

    def _receive(self, timeout):
        try:
            message = self.messages.get(timeout=timeout)
        except queue.Empty as exc:
            raise TTSUnavailable('Speech worker timed out') from exc
        if not isinstance(message, dict):
            raise TTSUnavailable('Speech worker exited')
        return message

    def _start(self, timeout):
        if self.process is not None and self.process.poll() is None:
            return
        self._stop()
        self.messages = queue.Queue()
        self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True, encoding='utf-8',
                                        bufsize=1, env=self.env,
                                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        threading.Thread(target=self._read, args=(self.process.stdout, self.messages), daemon=True).start()
        self.startup = self._receive(timeout)
        if not self.startup.get('ready'):
            raise TTSUnavailable('Speech worker did not initialize')

    def request(self, payload, timeout=180):
        # Include queueing in the timeout: concurrent browser sessions cannot wait forever.
        import time
        deadline = time.monotonic() + timeout
        if not self.lock.acquire(timeout=timeout):
            raise TTSUnavailable('Speech worker busy')
        try:
            self._start(max(.01, deadline - time.monotonic()))
            request_id = uuid.uuid4().hex
            self.process.stdin.write(json.dumps({**payload, 'id': request_id}, ensure_ascii=False) + '\n')
            self.process.stdin.flush()
            response = self._receive(max(.01, deadline - time.monotonic()))
            if response.get('id') != request_id or 'error' in response:
                raise TTSUnavailable('Speech worker request failed')
            return response['result']
        except (OSError, TTSUnavailable, KeyError, ValueError) as exc:
            self._stop()
            raise TTSUnavailable('Local speech unavailable') from exc
        finally:
            self.lock.release()

    def _stop(self):
        process, self.process = self.process, None
        if process is None:
            return
        if process.poll() is None:
            if os.name == 'nt':
                try:
                    subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                                   capture_output=True, timeout=10,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                except (OSError, subprocess.SubprocessError):
                    pass
            try:
                process.kill()
                process.wait(timeout=5)
            except (OSError, subprocess.SubprocessError):
                pass
        # Reader owns stdout; it exits on EOF. Never close its stream from another thread.
        try:
            process.stdin.close()
        except (OSError, ValueError):
            pass

    def close(self):
        if self.lock.acquire(timeout=1):
            try:
                self._stop()
            finally:
                self.lock.release()


_workers = {}
_workers_lock = threading.Lock()


def _worker(command, env):
    key = tuple(command)
    with _workers_lock:
        if key not in _workers:
            _workers[key] = WarmWorker(command, env)
        return _workers[key]


def shutdown_workers():
    for worker in list(_workers.values()):
        worker.close()


atexit.register(shutdown_workers)


def _environment():
    env = os.environ.copy()
    env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
               USE_TF='0', USE_TORCH='1', PYTHONIOENCODING='utf-8')
    return env


def _command(python=PYTHON, model_dir=MODEL_DIR):
    return [str(python), str(ROOT / 'tts_worker.py'), '--model-dir', str(model_dir), '--serve', '--block-network']


def worker_stats(timeout=180):
    return _worker(_command(), _environment()).request({'op': 'stats'}, timeout)


def warmup():
    """Optional background startup; primary clip playback never waits for it."""
    if not availability()[0]:
        return
    worker = _worker(_command(), _environment())
    with _workers_lock:
        if worker.warming or (worker.process is not None and worker.process.poll() is None):
            return
        worker.warming = True
    def prepare():
        try:
            worker.request({'op': 'stats'})
        except TTSUnavailable:
            pass
        finally:
            worker.warming = False
    threading.Thread(target=prepare, daemon=True).start()


def _run_worker(command, *, input, timeout, env):
    """Use persistent serving by default; retain bounded one-shot CLI support."""
    if '--serve' in command:
        return _worker(command, env).request(json.loads(input), timeout)
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, encoding='utf-8', env=env,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) as process:
        try:
            stdout, stderr = process.communicate(input, timeout=timeout)
        except subprocess.TimeoutExpired:
            if os.name == 'nt':
                try:
                    subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                                   capture_output=True, timeout=10,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                except (OSError, subprocess.SubprocessError):
                    pass
            process.kill()
            try:
                process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                # A failed OS tree cleanup must not block the core application.
                process.stdout.close()
                process.stderr.close()
            raise
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, command)


def availability(python=PYTHON, model_dir=MODEL_DIR):
    """Cheap local readiness check; import/runtime errors are handled on request."""
    try:
        if not Path(python).is_file():
            return False, 'environment missing'
        if any(not (Path(model_dir) / name).is_file() for name in ASSETS):
            return False, 'model assets missing'
        manifest = json.loads((Path(model_dir) / 'manifest.json').read_text(encoding='utf-8'))
        if manifest.get('revision') != MODEL_REVISION or manifest.get('source') != MODEL_SOURCE:
            return False, 'model revision mismatch'
        return True, ''
    except (OSError, ValueError):
        return False, 'model manifest unavailable'


def synthesize(text, *, python=PYTHON, model_dir=MODEL_DIR, timeout=180):
    if not isinstance(text, str) or not text.strip() or len(text) > 12000:
        raise TTSUnavailable('Invalid narration')
    if not availability(python, model_dir)[0]:
        raise TTSUnavailable('Local speech assets unavailable')
    env = _environment()
    try:
        with tempfile.TemporaryDirectory(prefix='greenintel-tts-') as folder:
            output = Path(folder) / 'speech.wav'
            request = json.dumps({'text': text, 'output': str(output)}, ensure_ascii=False)
            _run_worker(_command(python, model_dir),
                        input=request, timeout=timeout, env=env)
            if not output.is_file() or output.stat().st_size > 20_000_000:
                raise TTSUnavailable('Invalid audio output')
            audio = output.read_bytes()
            with wave.open(io.BytesIO(audio), 'rb') as wav:
                if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or wav.getnframes() == 0:
                    raise TTSUnavailable('Invalid audio format')
            return audio
    except (OSError, subprocess.SubprocessError, wave.Error, EOFError) as exc:
        raise TTSUnavailable('Local speech generation failed') from exc
