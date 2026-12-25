"""Register an explicitly supplied folder in place; all new labels await review."""
import argparse
import hashlib
import json
from pathlib import Path

if __package__:
    from .v1_2_collection_common import (DEFAULT_METADATA, MAX_BYTES, CorruptImage,
        prepare, new_event, ingest, write_reports, read_metadata)
else:
    from v1_2_collection_common import (DEFAULT_METADATA, MAX_BYTES, CorruptImage,
        prepare, new_event, ingest, write_reports, read_metadata)


def batch(folder, shared, metadata=DEFAULT_METADATA):
    folder = Path(folder).resolve(strict=True)
    if not folder.is_dir():
        raise ValueError('Supply a local folder')
    values, reason = prepare(shared)
    known = {row['file_sha256'].lower() for row in read_metadata(metadata)}
    events = []
    for image in sorted(folder.iterdir()):
        if not image.is_file() or image.is_symlink():
            continue
        event = new_event(dict(shared, direct_image_url=''))
        event.update(filename=str(image), reason=reason)
        events.append(event)
        try:
            if image.stat().st_size > MAX_BYTES:
                raise CorruptImage('Image exceeds 20 MiB limit')
            data = image.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            event['image_id'] = 'sha256-' + digest
            if digest in known:
                event.update(outcome='duplicate', reason='Exact SHA-256 already registered; no row added')
                continue
            ingest(image, values, metadata, event, data)
            known.add(digest)
        except CorruptImage as exc:
            event.update(outcome='corrupt', label_confidence='REJECTED', reason=str(exc))
        except (ValueError, OSError) as exc:
            event.update(outcome='blocked', reason=str(exc))
    return write_reports(events, metadata)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--metadata', type=Path, default=DEFAULT_METADATA)
    for option in ('source-name', 'source-url', 'source-id', 'group-id', 'permission-status', 'task', 'class'):
        parser.add_argument('--' + option, required=True)
    parser.add_argument('--license', default='unknown')
    parser.add_argument('--field-or-controlled', default='unknown')
    parser.add_argument('--severity', default='')
    parser.add_argument('--label-confidence', default='REVIEW_NEEDED')
    parser.add_argument('--expert-reviewed', default='unknown')
    parser.add_argument('--country-or-region', default='unknown')
    parser.add_argument('--notes', default='')
    args = vars(parser.parse_args())
    folder, metadata = args.pop('folder'), args.pop('metadata')
    try:
        print(json.dumps(batch(folder, args, metadata), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f'Batch stopped: {exc}\n')


if __name__ == '__main__':
    main()
