"""Shared local collection audit and review helpers; no model dependencies."""
import csv
import hashlib
import io
import json
from pathlib import Path
import uuid

if __package__:
    from .v1_2_pilot_intake import DEFAULT_METADATA, read_metadata, register, validation_errors
else:
    from v1_2_pilot_intake import DEFAULT_METADATA, read_metadata, register, validation_errors

EVENT_FIELDS = ('run_id', 'image_id', 'filename', 'proposed_class', 'source', 'source_reference',
                'direct_image_url', 'label_confidence', 'permission_status', 'license',
                'outcome', 'downloaded', 'width', 'height', 'reason')
MAX_BYTES = 20 * 1024 * 1024


class CorruptImage(ValueError):
    pass


def inspect_image(data):
    from PIL import Image
    try:
        if not data or len(data) > MAX_BYTES:
            raise ValueError('Empty image or exceeds 20 MiB limit')
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in ('JPEG', 'PNG', 'WEBP', 'BMP', 'TIFF'):
                raise ValueError('Unsupported image format')
            width, height = image.size
            if width * height > 40_000_000:
                raise ValueError('Image exceeds 40 megapixel limit')
            extension = {'JPEG': '.jpg', 'PNG': '.png', 'WEBP': '.webp', 'BMP': '.bmp', 'TIFF': '.tif'}[image.format]
            image.verify()
        with Image.open(io.BytesIO(data)) as image:
            image.load()
        return width, height, extension
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise CorruptImage(str(exc)) from exc


def prepare(row):
    """Never infer a disease or expert review. All automated intake awaits review."""
    for field in ('source_name', 'source_url', 'source_id', 'group_id', 'task', 'class'):
        if not row.get(field, '').strip():
            raise ValueError('Missing ' + field)
    permission = row.get('permission_status', '').strip().lower() or 'unknown'
    if permission not in ('approved', 'pending', 'unknown', 'denied'):
        raise ValueError('Unsupported permission_status')
    confidence = row.get('label_confidence', '').strip() or 'REVIEW_NEEDED'
    if confidence not in ('CONFIRMED', 'HIGH_CONFIDENCE', 'REVIEW_NEEDED', 'REJECTED'):
        raise ValueError('Unsupported label_confidence')
    expert = row.get('expert_reviewed', '').strip().lower() or 'unknown'
    if expert not in ('true', 'false', 'unknown'):
        raise ValueError('expert_reviewed must be true, false or unknown')
    severity = row.get('severity', '').strip()
    # Healthy must explicitly declare none under Phase 2A; never infer it.
    if not severity and row['task'] == 'disease' and row['class'] != 'Healthy':
        severity = 'unknown'
    reasons = ['Automated intake: human provenance, label and quality review pending']
    if permission != 'approved':
        reasons.append('Permission ' + permission)
    license_text = row.get('license', '').strip() or 'unknown'
    if license_text.lower() in ('unknown', 'pending', 'denied'):
        reasons.append('License unresolved')
    status = 'REJECTED' if permission == 'denied' or confidence == 'REJECTED' else 'REVIEW_NEEDED'
    values = dict(task=row['task'], **{'class': row['class']}, original_source=row['source_name'],
                  source_url_or_reference=row['source_url'], license=license_text,
                  consent_status=permission, source_id=row['source_id'],
                  plant_id_or_group_id=row['group_id'], global_split_group_id=row['group_id'],
                  field_or_controlled=row.get('field_or_controlled', '').strip() or 'unknown',
                  severity=severity, label_confidence=status, expert_reviewed=expert,
                  country_or_region=row.get('country_or_region', '').strip() or 'unknown',
                  candidate_labels=row['class'])
    errors = validation_errors(values)
    if errors:
        raise ValueError('; '.join(errors))
    values['notes'] = json.dumps({'collector_notes': row.get('notes', ''),
                                 'declared_label_confidence': confidence,
                                 'direct_image_url': row.get('direct_image_url', ''),
                                 'review_reason': '; '.join(reasons)}, ensure_ascii=False)
    return values, '; '.join(reasons)


def new_event(row):
    reference = row.get('direct_image_url') or row.get('source_url', '')
    return dict.fromkeys(EVENT_FIELDS, '') | dict(
        image_id='candidate-' + hashlib.sha256(reference.encode()).hexdigest(),
        proposed_class=row.get('class', ''), source=row.get('source_name', ''),
        source_reference=row.get('source_url', ''), direct_image_url=row.get('direct_image_url', ''),
        permission_status=row.get('permission_status', '') or 'unknown',
        license=row.get('license', '') or 'unknown', label_confidence='REVIEW_NEEDED', downloaded='false')


def ingest(path, values, metadata, event, data):
    width, height, _ = inspect_image(data)
    event.update(width=str(width), height=str(height), filename=str(Path(path).resolve()),
                 image_id='sha256-' + hashlib.sha256(data).hexdigest())
    notes = json.loads(values['notes'])
    notes.update(width=width, height=height)
    values = dict(values, notes=json.dumps(notes, ensure_ascii=False))
    result = register(path, values, metadata)
    event.update(image_id=result['image_id'], outcome='review_needed',
                 label_confidence=result['label_confidence'])
    if result['label_confidence'] == 'REJECTED':
        event['outcome'] = 'rejected'
    return result


def write_reports(events, metadata):
    """Immutable per-run reports: never overwrite images, metadata or older reports."""
    folder = Path(metadata).parent / 'collection_runs'
    folder.mkdir(exist_ok=True)
    run_id = uuid.uuid4().hex
    audit = folder / (run_id + '.csv')
    with audit.open('x', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=EVENT_FIELDS)
        writer.writeheader()
        writer.writerows(dict(event, run_id=run_id) for event in events)
    queue = folder / (run_id + '.review.csv')
    fields = ('image_id', 'filename', 'proposed_class', 'source', 'label_confidence', 'reason')
    with queue.open('x', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in read_metadata(metadata):
            if row['label_confidence'] == 'REVIEW_NEEDED':
                writer.writerow(dict(image_id=row['image_id'], filename=row['filename'],
                                     proposed_class=row['class'], source=row['original_source'],
                                     label_confidence=row['label_confidence'], reason=row['notes'] or 'Human review pending'))
        for event in events:
            if event['outcome'] == 'blocked':
                writer.writerow({key: event[key] for key in fields})
    return {'audit': str(audit), 'review_queue': str(queue), 'rows_processed': len(events)}
