"""Fail-closed loading of a trained model and its exact matching metadata."""
from pathlib import Path
import json
import numpy as np
from maize_common import CLASS_NAMES, PREPROCESSING, prepare_image, sha256_file

MODEL_NAME = "maize_disease_detection_model.keras"
METADATA_NAME = "model_metadata.json"

class ModelUnavailable(RuntimeError):
    pass

def validate_metadata(metadata, model_path):
    if metadata.get("schema_version") != 1 or metadata.get("training_completed") is not True:
        raise ModelUnavailable("Metadata does not describe a completed training run.")
    if metadata.get("class_names") != CLASS_NAMES:
        raise ModelUnavailable("Class order mismatch. Export the model and metadata together.")
    if metadata.get("input_shape") != [None, 256, 256, 3]:
        raise ModelUnavailable("Expected a 256 x 256 RGB model.")
    if metadata.get("preprocessing") != PREPROCESSING:
        raise ModelUnavailable("Preprocessing mismatch. Use the supplied training notebook.")
    if metadata.get("output_activation") != "softmax":
        raise ModelUnavailable("Expected four softmax probabilities.")
    if metadata.get("model_file") != MODEL_NAME:
        raise ModelUnavailable("Unexpected model filename.")
    if metadata.get("model_sha256") != sha256_file(model_path):
        raise ModelUnavailable("Model checksum mismatch. Copy both files from the same export.")

def load_artifacts(directory):
    directory = Path(directory)
    model_path, metadata_path = directory / MODEL_NAME, directory / METADATA_NAME
    if not model_path.is_file() or not metadata_path.is_file():
        raise ModelUnavailable(
            "Model tababaran lama helin. Ku orod maize_training_colab.ipynb gudaha Colab, "
            "kadib geli maize_disease_detection_model.keras iyo model_metadata.json "
            "galka app.py. Saadaashu way xiran tahay ilaa labada fayl la helo.")
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        validate_metadata(metadata, model_path)
        import tensorflow as tf
        model = tf.keras.models.load_model(model_path, compile=False, safe_mode=True)
        if tuple(model.input_shape) != (None, 256, 256, 3) or tuple(model.output_shape) != (None, 4):
            raise ModelUnavailable("Model tensor shapes do not match the metadata.")
        normalization = model.get_layer("mobilenet_normalization")
        if not isinstance(normalization, tf.keras.layers.Rescaling):
            raise ModelUnavailable("Missing in-model MobileNetV2 normalization.")
        config = normalization.get_config()
        if not np.isclose(config["scale"], 1 / 127.5) or not np.isclose(config["offset"], -1):
            raise ModelUnavailable("Incorrect normalization scale or offset.")
        if model.layers[-1].get_config().get("activation") != "softmax":
            raise ModelUnavailable("The classifier output must be softmax.")
        return model, metadata
    except ModelUnavailable:
        raise
    except Exception as exc:
        raise ModelUnavailable(f"Model-ka lama furi karo; saadaashu way xiran tahay. {exc}") from exc

def predict_probabilities(model, source):
    batch = np.expand_dims(prepare_image(source), 0)
    probabilities = np.asarray(model(batch, training=False), dtype=np.float32)
    if (probabilities.shape != (1, 4) or not np.isfinite(probabilities).all()
            or (probabilities < 0).any() or (probabilities > 1).any()
            or not np.allclose(probabilities.sum(axis=1), 1, atol=1e-4)):
        raise ModelUnavailable("Model returned invalid probabilities. No prediction is shown.")
    return probabilities[0]


def predict_image(model, source):
    probabilities = predict_probabilities(model, source)
    index = int(np.argmax(probabilities))
    return index, round(float(probabilities[index]) * 100, 2)


# Explicit export order; never derive labels from sorted folder names.
HIERARCHICAL_VERSION = 'v1.2e'
STAGE2_CLASSES = ('Northern_Leaf_Blight', 'Common_Rust', 'Gray_Leaf_Spot')
HIERARCHICAL_CLASS_MAP = dict(zip(STAGE2_CLASSES, CLASS_NAMES[:3])) | {'Healthy': 'Healthy'}
HIERARCHICAL_FILES = ('greenintel_v1_2e_healthy_diseased.keras',
                      'greenintel_v1_2e_disease_specialist.keras',
                      'hierarchical_config.json', 'integration_metadata.json')


def _load_candidate_model(path):
    """Adapt only a null Dense export field; keep all archive weight bytes intact.

    Keras 3.9 does not accept newer exports' quantization_config=None.
    No global deserializer changes or unsafe Lambda loading are permitted.
    """
    import tempfile
    import zipfile
    import tensorflow as tf
    with zipfile.ZipFile(path) as original:
        config = json.loads(original.read('config.json'))
        changed = False

        def visit(node):
            nonlocal changed
            if isinstance(node, dict):
                if node.get('class_name') == 'Dense' and 'quantization_config' in node.get('config', {}):
                    if node['config']['quantization_config'] is not None:
                        raise ModelUnavailable('Quantized candidate exports are not supported.')
                    del node['config']['quantization_config']
                    changed = True
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)

        visit(config)
        if not changed:
            return tf.keras.models.load_model(path, compile=False, safe_mode=True)
        with tempfile.TemporaryDirectory(prefix='greenintel-candidate-') as folder:
            compatible = Path(folder) / 'candidate.keras'
            with zipfile.ZipFile(compatible, 'w') as output:
                for member in original.infolist():
                    data = json.dumps(config).encode('utf-8') if member.filename == 'config.json' else original.read(member)
                    output.writestr(member, data)
            return tf.keras.models.load_model(compatible, compile=False, safe_mode=True)


def load_hierarchical_artifacts(directory):
    """Load only the pinned, supplied candidate pair; never fall back silently."""
    directory = Path(directory)
    try:
        if not all((directory / name).is_file() for name in HIERARCHICAL_FILES):
            raise ModelUnavailable('Experimental model bundle is incomplete. Select the stable model to continue.')
        config = json.loads((directory / HIERARCHICAL_FILES[2]).read_text(encoding='utf-8'))
        metadata = json.loads((directory / HIERARCHICAL_FILES[3]).read_text(encoding='utf-8'))
        if (config.get('stage1') != {'0': 'Healthy', '1': 'Diseased', 'threshold': 0.5}
                or config.get('stage2') != dict(zip(('0', '1', '2'), STAGE2_CLASSES))
                or config.get('external_validation') is not False
                or metadata.get('version') != HIERARCHICAL_VERSION
                or metadata.get('stage2_classes') != list(STAGE2_CLASSES)
                or metadata.get('input_shape') != [None, 256, 256, 3]
                or metadata.get('input_range') != [0, 255]
                or metadata.get('normalization') != PREPROCESSING['normalization']):
            raise ModelUnavailable('Incompatible experimental configuration.')
        for name in HIERARCHICAL_FILES[:3]:
            if metadata.get('sha256', {}).get(name) != sha256_file(directory / name):
                raise ModelUnavailable('Experimental artifact checksum mismatch.')
        import tensorflow as tf
        models = []
        for name, outputs, activation in zip(HIERARCHICAL_FILES[:2], (1, 3), ('sigmoid', 'softmax')):
            model = _load_candidate_model(directory / name)
            if tuple(model.input_shape) != (None, 256, 256, 3) or tuple(model.output_shape) != (None, outputs):
                raise ModelUnavailable('Unexpected experimental tensor shape.')
            layer = model.get_layer('mobilenet_normalization')
            normalization = layer.get_config()
            if (not isinstance(layer, tf.keras.layers.Rescaling)
                    or not np.isclose(normalization['scale'], 1 / 127.5)
                    or not np.isclose(normalization['offset'], -1)
                    or model.layers[-1].get_config().get('activation') != activation):
                raise ModelUnavailable('Unexpected experimental normalization/output activation.')
            models.append(model)
        return models[0], models[1], config, metadata
    except ModelUnavailable:
        raise
    except Exception as exc:
        raise ModelUnavailable('Experimental models could not be loaded. Select the stable model to continue.') from exc


def predict_hierarchical(stage1, stage2, source, config):
    """Hard routing; scores remain stage-native, never mislabeled joint confidence.

    The configured 0.5 boundary is routing, not a calibrated abstention threshold.
    Exact ties remain uncertain. Every candidate result requires confirmation.
    """
    if config.get('stage1') != {'0': 'Healthy', '1': 'Diseased', 'threshold': 0.5} or config.get('stage2') != dict(zip(('0', '1', '2'), STAGE2_CLASSES)):
        raise ModelUnavailable('Unsupported hierarchical routing configuration.')
    batch = prepare_image(source)[None]  # raw float32 RGB [0,255], unchanged contract
    first = np.asarray(stage1(batch, training=False), dtype=np.float32)
    if first.shape != (1, 1) or not np.isfinite(first).all() or np.any(first < 0) or np.any(first > 1):
        raise ModelUnavailable('Invalid Stage 1 probabilities.')
    diseased = float(first[0, 0])
    base = {'version': HIERARCHICAL_VERSION, 'stage1_probabilities': np.array([1 - diseased, diseased], dtype=np.float32),
            'stage2_probabilities': None, 'status': 'needs_confirmation', 'result_index': None,
            'score': None, 'attention_stage': None, 'attention_index': None}
    if diseased == config['stage1']['threshold']:
        return dict(base, status='uncertain')
    if diseased < config['stage1']['threshold']:
        return dict(base, result_index=3, score=1 - diseased, attention_stage=1, attention_index=0)
    second = np.asarray(stage2(batch, training=False), dtype=np.float32)
    if (second.shape != (1, 3) or not np.isfinite(second).all() or np.any(second < 0)
            or np.any(second > 1) or not np.allclose(second.sum(axis=1), 1, atol=1e-4)):
        raise ModelUnavailable('Invalid Stage 2 probabilities.')
    base['stage2_probabilities'] = second[0].copy()
    if np.count_nonzero(second[0] == second.max()) != 1:
        return dict(base, status='uncertain')
    index = int(np.argmax(second[0]))
    return dict(base, result_index=CLASS_NAMES.index(HIERARCHICAL_CLASS_MAP[STAGE2_CLASSES[index]]),
                score=float(second[0, index]), attention_stage=2, attention_index=index)
