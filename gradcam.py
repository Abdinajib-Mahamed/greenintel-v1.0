"""Read-only Grad-CAM for the exported nested MobileNetV2 classifier."""
from dataclasses import dataclass
import numpy as np
from PIL import Image
from maize_common import CLASS_NAMES, open_rgb, prepare_image


class GradCAMUnavailable(RuntimeError):
    """The model or image cannot provide a valid attention map."""


@dataclass
class AttentionMap:
    original: Image.Image
    overlay: Image.Image
    heatmap: np.ndarray
    class_index: int
    layer_name: str
    has_positive_signal: bool


def overlay_heatmap(image, heatmap, opacity=0.5):
    """Yellow-to-red positive attention; zero attention leaves pixels untouched."""
    heatmap = np.asarray(heatmap, dtype=np.float32)
    if (heatmap.ndim != 2 or heatmap.size == 0
            or not np.isfinite(heatmap).all()
            or np.any(heatmap < 0) or np.any(heatmap > 1)
            or not 0 <= opacity <= 1):
        raise GradCAMUnavailable("Invalid heatmap or overlay opacity.")
    image = open_rgb(image)
    strength = np.asarray(Image.fromarray(heatmap).resize(
        image.size, Image.Resampling.BILINEAR), dtype=np.float32)
    color = np.stack([np.ones_like(strength), 1 - strength,
                      np.zeros_like(strength)], axis=-1) * 255
    alpha = opacity * strength[..., None]
    pixels = np.asarray(image, dtype=np.float32)
    return Image.fromarray(np.rint(pixels * (1 - alpha) + color * alpha).astype(np.uint8))


class GradCAM:
    """Reuse loaded layers and weights; never change activation/trainable flags.

    Separate the outer preprocessing, nested backbone, and classification head
    to keep the inner convolution connected to the gradient tape in Keras 3.
    Unsupported exports fail explicitly rather than silently explaining a
    different graph. The final Dense logit is used to avoid softmax saturation.
    """

    def __init__(self, model, class_count=4, binary_sigmoid=False):
        import tensorflow as tf
        self.model = model
        self.class_count = class_count
        self.binary_sigmoid = binary_sigmoid
        outputs = 1 if binary_sigmoid else class_count
        activation = 'sigmoid' if binary_sigmoid else 'softmax'
        if class_count not in (2, 3, 4) or (binary_sigmoid and class_count != 2):
            raise GradCAMUnavailable('Unsupported class contract.')
        if tuple(model.input_shape) != (None, 256, 256, 3) or tuple(model.output_shape) != (None, outputs):
            raise GradCAMUnavailable("Model shapes do not match the selected 256 x 256 RGB class contract.")
        candidates = [(i, layer) for i, layer in enumerate(model.layers)
                      if isinstance(layer, tf.keras.Model)
                      and any(isinstance(child, tf.keras.layers.Conv2D) for child in layer.layers)]
        if len(candidates) != 1:
            raise GradCAMUnavailable("Expected one nested convolutional backbone.")
        index, backbone = candidates[0]
        tail = model.layers[index + 1:]
        if (index < 1 or len(tail) != 3
                or not isinstance(tail[0], tf.keras.layers.GlobalAveragePooling2D)
                or not isinstance(tail[1], tf.keras.layers.Dropout)
                or not isinstance(tail[2], tf.keras.layers.Dense)
                or tail[2].units != outputs
                or tail[2].get_config().get("activation") != activation):
            raise GradCAMUnavailable("Unsupported classification head.")
        feature = next((layer for layer in reversed(backbone.layers)
                        if isinstance(layer, (tf.keras.layers.Conv2D,
                                              tf.keras.layers.DepthwiseConv2D))
                        and len(layer.output.shape) == 4), None)
        if feature is None:
            raise GradCAMUnavailable("No spatial convolutional feature layer found.")
        self.layer_name = f"{backbone.name}/{feature.name}"
        self.prefix = tf.keras.Model(model.inputs[0], model.layers[index - 1].output)
        self.features = tf.keras.Model(backbone.inputs[0], [feature.output, backbone.output])
        self.pool, self.dropout, self.classifier = tail

    def generate(self, source, class_index=None):
        """Explain the predicted class by default; explicit indices support audits."""
        import tensorflow as tf
        original = open_rgb(source)
        batch = tf.convert_to_tensor(prepare_image(original)[None], dtype=tf.float32)
        probabilities = np.asarray(self.model(batch, training=False))
        if self.binary_sigmoid and probabilities.shape == (1, 1):
            probabilities = np.concatenate([1 - probabilities, probabilities], axis=1)
        if (probabilities.shape != (1, self.class_count) or not np.isfinite(probabilities).all()
                or np.any(probabilities < 0) or np.any(probabilities > 1)
                or not np.allclose(probabilities.sum(axis=1), 1, atol=1e-4)):
            raise GradCAMUnavailable("Invalid model probabilities.")
        if class_index is None:
            class_index = int(np.argmax(probabilities[0]))
        if (isinstance(class_index, (bool, np.bool_))
                or not isinstance(class_index, (int, np.integer))
                or not 0 <= class_index < self.class_count):
            raise GradCAMUnavailable("Class index is outside the selected model's output order.")
        normalized = self.prefix(batch, training=False)
        with tf.GradientTape(watch_accessed_variables=False) as tape:
            # Explicit watching also supports a completely frozen backbone.
            tape.watch(normalized)
            activations, output = self.features(normalized, training=False)
            pooled = self.dropout(self.pool(output), training=False)
            logits = tf.linalg.matmul(pooled, self.classifier.kernel)
            if self.classifier.use_bias:
                logits = tf.nn.bias_add(logits, self.classifier.bias)
            score = (logits[:, 0] * (-1 if class_index == 0 else 1)
                     if self.binary_sigmoid else logits[:, int(class_index)])
        if self.binary_sigmoid:
            reconstructed = tf.sigmoid(logits).numpy()
            reconstructed = np.concatenate([1 - reconstructed, reconstructed], axis=1)
        else:
            reconstructed = tf.nn.softmax(logits).numpy()
        if not np.allclose(reconstructed, probabilities, rtol=1e-5, atol=1e-6):
            raise GradCAMUnavailable("Attention graph does not match model predictions.")
        gradients = tape.gradient(score, activations)
        if gradients is None or not bool(tf.reduce_all(tf.math.is_finite(gradients))):
            raise GradCAMUnavailable("No finite gradients for this image.")
        weights = tf.reduce_mean(gradients, axis=(1, 2), keepdims=True)
        heatmap = tf.nn.relu(tf.reduce_sum(weights * activations, axis=-1))[0].numpy()
        if not np.isfinite(heatmap).all():
            raise GradCAMUnavailable("Non-finite attention values.")
        peak = float(heatmap.max())
        positive = peak > 0
        if positive:
            heatmap = heatmap / peak
        # A zero map is legitimate; never invent a highlighted region.
        return AttentionMap(original, overlay_heatmap(original, heatmap), heatmap,
                            int(class_index), self.layer_name, positive)
