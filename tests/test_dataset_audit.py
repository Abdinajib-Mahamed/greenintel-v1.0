"""Read-only auditor tests on temporary engineering fixtures, never field data."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from scripts.v1_2_audit_dataset import audit, map_class, write_reports


class DatasetAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'dataset'
        self.root.mkdir()
        guard = patch('socket.socket.connect', side_effect=AssertionError('No network allowed'))
        guard.start()
        self.addCleanup(guard.stop)

    def image(self, name, color='green', size=(80, 100)):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', size, color).save(path)
        return path

    def test_four_class_discovery_and_minor_variants(self):
        expected = {'Northern Corn Leaf Blight': 'Blight', 'Common_Rust': 'Common Rust',
                    'Grey-leaf-spot': 'Gray Leaf Spot', 'Healthy Leaves': 'Healthy'}
        for index, name in enumerate(expected):
            self.image(f'RAW_Image/{name}/a.png', color=(index, 10, 30))
        result = audit(self.root)
        self.assertEqual({row['original_dataset_class']: row['greenintel_class'] for row in result['class_summary']}, expected)
        self.assertTrue(all(row['status'] == 'CANDIDATE' and row['raw_image_count'] == 1 for row in result['class_summary']))

    def test_unrelated_disease_is_out_of_scope(self):
        self.image('RAW_Image/Southern Leaf Blight/a.png')
        row = audit(self.root)['class_summary'][0]
        self.assertEqual(row['status'], 'OUT_OF_SCOPE')
        self.assertEqual(row['greenintel_class'], '')
        self.assertIsNone(map_class('Blight'))
        self.assertIsNone(map_class('Common Smut'))

    def test_raw_augmented_converted_annotation_unknown_separate(self):
        for folder in ('RAW_Image', 'Augmented_Images', 'Converted raw Images', 'Annotation', 'unclear'):
            self.image(f'{folder}/Common Rust/a.png')
        result = audit(self.root)
        row = result['class_summary'][0]
        self.assertEqual([row[key] for key in ('raw_image_count', 'augmented_count', 'converted_count', 'annotation_image_count', 'unknown_image_count')], [1]*5)
        self.assertEqual(row['total_count'], 5)
        self.assertIn('Converted raw Images', result['likely_folders']['CONVERTED'])

    def test_corrupt_zero_and_dimensions(self):
        tiny = self.image('RAW_Image/Healthy Leaves/tiny.png', size=(12, 20))
        (tiny.parent / 'corrupt.jpg').write_bytes(b'not an image')
        (tiny.parent / 'zero.png').write_bytes(b'')
        result = audit(self.root)
        self.assertEqual(result['total_files'], 3)
        self.assertEqual(result['total_valid_images'], 1)
        self.assertEqual(result['class_summary'][0]['corrupt_count'], 2)
        self.assertEqual(result['dimension_distribution'], {'12x20': 1})
        self.assertEqual(result['color_modes'], {'RGB': 1})
        self.assertEqual(len(result['tiny_images']), 1)
        self.assertEqual(len(result['zero_byte_files']), 1)
        self.assertEqual(result['class_summary'][0]['status'], 'REVIEW_REQUIRED')

    def test_exact_and_cross_class_duplicates(self):
        original = self.image('RAW_Image/Healthy Leaves/a.png')
        other = self.root / 'RAW_Image/Common Rust/copy.png'
        other.parent.mkdir(parents=True)
        other.write_bytes(original.read_bytes())
        result = audit(self.root)
        self.assertEqual(result['exact_duplicate_count'], 1)
        self.assertEqual(result['duplicate_member_count'], 2)
        self.assertTrue(result['duplicate_groups'][0]['cross_class'])
        self.assertEqual(result['duplicate_groups'][0]['sha256'], hashlib.sha256(original.read_bytes()).hexdigest())

    def test_files_unchanged_and_reports_outside_dataset(self):
        self.image('RAW_Image/Common Rust/a.png')
        annotation = self.root / 'Annotation/labels.json'
        annotation.parent.mkdir()
        annotation.write_text('{}')
        def snapshot():
            return {str(p.relative_to(self.root)): (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob('*') if p.is_file()}
        before = snapshot()
        result = audit(self.root)
        output = self.root.parent / 'reports'
        paths = write_reports(result, output)
        self.assertEqual(len(paths), 4)
        self.assertEqual(json.loads(Path(paths[0]).read_text())['total_files'], 2)
        self.assertEqual(snapshot(), before)
        with self.assertRaises(ValueError):
            write_reports(result, self.root / 'reports')
        with self.assertRaises(ValueError):
            write_reports(result, output)
        self.assertFalse((self.root / 'reports').exists())

    def test_unknown_layout_not_assumed_raw(self):
        self.image('images/a.png')
        row = audit(self.root)['class_summary'][0]
        self.assertEqual(row['status'], 'REVIEW_REQUIRED')
        self.assertEqual(row['unknown_image_count'], 1)
        self.assertEqual(row['raw_image_count'], 0)

    def test_nested_conflicting_label_requires_review(self):
        self.image('RAW_Image/Healthy Leaves/Southern Leaf Blight/a.png')
        row = audit(self.root)['class_summary'][0]
        self.assertEqual(row['status'], 'REVIEW_REQUIRED')
        self.assertEqual(row['greenintel_class'], '')

    def test_optional_perceptual_hash_unavailable_is_safe(self):
        self.image('RAW_Image/Common Rust/a.png')
        with patch.dict('sys.modules', {'imagehash': None}):
            result = audit(self.root, perceptual=True)
        self.assertEqual(result['total_valid_images'], 1)
        self.assertEqual(result['near_duplicate_candidates'], {})


if __name__ == '__main__':
    unittest.main()
