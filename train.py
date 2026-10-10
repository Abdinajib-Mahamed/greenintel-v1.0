"""Real PlantVillage / MobileNetV2 training. Run --help for options."""
import argparse
import csv
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from datetime import datetime, timezone
import numpy as np
from maize_common import (CLASS_NAMES, SOURCE_FOLDERS, DATA_REVISION, PREPROCESSING,
                          SEED, collect_unique, split_rows, prepare_image,
                          sha256_file, write_json)

REPOSITORY = "https://github.com/spMohanty/PlantVillage-Dataset.git"

def download_data(destination):
    """Sparse checkout of original color maize images at an immutable revision."""
    destination = Path(destination).resolve()
    def git(*args):
        return subprocess.check_output(["git", "-C", str(destination), *args], text=True).strip()
    if not destination.exists():
        subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout",
                        REPOSITORY, str(destination)], check=True)
        git("sparse-checkout", "init", "--cone")
        git("sparse-checkout", "set", *["raw/color/" + f for f in SOURCE_FOLDERS])
        git("checkout", "--detach", DATA_REVISION)
    if git("rev-parse", "HEAD") != DATA_REVISION:
        raise RuntimeError("Dataset revision mismatch. Use a new --data directory.")
    if git("status", "--porcelain", "--untracked-files=all"):
        raise RuntimeError("Dataset checkout is modified; use a fresh --data directory.")
    return destination / "raw" / "color"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="PlantVillage-Dataset")
    parser.add_argument("--output", default="runs/maize")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--fine-tune-epochs", type=int, default=15)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    if min(args.epochs, args.fine_tune_epochs, args.batch_size) < 1:
        parser.error("Epochs and batch size must be positive.")
    out = Path(args.output).resolve()
    if out.exists() and any(out.iterdir()):
        raise RuntimeError("Output directory must be empty. Keep previous runs for audit.")
    out.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("TF_DETERMINISTIC_OPS", "1")
    import tensorflow as tf
    import keras
    import PIL
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tf.keras.utils.set_random_seed(SEED)
    tf.config.experimental.enable_op_determinism()
    root = download_data(args.data)
    rows, duplicates = collect_unique(root)
    splits = split_rows(rows)
    write_json(out / "duplicates_removed.json", duplicates)
    write_json(out / "split_manifest.json", {
        "seed": SEED, "strategy": "stratified_image_level_70_15_15",
        "source": REPOSITORY, "revision": DATA_REVISION, "splits": splits})
    counts = {name: {label: sum(r["label"] == i for r in entries)
                     for i, label in enumerate(CLASS_NAMES)}
              for name, entries in splits.items()}
    write_json(out / "split_counts.json", counts)
    print("Unique images:", len(rows), "Removed duplicates:", len(duplicates))
    print(json.dumps(counts, indent=2))

    def dataset(entries, training=False):
        paths = [str(root / row["path"]) for row in entries]
        labels = [row["label"] for row in entries]
        ds = tf.data.Dataset.from_tensor_slices((paths, labels))
        if training:
            ds = ds.shuffle(len(entries), seed=SEED, reshuffle_each_iteration=True)
        def decode(path, label):
            def read(p):
                return prepare_image(p.numpy().decode("utf-8"))
            image = tf.py_function(read, [path], Tout=tf.float32)
            image.set_shape((256, 256, 3))
            return image, label
        # Shared Pillow reader guarantees identical train/app preprocessing.
        ds = ds.map(decode, num_parallel_calls=tf.data.AUTOTUNE, deterministic=True)
        return ds.batch(args.batch_size).prefetch(tf.data.AUTOTUNE)

    train_ds = dataset(splits["train"], True)
    val_ds = dataset(splits["validation"])
    train_labels = np.array([r["label"] for r in splits["train"]])
    class_weights = {i: float(len(train_labels) / (4 * np.sum(train_labels == i))) for i in range(4)}
    write_json(out / "class_weights.json", class_weights)
    augmentation = tf.keras.Sequential([
        tf.keras.layers.RandomFlip("horizontal_and_vertical", seed=SEED),
        tf.keras.layers.RandomRotation(0.08, fill_mode="reflect", seed=SEED + 1),
        tf.keras.layers.RandomZoom(0.1, fill_mode="reflect", seed=SEED + 2),
        tf.keras.layers.RandomContrast(0.1, seed=SEED + 3),
    ], name="training_augmentation")
    base = tf.keras.applications.MobileNetV2(
        input_shape=(256, 256, 3), include_top=False, weights="imagenet")
    base.trainable = False
    inputs = tf.keras.Input((256, 256, 3), name="rgb_0_255")
    x = augmentation(inputs)  # Random layers are inactive in validation/test/inference.
    x = tf.keras.layers.Rescaling(1 / 127.5, offset=-1,
                                 name="mobilenet_normalization")(x)
    x = base(x, training=False)  # Keep batch-normalization statistics frozen.
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.25, seed=SEED + 4)(x)
    outputs = tf.keras.layers.Dense(4, activation="softmax", name="disease")(x)
    model = tf.keras.Model(inputs, outputs, name="maize_mobilenetv2")
    model.summary(print_fn=lambda line: print(line))
    with (out / "model_summary.txt").open("w", encoding="utf-8") as f:
        model.summary(print_fn=lambda line: f.write(line + "\n"))

    def compile_model(lr):
        model.compile(optimizer=tf.keras.optimizers.Adam(lr),
                      loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    def callbacks(stage):
        return [
            tf.keras.callbacks.ModelCheckpoint(str(out / (stage + ".keras")),
                monitor="val_loss", save_best_only=True),
            tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=5,
                restore_best_weights=True),
            tf.keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5,
                patience=2, min_lr=1e-7),
            tf.keras.callbacks.CSVLogger(str(out / (stage + "_history.csv"))),
            tf.keras.callbacks.TerminateOnNaN(),
        ]

    compile_model(1e-3)
    head_history = model.fit(train_ds, validation_data=val_ds, epochs=args.epochs,
                            class_weight=class_weights, callbacks=callbacks("head_best"))
    # Start fine-tuning from the best validation-loss checkpoint.
    model = tf.keras.models.load_model(out / "head_best.keras", compile=False)
    base = next(layer for layer in model.layers if isinstance(layer, tf.keras.Model)
                and layer.name.startswith("mobilenetv2"))
    base.trainable = True
    for layer in base.layers[:-30]:
        layer.trainable = False
    for layer in base.layers:
        if isinstance(layer, tf.keras.layers.BatchNormalization):
            layer.trainable = False
    compile_model(1e-5)
    fine_history = model.fit(train_ds, validation_data=val_ds, epochs=args.fine_tune_epochs,
                            class_weight=class_weights, callbacks=callbacks("fine_best"))

    # Selection uses validation ONLY. Test set is evaluated after selection is fixed.
    candidates = {}
    for stage in ("head_best", "fine_best"):
        candidate = tf.keras.models.load_model(out / (stage + ".keras"), compile=False)
        candidate.compile(loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        candidates[stage] = float(candidate.evaluate(val_ds, verbose=0)[0])
    if not all(np.isfinite(list(candidates.values()))):
        raise RuntimeError("Non-finite validation loss. No model will be exported.")
    selected = min(candidates, key=candidates.get)
    model = tf.keras.models.load_model(out / (selected + ".keras"), compile=False)
    test_ds = dataset(splits["test"])
    probabilities = model.predict(test_ds, verbose=1)
    if probabilities.shape != (len(splits["test"]), 4) or not np.isfinite(probabilities).all():
        raise RuntimeError("Invalid held-out predictions. No export.")
    truth = np.array([r["label"] for r in splits["test"]])
    predicted = probabilities.argmax(axis=1)
    report = classification_report(truth, predicted, labels=list(range(4)),
                                   target_names=CLASS_NAMES, output_dict=True, zero_division=0)
    matrix = confusion_matrix(truth, predicted, labels=list(range(4)))
    metrics = {"accuracy": float(accuracy_score(truth, predicted)),
               "classification_report": report, "confusion_matrix": matrix.tolist(),
               "class_names": CLASS_NAMES, "test_size": len(truth)}
    write_json(out / "test_metrics.json", metrics)
    with (out / "test_predictions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["path", "true_class", "predicted_class", *CLASS_NAMES])
        for row, pred, probs in zip(splits["test"], predicted, probabilities):
            writer.writerow([row["path"], row["class_name"], CLASS_NAMES[int(pred)], *probs.tolist()])
    fig, ax = plt.subplots(figsize=(8, 7))
    display = ax.imshow(matrix, cmap="Greens")
    fig.colorbar(display, ax=ax)
    ax.set(xticks=range(4), yticks=range(4), xticklabels=CLASS_NAMES, yticklabels=CLASS_NAMES,
           xlabel="Predicted class", ylabel="True class", title="Held-out PlantVillage test images")
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    for i in range(4):
        for j in range(4):
            ax.text(j, i, str(matrix[i, j]), ha="center", va="center")
    fig.tight_layout()
    fig.savefig(out / "confusion_matrix.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, metric in zip(axes, ["loss", "accuracy"]):
        train_values = head_history.history[metric] + fine_history.history[metric]
        val_values = head_history.history["val_" + metric] + fine_history.history["val_" + metric]
        ax.plot(train_values, label="train")
        ax.plot(val_values, label="validation")
        ax.axvline(len(head_history.history[metric]) - 0.5, linestyle="--", color="gray")
        ax.set(xlabel="Epoch (0-based)", ylabel=metric)
        ax.legend()
    fig.tight_layout()
    fig.savefig(out / "learning_curves.png", dpi=160)
    plt.close(fig)

    # Compare real image predictions before and after serialization.
    export_path = out / "maize_disease_detection_model.keras"
    sample = np.stack([prepare_image(root / row["path"]) for row in splits["validation"][:4]])
    before = np.asarray(model(sample, training=False))
    model.save(export_path)
    reloaded = tf.keras.models.load_model(export_path, compile=False, safe_mode=True)
    np.testing.assert_allclose(before, np.asarray(reloaded(sample, training=False)),
                               rtol=1e-5, atol=1e-6)
    metadata = {
        "schema_version": 1, "training_completed": True,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "model_file": export_path.name, "model_sha256": sha256_file(export_path),
        "class_names": CLASS_NAMES, "input_shape": [None, 256, 256, 3],
        "preprocessing": PREPROCESSING, "output_activation": "softmax",
        "architecture": "MobileNetV2 ImageNet transfer learning",
        "dataset": {"repository": REPOSITORY, "revision": DATA_REVISION, "subdirectory": "raw/color",
                    "source_folders": SOURCE_FOLDERS, "duplicates_removed": len(duplicates)},
        "split": {"seed": SEED, "strategy": "stratified_image_level_70_15_15", "counts": counts,
                  "manifest_sha256": sha256_file(out / "split_manifest.json")},
        "training": {"head_epochs_run": len(head_history.epoch),
                     "fine_tune_epochs_run": len(fine_history.epoch),
                     "selected_checkpoint": selected, "validation_losses": candidates,
                     "class_weights": class_weights},
        "test_metrics": metrics,
        "versions": {"tensorflow": tf.__version__, "keras": keras.__version__,
                     "numpy": np.__version__, "pillow": PIL.__version__, "python": platform.python_version()},
        "limitations": [
            "Image-level splits can share leaves/plants/backgrounds despite exact deduplication.",
            "Test accuracy on controlled PlantVillage images does not establish field performance.",
            "Only four classes; non-maize and unseen conditions can receive confident incorrect labels.",
            "Softmax scores are not calibrated diagnostic certainty.",
            "Independent leaf/plant/farm and local field evaluation is still required."
        ],
    }
    write_json(out / "model_metadata.json", metadata)
    from inference import load_artifacts, predict_image
    checked_model, _ = load_artifacts(out)
    predict_image(checked_model, root / splits["validation"][0]["path"])
    (out / "environment.txt").write_text(
        subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True), encoding="utf-8")
    write_json(out / "training_history.json", {
        "head": head_history.history, "fine_tune": fine_history.history})
    print(json.dumps(metrics, indent=2))
    print("Completed real training and held-out evaluation. Export:", out)

if __name__ == "__main__":
    main()
