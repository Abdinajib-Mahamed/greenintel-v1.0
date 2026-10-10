"""Shared image contract and leakage checks; no TensorFlow dependency."""
from pathlib import Path
import hashlib
import io
import json
import numpy as np
from PIL import Image, ImageOps

CLASS_NAMES = ["Blight", "Common Rust", "Gray Leaf Spot", "Healthy"]
SOURCE_FOLDERS = [
    "Corn_(maize)___Northern_Leaf_Blight",
    "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn_(maize)___healthy",
]
IMAGE_SIZE = (256, 256)
SEED = 42
DATA_REVISION = "7f7ecc7e1eaca78107e3affe7cb5abd9427e139a"
PREPROCESSING = {
    "color_mode": "RGB", "size": [256, 256],
    "resize": "Pillow bilinear stretch", "exif_transpose": True,
    "dtype": "float32", "input_range": [0, 255],
    "normalization": "in_model: x / 127.5 - 1",
}

def open_rgb(source):
    if isinstance(source, Image.Image):
        return ImageOps.exif_transpose(source).convert("RGB")
    if isinstance(source, (bytes, bytearray)):
        source = io.BytesIO(source)
    elif hasattr(source, "read"):
        source.seek(0)
    with Image.open(source) as image:
        return ImageOps.exif_transpose(image).convert("RGB")

def prepare_image(source):
    """Exactly the same RGB conversion and resize for training and inference."""
    return np.asarray(open_rgb(source).resize(IMAGE_SIZE, Image.Resampling.BILINEAR),
                      dtype=np.float32)

def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")

def collect_unique(data_root):
    """Deduplicate original bytes AND decoded RGB pixels BEFORE splitting."""
    root = Path(data_root)
    rows, duplicates, seen_bytes, seen_pixels = [], [], {}, {}
    for label, folder in enumerate(SOURCE_FOLDERS):
        directory = root / folder
        if not directory.is_dir():
            raise FileNotFoundError(f"Missing original PlantVillage folder: {directory}")
        paths = sorted(p for p in directory.rglob("*")
                       if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        if not paths:
            raise ValueError(f"No images in {directory}")
        for path in paths:
            image = open_rgb(path)  # Corrupt images fail loudly, never silently skipped.
            byte_hash = sha256_file(path)
            pixel_hash = hashlib.sha256(
                str(image.size).encode("ascii") + b"RGB" + image.tobytes()).hexdigest()
            row = {"path": path.relative_to(root).as_posix(), "label": label,
                   "class_name": CLASS_NAMES[label], "sha256": byte_hash,
                   "pixel_sha256": pixel_hash}
            original = seen_bytes.get(byte_hash) or seen_pixels.get(pixel_hash)
            if original:
                if original["label"] != label:
                    raise ValueError(f"Conflicting duplicate labels: {original['path']} / {row['path']}")
                duplicates.append({"removed": row["path"], "kept": original["path"],
                                   "sha256": byte_hash, "pixel_sha256": pixel_hash})
            else:
                rows.append(row)
                seen_bytes[byte_hash] = row
                seen_pixels[pixel_hash] = row
    return rows, duplicates

def split_rows(rows, seed=SEED):
    """Reproducible stratified image-level 70/15/15 split (rounded per class)."""
    rng = np.random.default_rng(seed)
    splits = {"train": [], "validation": [], "test": []}
    for label in range(len(CLASS_NAMES)):
        subset = sorted((r for r in rows if r["label"] == label), key=lambda r: r["path"])
        if len(subset) < 7:
            raise ValueError(f"Too few unique images for {CLASS_NAMES[label]}")
        indices = rng.permutation(len(subset))
        n_test = max(1, round(len(subset) * 0.15))
        n_val = max(1, round(len(subset) * 0.15))
        groups = {"test": indices[:n_test], "validation": indices[n_test:n_test+n_val],
                  "train": indices[n_test+n_val:]}
        for name, ids in groups.items():
            splits[name].extend(subset[int(i)] for i in ids)
    for key in ("path", "sha256", "pixel_sha256"):
        sets = [set(row[key] for row in splits[name]) for name in splits]
        if any(sets[i] & sets[j] for i in range(3) for j in range(i + 1, 3)):
            raise ValueError(f"Split leakage detected: {key}")
    return splits
