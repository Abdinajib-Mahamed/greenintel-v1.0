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
