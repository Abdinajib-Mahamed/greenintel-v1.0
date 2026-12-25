"""Read-only, single-image diagnosis. Run with the existing TensorFlow .venv.

No Streamlit, network, training, threshold edits, or persistent model writes.
The existing adapter may create and delete its temporary compatibility archive.
Exit codes: 0 = B, 1 = A, 2 = C (including missing/unmatched test image).
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class IntegrationBug(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise IntegrationBug(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def audit_config(original, adapted, path='$'):
    """Allow only removal of Dense.quantization_config when exactly null."""
    if isinstance(original, dict) and isinstance(adapted, dict):
        expected = dict(original)
        if original.get('class_name') == 'Dense':
            fields = dict(original['config'])
            if 'quantization_config' in fields and 'quantization_config' not in adapted.get('config', {}):
                require(fields['quantization_config'] is None, 'Non-null quantization removed')
                del fields['quantization_config']
                expected['config'] = fields
                print('Adapter metadata removal:', path + '.config.quantization_config = null')
        require(expected.keys() == adapted.keys(), 'Adapter changed config keys at ' + path)
        for key in expected:
            audit_config(expected[key], adapted[key], path + '.' + key)
    elif isinstance(original, list) and isinstance(adapted, list):
        require(len(original) == len(adapted), 'Adapter changed list length at ' + path)
        for index, (left, right) in enumerate(zip(original, adapted)):
            audit_config(left, right, f'{path}[{index}]')
    else:
        require(original == adapted, 'Adapter changed architecture/config at ' + path)


def load_candidate(path, tensor, tf, np):
    from inference import _load_candidate_model
    native_loader = tf.keras.models.load_model
    native_output = None
    try:
        native = native_loader(path, compile=False, safe_mode=True)
        native_output = np.asarray(native(tensor, training=False))
        print('Unadapted native loading: supported')
        del native
    except Exception as exc:
        print('Unadapted native loading unavailable:', type(exc).__name__)
        print('Reason:', str(exc)[-900:])

    def audited_loader(adapted_path, **kwargs):
        require(kwargs == {'compile': False, 'safe_mode': True}, 'Unsafe adapter loading options')
        with zipfile.ZipFile(path) as original, zipfile.ZipFile(adapted_path) as adapted:
            require(original.namelist() == adapted.namelist(), 'Adapter changed archive members')
            audit_config(json.loads(original.read('config.json')), json.loads(adapted.read('config.json')))
            for name in original.namelist():
                if name != 'config.json':
                    require(original.read(name) == adapted.read(name), 'Adapter modified archive member: ' + name)
                    print('Unchanged archive member:', name, digest(original.read(name)))
        return native_loader(adapted_path, **kwargs)

    with patch.object(tf.keras.models, 'load_model', side_effect=audited_loader):
        model = _load_candidate_model(path)
    before = np.asarray(model(tensor, training=False)).copy()
    weights = [value.copy() for value in model.get_weights()]
    # Read weights directly from the ORIGINAL archive, independently of the adapter.
    model.load_weights(path)
    after_weights = model.get_weights()
    require(len(weights) == len(after_weights) and all(np.array_equal(a, b) for a, b in zip(weights, after_weights)),
            'Adapter-loaded weights differ from original archive weights')
    require(np.array_equal(before, np.asarray(model(tensor, training=False))),
            'Outputs changed after loading original weight tensors')
    if native_output is not None:
        require(np.array_equal(before, native_output), 'Adapted and unadapted model outputs differ')
        print('Unadapted versus adapted outputs: identical')
    else:
        print('Native unadapted output comparison unavailable in this Keras version.')
    print('Adapter audit PASS: only permitted null metadata removed; architecture, preprocessing,')
    print('weight bytes and weight tensors unchanged; original-weight reload outputs identical.')
    return model


def run(image_path):
    import numpy as np
    from PIL import Image, ImageOps
    import tensorflow as tf
    from inference import (load_artifacts, predict_probabilities, predict_hierarchical,
                           HIERARCHICAL_FILES, STAGE2_CLASSES)
    from maize_common import CLASS_NAMES

    image_path = image_path.resolve(strict=True)
    raw = image_path.read_bytes()
    print('Image:', image_path)
    print('File bytes:', len(raw), 'SHA-256:', digest(raw))
    with Image.open(io.BytesIO(raw)) as original:
        print('Original dimensions:', original.size, 'mode:', original.mode)
        rgb = ImageOps.exif_transpose(original).convert('RGB')
        resized = rgb.resize((256, 256), Image.Resampling.BILINEAR)
        reference = np.asarray(resized, dtype=np.float32)[None]
    print('Independent reference: EXIF transpose -> RGB -> bilinear 256x256 -> raw float32')
    print('RGB confirmed:', resized.mode == 'RGB', 'resize:', resized.size)
    print('Tensor:', reference.shape, reference.dtype)
    print('Pixel min/max/mean:', float(reference.min()), float(reference.max()), float(reference.mean()))
    print('Tensor SHA-256:', digest(reference.tobytes()))
    print('TensorFlow:', tf.__version__, 'Keras:', tf.keras.__version__)

    bundle = ROOT / 'models/v1_2e'
    protected = [ROOT / 'maize_disease_detection_model.keras', ROOT / 'model_metadata.json',
                 *[bundle / name for name in HIERARCHICAL_FILES]]
    hashes = {path: digest(path.read_bytes()) for path in protected}
    try:
        metadata = json.loads((bundle / 'integration_metadata.json').read_text(encoding='utf-8'))
        for name in HIERARCHICAL_FILES[:3]:
            if hashes[bundle / name] != metadata['sha256'][name]:
                raise RuntimeError('Candidate checksum does not match integration metadata: ' + name)
        config = json.loads((bundle / 'hierarchical_config.json').read_text(encoding='utf-8'))
        print('Routing configuration (unchanged):', json.dumps(config))
        first = load_candidate(bundle / HIERARCHICAL_FILES[0], reference, tf, np)
        second = load_candidate(bundle / HIERARCHICAL_FILES[1], reference, tf, np)
        stable, _ = load_artifacts(ROOT)
        for name, model in [('Stage 1', first), ('Stage 2', second), ('Stable', stable)]:
            print(name, 'input/output:', model.input_shape, model.output_shape)
            print(name, 'in-model normalization:', model.get_layer('mobilenet_normalization').get_config())

        direct1 = np.asarray(first(reference, training=False))
        direct2 = np.asarray(second(reference, training=False))
        direct_stable = np.asarray(stable(reference, training=False))
        print('Raw Stage-1 sigmoid P(Diseased):', direct1.tolist())
        for label, values in [('Stage 2', zip(STAGE2_CLASSES, direct2[0])), ('Stable', zip(CLASS_NAMES, direct_stable[0]))]:
            for index, (name, value) in enumerate(values):
                print(f'{label} [{index}] {name}: {float(value):.10f} ({float(value)*100:.6f}%)')

        captured = {}
        def recording(name, model):
            def call(batch, **kwargs):
                captured[name] = np.asarray(batch).copy()
                require(kwargs == {'training': False}, name + ' not using inference mode')
                return model(batch, **kwargs)
            return call

        legacy = predict_probabilities(recording('stable', stable), raw)
        route = predict_hierarchical(recording('stage1', first), recording('stage2', second), raw, config)
        for name, tensor in captured.items():
            identical = tensor.dtype == reference.dtype and tensor.shape == reference.shape and tensor.tobytes() == reference.tobytes()
            print(name, 'tensor:', tensor.shape, tensor.dtype,
                  'min/max/mean:', float(tensor.min()), float(tensor.max()), float(tensor.mean()))
            print(name, 'reference byte identity:', identical, 'numeric identity:', np.array_equal(tensor, reference))
            require(identical, name + ' input differs from independent raw RGB reference')
        print('Stable vs experimental tensors byte/numerically identical: YES')
        print('External /255: NO; external MobileNetV2 preprocess_input: NO (raw-reference equality verified)')
        if 'stage2' not in captured:
            print('Stage 2 was evaluated directly for this diagnostic, but NOT called by normal routing.')
        require(np.array_equal(legacy, direct_stable[0]), 'Stable direct/wrapper probabilities differ')
        require(route['stage1_probabilities'][1] == direct1[0, 0], 'Stage 1 direct/wrapper sigmoid differs')
        if route['stage2_probabilities'] is not None:
            require(np.array_equal(route['stage2_probabilities'], direct2[0]), 'Stage 2 direct/wrapper probabilities differ')
        print('Direct and integrated outputs: identical; route status:', route['status'], 'result index:', route['result_index'])
        observed = (round(float(direct_stable[0, 3])*100, 2), round(float(direct1[0, 0])*100, 2), round(float(direct2[0, 0])*100, 2))
        print('Reported percentages (stable Healthy, Stage1 Diseased, Stage2 NLB):', (95.19, 85.95, 99.94))
        print('Observed percentages:', observed)
        if observed != (95.19, 85.95, 99.94) or int(np.argmax(direct_stable[0])) != 3 or route['result_index'] != 0:
            raise RuntimeError('The supplied image/run does not reproduce the exact reported result. Confirm image SHA/path and model/runtime identity; generalization cannot be concluded from a different run.')
    finally:
        for path, before in hashes.items():
            require(digest(path.read_bytes()) == before, 'Protected artifact changed: ' + str(path))
            print('Unchanged artifact SHA-256:', path.name, before)
    print('B) NO INTEGRATION BUG — STAGE-1 MODEL ITSELF PRODUCES THE FALSE DISEASE ROUTE')
    print('Scope: this exact reproduced run and audited preprocessing/adapter path. A Healthy diagnosis')
    print('is user-reported, not ground truth established by this script or by the stable model.')
    print('External field labels/evaluation are still required to establish generalization failure.')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', nargs='?', type=Path, help='Exact original image path; no substitute/default image is used')
    args = parser.parse_args()
    if args.image is None:
        print('C) INCONCLUSIVE: exact test-image path was not supplied. Pass it as the positional argument.')
        return 2
    try:
        return run(args.image)
    except IntegrationBug as exc:
        print('A) INTEGRATION/PREPROCESSING BUG FOUND:', exc)
        return 1
    except Exception as exc:
        print('C) INCONCLUSIVE:', type(exc).__name__, str(exc))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
