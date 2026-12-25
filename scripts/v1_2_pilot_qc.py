"""Read-only pilot metadata QC. Counts registrations, not validated diagnoses."""
import argparse
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path

if __package__:
    from .v1_2_pilot_intake import CLASSES, TARGETS, DEFAULT_METADATA, REQUIRED, read_metadata, validation_errors
else:
    from v1_2_pilot_intake import CLASSES, TARGETS, DEFAULT_METADATA, REQUIRED, read_metadata, validation_errors


def report(rows, events=()):
    counts = {task: dict.fromkeys(classes, 0) for task, classes in CLASSES.items()}
    groups = defaultdict(set)
    reviewed_groups = defaultdict(set)
    hashes, group_classes = defaultdict(list), defaultdict(set)
    missing, invalid = [], []
    statuses, domains, severity = Counter(), Counter(), Counter()
    for number, row in enumerate(rows, 2):
        task, label = row.get('task', ''), row.get('class', '')
        key = f'{task}/{label}'
        status = row.get('label_confidence', '')
        statuses[status] += 1
        domains[row.get('field_or_controlled', '')] += 1
        errors = validation_errors(row)
        if errors:
            invalid.append({'csv_line': number, 'errors': errors})
        required = (*REQUIRED, 'image_id', 'filename', 'file_sha256')
        if task == 'disease':
            required += ('severity',)
            severity[f'{label}/{row.get("severity", "")}'] += 1
        absent = [field for field in required if not row.get(field, '').strip()]
        if absent:
            missing.append({'csv_line': number, 'fields': absent})
        group = row.get('global_split_group_id', '').strip()
        if task in CLASSES and label in CLASSES[task]:
            counts[task][label] += 1
            if group:
                groups[key].add(group)
                if not errors and not absent and status in ('CONFIRMED', 'HIGH_CONFIDENCE'):
                    reviewed_groups[key].add(group)
        if group:
            group_classes[group].add(key)
        digest = row.get('file_sha256', '').strip().lower()
        if digest:
            hashes[digest].append(number)
    keys = [f'{task}/{label}' for task, classes in CLASSES.items() for label in classes]
    outcomes = Counter(event.get('outcome', '') for event in events)
    complete_rights = lambda row: (row.get('license', '').strip().lower() not in ('', 'unknown', 'pending', 'denied')
                                   and row.get('consent_status') == 'approved')
    return {'registered_images_per_class': counts,
            'source_distribution': dict(Counter(row.get('source_id', '') for row in rows)),
            'license_permission_completeness': {'complete': sum(complete_rights(row) for row in rows),
                                                'incomplete': sum(not complete_rights(row) for row in rows)},
            'accepted_after_human_review': sum(complete_rights(row) and row.get('quality_status') == 'acceptable'
                                               and row.get('label_confidence') in ('CONFIRMED', 'HIGH_CONFIDENCE')
                                               and not validation_errors(row) for row in rows),
            'collection_attempts': {'total': len(events),
                                    'total_downloaded': sum(event.get('downloaded') == 'true' for event in events),
                                    'duplicates': outcomes['duplicate'], 'corrupt_images': outcomes['corrupt'],
                                    'review_needed': outcomes['review_needed'] + outcomes['blocked'],
                                    'rejected': outcomes['rejected'] + outcomes['corrupt']},
            'independent_group_counts_per_class': {key: len(groups[key]) for key in keys},
            'confirmed_or_high_confidence_group_counts': {key: len(reviewed_groups[key]) for key in keys},
            'pilot_targets': TARGETS, 'total_rows': len(rows),
            'missing_metadata': missing, 'invalid_metadata': invalid,
            'duplicate_sha256': {h: lines for h, lines in hashes.items() if len(lines) > 1},
            'group_ids_across_classes': {g: sorted(labels) for g, labels in group_classes.items() if len(labels) > 1},
            'review_needed_count': statuses['REVIEW_NEEDED'], 'rejected_count': statuses['REJECTED'],
            'field_vs_controlled': dict(domains), 'disease_severity_distribution': dict(severity),
            'limitations': 'Group counts use supplied global IDs, not verified biological independence. '
                          'Cross-class groups require review, not automatic relabeling. '
                          'Pending/rejected rows do not count toward reviewed targets. '
                          'No classifier, source-rights validation or near-duplicate search is run.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metadata', type=Path, default=DEFAULT_METADATA)
    args = parser.parse_args()
    try:
        events = []
        for path in (args.metadata.parent / 'collection_runs').glob('*.csv'):
            if not path.name.endswith('.review.csv'):
                with path.open(encoding='utf-8', newline='') as stream:
                    events.extend(csv.DictReader(stream))
        result = report(read_metadata(args.metadata), events)
    except (ValueError, OSError) as exc:
        parser.exit(2, f'QC failed: {exc}\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
