"""Register local images without copying, moving, training or network access."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'docs/templates/v1_2_image_metadata.csv'
DEFAULT_METADATA = ROOT / 'data_v1_2/pilot/metadata/pilot_metadata.csv'
CLASSES = {
    'disease': ('Blight', 'Common Rust', 'Gray Leaf Spot', 'Healthy'),
    'maize_gate': ('Maize Leaf', 'Other Plant', 'Non-Plant'),
}
TARGETS = {'disease': dict(zip(CLASSES['disease'], (30, 15, 30, 25))),
           'maize_gate': dict.fromkeys(CLASSES['maize_gate'], 20)}
STATUSES = ('CONFIRMED', 'HIGH_CONFIDENCE', 'REVIEW_NEEDED', 'REJECTED')
REQUIRED = ('task', 'class', 'original_source', 'source_url_or_reference', 'license',
            'source_id', 'plant_id_or_group_id', 'global_split_group_id',
            'field_or_controlled', 'label_confidence')


def headers():
    with TEMPLATE.open(encoding='utf-8-sig', newline='') as stream:
        return next(csv.reader(stream))


def validation_errors(row):
    errors = [f'Missing {key}' for key in REQUIRED if not str(row.get(key, '') or '').strip()]
    task = row.get('task')
    if task not in CLASSES:
        errors.append('Unsupported task')
    elif row.get('class') not in CLASSES[task]:
        errors.append('Unsupported class (use exact internal class names)')
    if row.get('field_or_controlled') not in ('field', 'controlled', 'unknown'):
        errors.append('field_or_controlled must be field, controlled or unknown')
    status = row.get('label_confidence')
    if status not in STATUSES:
        errors.append('Unsupported label confidence')
    severity = row.get('severity', '')
    if task == 'disease':
        if severity not in ('early_mild', 'moderate', 'severe', 'none', 'unknown'):
            errors.append('Disease severity is required')
        if row.get('class') == 'Healthy' and severity != 'none':
            errors.append('Healthy severity must be none')
        if row.get('class') != 'Healthy' and severity == 'none':
            errors.append('Disease severity cannot be none; use unknown if unresolved')
    elif severity not in ('', 'not_applicable'):
        errors.append('Gate severity must be blank or not_applicable')
    if str(row.get('license', '')).lower() in ('unknown', 'pending', 'denied') and status not in ('REVIEW_NEEDED', 'REJECTED'):
        errors.append('Unresolved rights require REVIEW_NEEDED or REJECTED')
    return errors


def read_metadata(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != headers():
            raise ValueError('Metadata headers must exactly match the approved template')
        rows = list(reader)
        if any(None in row or any(value is None for value in row.values()) for row in rows):
            raise ValueError('Malformed CSV row')
        return rows


def register(image, values, metadata=DEFAULT_METADATA):
    errors = validation_errors(values)
    if errors:
        raise ValueError('; '.join(errors))
    image = Path(image).resolve(strict=True)
    if not image.is_file():
        raise ValueError('Input must be a local image file')
    data = image.read_bytes()
    from PIL import Image
    with Image.open(io.BytesIO(data)) as decoded:
        if decoded.format not in ('JPEG', 'PNG', 'WEBP', 'BMP', 'TIFF'):
            raise ValueError('Unsupported image format')
        decoded.verify()
    with Image.open(io.BytesIO(data)) as decoded:
        decoded.load()  # Detect truncated payloads, not just invalid headers.
    digest = hashlib.sha256(data).hexdigest()
    phash = ''
    method = 'sha256-original-bytes'
    try:
        import imagehash
    except ImportError:
        pass  # Optional only; no dependency installation or runtime download.
    else:
        from PIL import ImageOps
        with Image.open(io.BytesIO(data)) as decoded:
            phash = str(imagehash.phash(ImageOps.exif_transpose(decoded).convert('RGB')))
        method += ';imagehash-phash8-' + getattr(imagehash, '__version__', 'unknown')
    fields = headers()
    row = dict.fromkeys(fields, '')
    row.update({key: str(value) for key, value in values.items() if key in fields})
    row.update(image_id='sha256-' + digest, filename=str(image), file_sha256=digest,
               perceptual_hash=phash, hash_method_version=method, split='unassigned',
               expert_reviewed=values.get('expert_reviewed', 'unknown'), quality_status='review',
               ingested_at=datetime.now(timezone.utc).isoformat())
    metadata = Path(metadata).resolve()
    lock = metadata.with_suffix(metadata.suffix + '.lock')
    try:
        handle = lock.open('x')
    except FileExistsError as exc:
        raise ValueError('Metadata is locked by another intake; inspect stale locks before retrying') from exc
    temporary = None
    try:
        handle.close()
        rows = read_metadata(metadata)
        if any(existing['file_sha256'].lower() == digest for existing in rows):
            raise ValueError('Exact duplicate SHA-256 already registered; no row added (including cross-task duplicates)')
        # Atomic replacement avoids partial rows on interruption; lock serializes writers.
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                         dir=metadata.parent, delete=False) as stream:
            temporary = Path(stream.name)
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows + [row])
        os.replace(temporary, metadata)
        return row
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--metadata', type=Path, default=DEFAULT_METADATA)
    for option in ('task', 'class', 'source', 'source-reference', 'license', 'source-id',
                   'group-id', 'field-or-controlled', 'label-confidence'):
        parser.add_argument('--' + option, required=True)
    parser.add_argument('--severity', default='')
    parser.add_argument('--notes', default='')
    args = vars(parser.parse_args())
    image, metadata = args.pop('image'), args.pop('metadata')
    mapping = {'source': 'original_source', 'source_reference': 'source_url_or_reference',
               'group_id': 'plant_id_or_group_id'}
    values = {mapping.get(key, key): value.strip() for key, value in args.items()}
    values['global_split_group_id'] = values['plant_id_or_group_id']
    try:
        row = register(image, values, metadata)
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(2, f'Intake refused: {exc}\n')
    print(json.dumps({'image_id': row['image_id'], 'sha256': row['file_sha256'],
                      'status': row['label_confidence'], 'perceptual_hash': row['perceptual_hash'],
                      'message': 'Registered only; image untouched, no split eligibility implied.'}, indent=2))


if __name__ == '__main__':
    main()
