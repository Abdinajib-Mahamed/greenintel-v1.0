"""Small temporary engineering images only; no models, TTS or pilot data added."""
import csv
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from scripts.v1_2_pilot_intake import CLASSES, headers, register, read_metadata, validation_errors
from scripts.v1_2_pilot_qc import report


def values(**changes):
    result = dict(task='disease', **{'class': 'Blight'}, original_source='test fixture',
                  source_url_or_reference='test reference', license='test permission',
                  source_id='fixture-source', plant_id_or_group_id='plant-1',
                  global_split_group_id='plant-1', field_or_controlled='field',
                  severity='early_mild', label_confidence='REVIEW_NEEDED')
    result.update(changes)
    return result


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.image = self.root / 'engineering.png'
        Image.new('RGB', (16, 16), 'green').save(self.image)
        self.metadata = self.root / 'metadata.csv'
        with self.metadata.open('w', newline='', encoding='utf-8') as stream:
            csv.writer(stream).writerow(headers())

    def test_all_valid_classes(self):
        for task, labels in CLASSES.items():
            for label in labels:
                severity = 'not_applicable' if task == 'maize_gate' else ('none' if label == 'Healthy' else 'moderate')
                self.assertEqual(validation_errors(values(task=task, **{'class': label}, severity=severity)), [])

    def test_invalid_classes_are_refused_without_writing(self):
        original = self.metadata.read_bytes()
        for label in ('Northern Leaf Blight', 'blight', 'Unknown', 'Other Plant'):
            with self.assertRaises(ValueError):
                register(self.image, values(**{'class': label}), self.metadata)
        self.assertEqual(self.metadata.read_bytes(), original)

    def test_exact_duplicate_even_renamed_is_refused(self):
        original = self.image.read_bytes()
        row = register(self.image, values(), self.metadata)
        duplicate = self.root / 'renamed.png'
        duplicate.write_bytes(original)
        with self.assertRaisesRegex(ValueError, 'Exact duplicate'):
            register(duplicate, values(), self.metadata)
        self.assertEqual(len(read_metadata(self.metadata)), 1)
        self.assertEqual(self.image.read_bytes(), original)
        self.assertEqual(row['filename'], str(self.image.resolve()))
        self.assertFalse(self.metadata.with_suffix('.csv.lock').exists())

    def test_missing_and_invalid_metadata(self):
        for field in ('class', 'original_source', 'source_url_or_reference', 'license',
                      'source_id', 'plant_id_or_group_id', 'global_split_group_id',
                      'field_or_controlled', 'label_confidence', 'severity'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                register(self.image, values(**{field: ''}), self.metadata)
        self.assertTrue(validation_errors(values(license='unknown', label_confidence='CONFIRMED')))
        self.assertTrue(validation_errors(values(label_confidence='guessed')))
        self.assertTrue(validation_errors(values(**{'class': 'Healthy'}, severity='severe')))
        self.assertEqual(read_metadata(self.metadata), [])

    def test_review_needed_never_becomes_healthy_or_split_ready(self):
        row = register(self.image, values(), self.metadata)
        self.assertEqual(row['class'], 'Blight')
        self.assertEqual(row['label_confidence'], 'REVIEW_NEEDED')
        self.assertEqual(row['split'], 'unassigned')
        qc = report(read_metadata(self.metadata))
        self.assertEqual(qc['review_needed_count'], 1)
        self.assertEqual(qc['registered_images_per_class']['disease']['Healthy'], 0)
        self.assertEqual(qc['confirmed_or_high_confidence_group_counts']['disease/Blight'], 0)

    def test_corrupt_image_and_wrong_header_leave_metadata_untouched(self):
        original = self.metadata.read_bytes()
        self.image.write_bytes(b'not an image')
        with self.assertRaises(OSError):
            register(self.image, values(), self.metadata)
        self.assertEqual(self.metadata.read_bytes(), original)
        self.metadata.write_text('wrong,headers\n')
        with self.assertRaises(ValueError):
            read_metadata(self.metadata)

    def test_qc_counts_groups_duplicates_status_severity_and_missing(self):
        base = register(self.image, values(label_confidence='CONFIRMED'), self.metadata)
        second = dict(base, image_id='second', label_confidence='REVIEW_NEEDED')
        third = dict(base, image_id='third', **{'class': 'Healthy'}, severity='none',
                     label_confidence='REJECTED', field_or_controlled='controlled', original_source='')
        result = report([base, second, third])
        self.assertEqual(result['total_rows'], 3)
        self.assertEqual(result['registered_images_per_class']['disease']['Blight'], 2)
        self.assertEqual(result['independent_group_counts_per_class']['disease/Blight'], 1)
        self.assertEqual(result['confirmed_or_high_confidence_group_counts']['disease/Blight'], 1)
        self.assertEqual(result['review_needed_count'], 1)
        self.assertEqual(result['rejected_count'], 1)
        self.assertEqual(result['field_vs_controlled'], {'field': 2, 'controlled': 1})
        self.assertEqual(result['disease_severity_distribution']['Blight/early_mild'], 2)
        self.assertEqual(result['duplicate_sha256'][base['file_sha256']], [2, 3, 4])
        self.assertEqual(result['group_ids_across_classes']['plant-1'], ['disease/Blight', 'disease/Healthy'])
        self.assertEqual(result['missing_metadata'][0]['fields'], ['original_source'])

    def test_empty_qc_has_zero_class_counts(self):
        result = report(read_metadata(self.metadata))
        self.assertEqual(result['total_rows'], 0)
        self.assertTrue(all(count == 0 for task in result['registered_images_per_class'].values() for count in task.values()))


if __name__ == '__main__':
    unittest.main()
