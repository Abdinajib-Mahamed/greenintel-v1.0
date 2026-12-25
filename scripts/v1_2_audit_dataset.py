"""Read-only local dataset inventory. No network, inference or image alteration."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PROVENANCE = {
    'source_name': 'Bangladesh Open-Source Multi-Format Maize Leaf Dataset',
    'doi': '10.17632/sb4wwjs8bz.1', 'license': 'CC BY 4.0',
    'country': 'Bangladesh', 'field_or_controlled': 'field',
    'basis': 'User-supplied dataset-level provenance; not independently verified or per-image metadata',
}
KINDS = ('RAW', 'AUGMENTED', 'CONVERTED', 'ANNOTATIONS', 'UNKNOWN')
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp', '.gif'}
ANNOTATION_EXTENSIONS = {'.xml', '.json', '.csv', '.txt', '.yaml', '.yml'}
GENERIC = {'images', 'image', 'train', 'val', 'test', 'dataset', 'data'}


def normalize(value):
    return re.sub(r'[^a-z0-9]', '', value.lower())


def folder_kind(name):
    key = normalize(name)
    aliases = {
        'RAW': {'raw', 'rawimage', 'rawimages', 'originalimages'},
        'AUGMENTED': {'augmented', 'augmentedimage', 'augmentedimages'},
        'CONVERTED': {'converted', 'convertedimage', 'convertedimages', 'convertedrawimages', 'convertedrawimage'},
        'ANNOTATIONS': {'annotation', 'annotations', 'labels'},
    }
    return next((kind for kind, names in aliases.items() if key in names), 'UNKNOWN')


def map_class(name):
    # Deliberately no fuzzy matching or generic "Blight"/"Rust" aliases.
    return {
        'northerncornleafblight': 'Blight', 'northernleafblight': 'Blight',
        'commonrust': 'Common Rust', 'grayleafspot': 'Gray Leaf Spot',
        'greyleafspot': 'Gray Leaf Spot', 'healthyleaves': 'Healthy',
        'healthyleaf': 'Healthy', 'healthy': 'Healthy',
    }.get(normalize(name))


def classify(relative, root_name):
    parents = (root_name, *relative.parts[:-1])
    kinds = [folder_kind(name) for name in parents]
    kind = next((value for value in reversed(kinds) if value != 'UNKNOWN'), 'UNKNOWN')
    # A known enclosing class plus another different known class is ambiguous.
    mapped = [(name, map_class(name)) for name in parents if map_class(name)]
    if len({value for _, value in mapped}) > 1:
        return kind, '(ambiguous class path)', None
    if mapped:
        name, label = mapped[-1]
        last_class_index = max(index for index, part in enumerate(parents) if map_class(part))
        if any(folder_kind(part) == 'UNKNOWN' and normalize(part) not in GENERIC
               for part in parents[last_class_index + 1:]):
            return kind, '(ambiguous class path)', None
        return kind, name, label
    # Infer a folder label only from direct class-like location, not disease content.
    for name in reversed(parents):
        if folder_kind(name) == 'UNKNOWN' and normalize(name) not in GENERIC and name != root_name:
            return kind, name, None
    return kind, '(unresolved class)', None


def is_link(path):
    return path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction())


def audit(dataset_root, perceptual=False):
    from PIL import Image, UnidentifiedImageError
    root = Path(dataset_root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Dataset root must be a local directory')
    imagehash = None
    if perceptual:
        try:
            import imagehash
        except ImportError:
            pass
    records, folders, issues, skipped = [], [], [], []
    hashes, phashes = defaultdict(list), defaultdict(list)
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            children = sorted(directory.iterdir())
        except OSError as exc:
            issues.append({'path': str(directory.relative_to(root)), 'error': str(exc)})
            continue
        for path in children:
            relative = path.relative_to(root)
            if is_link(path):
                skipped.append(relative.as_posix())
                continue
            if path.is_dir():
                folders.append({'path': relative.as_posix(), 'name': path.name,
                                'likely_type': folder_kind(path.name)})
                pending.append(path)
                continue
            if not path.is_file():
                skipped.append(relative.as_posix())
                continue
            kind, original, label = classify(relative, root.name)
            row = dict(path=relative.as_posix(), extension=path.suffix.lower(), category=kind,
                       original_class=original, greenintel_class=label, valid_image=False,
                       sha256='', width=None, height=None, color_mode='', channels=None,
                       corrupt=False, zero_byte=False, tiny=False, error='', perceptual_hash='')
            try:
                before = path.stat()
                row['zero_byte'] = before.st_size == 0
                digest = hashlib.sha256()
                with path.open('rb') as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                        digest.update(chunk)
                row['sha256'] = digest.hexdigest()
                try:
                    with Image.open(path) as image:
                        image.verify()
                    with Image.open(path) as image:
                        image.load()
                        row.update(valid_image=True, width=image.width, height=image.height,
                                   color_mode=image.mode, channels=len(image.getbands()),
                                   tiny=min(image.size) < 64)
                        if imagehash:
                            row['perceptual_hash'] = str(imagehash.phash(image.convert('RGB')))
                except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
                    if path.suffix.lower() in IMAGE_EXTENSIONS or not isinstance(exc, UnidentifiedImageError):
                        row.update(corrupt=True, error=str(exc))
                after = path.stat()
                if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    row.update(valid_image=False, sha256='', error='File changed during audit; retry after download completes')
                if not row['valid_image'] and path.suffix.lower() in ANNOTATION_EXTENSIONS:
                    row['category'] = 'ANNOTATIONS'
                if row['sha256']:
                    hashes[row['sha256']].append(row)
                if row['perceptual_hash'] and row['valid_image']:
                    phashes[row['perceptual_hash']].append(row['path'])
            except OSError as exc:
                row['error'] = str(exc)
            records.append(row)
    duplicate_groups = []
    duplicate_members = set()
    for digest, members in hashes.items():
        if len(members) > 1:
            paths = [row['path'] for row in members]
            duplicate_members.update(paths)
            classes = sorted({row['original_class'] for row in members})
            duplicate_groups.append({'sha256': digest, 'paths': paths, 'count': len(paths),
                                     'original_classes': classes, 'cross_class': len(classes) > 1})
    by_class = defaultdict(list)
    for row in records:
        if row['valid_image'] or row['extension'] in IMAGE_EXTENSIONS:
            by_class[(row['original_class'], row['greenintel_class'])].append(row)
    summary = []
    for (original, label), members in sorted(by_class.items(), key=lambda item: item[0][0]):
        counts = {kind: sum(row['valid_image'] and row['category'] == kind for row in members) for kind in KINDS}
        corrupt = sum(row['corrupt'] for row in members)
        duplicates = sum(row['path'] in duplicate_members for row in members)
        status = 'CANDIDATE' if label and counts['RAW'] else 'REVIEW_REQUIRED'
        if label is None and not original.startswith('('):
            status = 'OUT_OF_SCOPE'
        elif label and any(row['corrupt'] or row['tiny'] or row['error'] or row['path'] in duplicate_members for row in members):
            status = 'REVIEW_REQUIRED'
        summary.append(dict(original_dataset_class=original, greenintel_class=label or '',
                            raw_image_count=counts['RAW'], augmented_count=counts['AUGMENTED'],
                            converted_count=counts['CONVERTED'], annotation_image_count=counts['ANNOTATIONS'],
                            unknown_image_count=counts['UNKNOWN'], total_count=sum(counts.values()),
                            duplicate_count=duplicates, corrupt_count=corrupt, status=status))
    images = [row for row in records if row['valid_image']]
    resolutions = Counter(f"{row['width']}x{row['height']}" for row in images)
    return dict(dataset_root=str(root), dataset_root_likely_type=folder_kind(root.name),
                provenance=PROVENANCE, folders=folders,
                top_level_folders=[row['path'] for row in folders if '/' not in row['path']],
                likely_folders={kind: [row['path'] for row in folders if row['likely_type'] == kind] for kind in KINDS},
                total_files=len(records), total_valid_images=len(images),
                category_file_counts=dict(Counter(row['category'] for row in records)),
                extension_counts=dict(Counter(row['extension'] for row in records)),
                dimension_distribution=dict(resolutions), common_resolutions=resolutions.most_common(10),
                color_modes=dict(Counter(row['color_mode'] for row in images)),
                zero_byte_files=[row['path'] for row in records if row['zero_byte']],
                tiny_images=[row['path'] for row in images if row['tiny']],
                annotation_files=[row['path'] for row in records if row['category'] == 'ANNOTATIONS'],
                class_summary=summary, duplicate_groups=duplicate_groups,
                exact_duplicate_count=sum(group['count'] - 1 for group in duplicate_groups),
                duplicate_member_count=len(duplicate_members),
                near_duplicate_candidates={key: paths for key, paths in phashes.items() if len(paths) > 1},
                perceptual_hash_status='enabled: equal pHash candidates only' if imagehash else 'not requested or imagehash unavailable',
                files=records, traversal_errors=issues, skipped_links_or_special_files=skipped,
                limitations=['Folder categories and labels are naming evidence, not verified diagnoses.',
                             'Only mapped RAW images form an initial candidate pool; none are training-ready.',
                             'Duplicate count is redundant files beyond one per hash; class duplicate counts include all participating files.',
                             'Augmented/converted copies and RAW image counts do not establish independent subject counts.',
                             'TXT/JSON/XML/CSV/YAML files are annotation candidates, not verified annotation content.',
                             'Tiny means either dimension below 64 pixels; no images resized or removed.',
                             'Same pHash only flags review candidates; crops and other near duplicates can be missed.',
                             'Audit after downloads/extraction finish; concurrent changes can make results incomplete.'])


def write_reports(result, output):
    output = Path(output).resolve()
    root = Path(result['dataset_root']).resolve()
    if output == root or root in output.parents:
        raise ValueError('Report directory must be outside the dataset root')
    names = ('bangladesh_dataset_audit.json', 'bangladesh_class_summary.csv',
             'bangladesh_duplicates.csv', 'bangladesh_corrupt_files.csv')
    if any((output / name).exists() for name in names):
        raise ValueError('Reports already exist; choose a new output directory (no overwrite)')
    output.mkdir(parents=True, exist_ok=True)
    with (output / names[0]).open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
    tables = [
        (names[1], ('original_dataset_class', 'greenintel_class', 'raw_image_count', 'augmented_count',
                    'converted_count', 'annotation_image_count', 'unknown_image_count', 'total_count',
                    'duplicate_count', 'corrupt_count', 'status'), result['class_summary']),
        (names[2], ('sha256', 'path', 'cross_class'),
         [dict(sha256=g['sha256'], path=p, cross_class=g['cross_class']) for g in result['duplicate_groups'] for p in g['paths']]),
        (names[3], ('path', 'zero_byte', 'corrupt', 'error'),
         [{key: row[key] for key in ('path', 'zero_byte', 'corrupt', 'error')}
          for row in result['files'] if row['corrupt'] or row['zero_byte'] or row['error']]),
    ]
    for name, fields, rows in tables:
        with (output / name).open('x', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    return [str(output / name) for name in names]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dataset_root', type=Path)
    parser.add_argument('--write-reports', action='store_true')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'data_v1_2/audits')
    parser.add_argument('--perceptual-hash', action='store_true')
    args = parser.parse_args()
    try:
        result = audit(args.dataset_root, args.perceptual_hash)
        if args.write_reports:
            print(json.dumps({'reports': write_reports(result, args.output_dir)}, indent=2))
        print(json.dumps({key: value for key, value in result.items() if key != 'files'}, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f'Audit failed: {exc}\n')


if __name__ == '__main__':
    main()
