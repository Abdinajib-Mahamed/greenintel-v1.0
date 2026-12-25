"""Local synthetic fixtures and mocked networking only. No real collection."""
import csv
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from PIL import Image
from scripts import v1_2_collect_from_manifest as web
from scripts.v1_2_batch_local_intake import batch
from scripts.v1_2_collection_common import prepare
from scripts.v1_2_pilot_intake import headers, read_metadata
from scripts.v1_2_pilot_qc import report


def fixture(color='green'):
    stream = io.BytesIO()
    Image.new('RGB', (20, 30), color).save(stream, format='PNG')
    return stream.getvalue()


def manifest_row(**changes):
    row = dict(source_name='Engineering fixture', source_url='https://example.org/source',
               direct_image_url='https://example.org/leaf.png', task='disease',
               **{'class': 'Blight'}, license='test-only permission', permission_status='approved',
               terms_reviewed='yes', source_id='source-1', group_id='session-1',
               field_or_controlled='field', severity='unknown', label_confidence='HIGH_CONFIDENCE',
               expert_reviewed='false', country_or_region='unknown', notes='test fixture, not evidence')
    row.update(changes)
    return row


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'metadata').mkdir()
        self.metadata = self.root / 'metadata/pilot_metadata.csv'
        with self.metadata.open('w', newline='', encoding='utf-8') as stream:
            csv.writer(stream).writerow(headers())
        self.manifest = self.root / 'manifest.csv'
        # Network guards: unexpected real network attempts fail the test.
        self.guard = patch('socket.socket.connect', side_effect=AssertionError('No network in tests'))
        self.guard.start()
        self.addCleanup(self.guard.stop)

    def collect(self, rows, data=None):
        with self.manifest.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(manifest_row()))
            writer.writeheader()
            writer.writerows(rows)
        with patch.object(web, 'check_url'), patch.object(web, 'download', return_value=data if data is not None else fixture()) as fetch:
            result = web.collect(self.manifest, self.metadata)
        with Path(result['audit']).open(newline='', encoding='utf-8') as stream:
            events = list(csv.DictReader(stream))
        return result, events, fetch

    def test_valid_row_and_metadata_integrity(self):
        _, events, fetch = self.collect([manifest_row()])
        rows = read_metadata(self.metadata)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['source_url_or_reference'], 'https://example.org/source')
        self.assertEqual(row['expert_reviewed'], 'false')
        self.assertEqual(row['image_id'], 'sha256-' + hashlib.sha256(fixture()).hexdigest())
        self.assertEqual(row['label_confidence'], 'REVIEW_NEEDED')
        self.assertEqual(row['split'], 'unassigned')
        self.assertEqual(json.loads(row['notes'])['width'], 20)
        self.assertEqual(json.loads(row['notes'])['height'], 30)
        self.assertEqual(Path(row['filename']).read_bytes(), fixture())
        self.assertEqual(events[0]['outcome'], 'review_needed')
        fetch.assert_called_once()

    def test_missing_license_is_unknown_and_review_only(self):
        self.collect([manifest_row(license='')])
        row = read_metadata(self.metadata)[0]
        self.assertEqual(row['license'], 'unknown')
        self.assertEqual(row['label_confidence'], 'REVIEW_NEEDED')

    def test_missing_permission_or_terms_never_downloads(self):
        for overrides in ({'permission_status': ''}, {'terms_reviewed': ''}):
            result, events, fetch = self.collect([manifest_row(**overrides)])
            fetch.assert_not_called()
            self.assertEqual(events[0]['outcome'], 'blocked')
            self.assertIn('candidate-', Path(result['review_queue']).read_text())
        self.assertEqual(read_metadata(self.metadata), [])

    def test_missing_source_and_invalid_class_never_download(self):
        for overrides in ({'source_name': ''}, {'source_url': ''}, {'class': 'invented'}):
            _, events, fetch = self.collect([manifest_row(**overrides)])
            fetch.assert_not_called()
            self.assertEqual(events[0]['outcome'], 'blocked')
        self.assertEqual(read_metadata(self.metadata), [])

    def test_duplicate_no_second_file_or_row(self):
        _, events, _ = self.collect([manifest_row(), manifest_row(direct_image_url='https://example.org/copy.png')])
        self.assertEqual(events[1]['outcome'], 'duplicate')
        self.assertEqual(len(read_metadata(self.metadata)), 1)
        self.assertEqual(len(list((self.root / 'review_needed').iterdir())), 1)

    def test_corrupt_download_is_reported_not_registered(self):
        _, events, _ = self.collect([manifest_row()], b'not an image')
        self.assertEqual(events[0]['outcome'], 'corrupt')
        self.assertEqual(events[0]['downloaded'], 'true')
        self.assertEqual(read_metadata(self.metadata), [])

    def test_existing_file_never_overwritten(self):
        folder = self.root / 'review_needed'
        folder.mkdir()
        target = folder / (hashlib.sha256(fixture()).hexdigest() + '.png')
        target.write_bytes(b'protected existing file')
        _, events, _ = self.collect([manifest_row()])
        self.assertEqual(events[0]['outcome'], 'blocked')
        self.assertEqual(target.read_bytes(), b'protected existing file')
        self.assertEqual(read_metadata(self.metadata), [])

    def test_batch_stays_in_place_and_does_not_confirm(self):
        folder = self.root / 'photos'
        folder.mkdir()
        (folder / 'a.png').write_bytes(fixture())
        (folder / 'b.png').write_bytes(fixture('blue'))
        (folder / 'copy.png').write_bytes(fixture())
        result = batch(folder, manifest_row(label_confidence='CONFIRMED'), self.metadata)
        rows = read_metadata(self.metadata)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row['label_confidence'] == 'REVIEW_NEEDED' for row in rows))
        self.assertTrue(all(Path(row['filename']).parent == folder for row in rows))
        self.assertEqual((folder / 'a.png').read_bytes(), fixture())
        self.assertTrue(Path(result['review_queue']).exists())
        self.assertEqual(report(rows)['independent_group_counts_per_class']['disease/Blight'], 1)

    def test_qc_attempt_and_rights_counts(self):
        _, events, _ = self.collect([manifest_row(license=''), manifest_row()])
        result = report(read_metadata(self.metadata), events)
        self.assertEqual(result['collection_attempts']['total_downloaded'], 2)
        self.assertEqual(result['collection_attempts']['duplicates'], 1)
        self.assertEqual(result['accepted_after_human_review'], 0)
        self.assertEqual(result['license_permission_completeness']['incomplete'], 1)
        self.assertEqual(result['source_distribution'], {'source-1': 1})

    def test_denied_permission_refused(self):
        _, events, fetch = self.collect([manifest_row(permission_status='denied')])
        fetch.assert_not_called()
        self.assertEqual(events[0]['outcome'], 'rejected')

    def test_healthy_missing_severity_not_invented(self):
        with self.assertRaises(ValueError):
            prepare(manifest_row(**{'class': 'Healthy'}, severity=''))

    def test_private_and_search_urls_refused(self):
        for url in ('file:///a.jpg', 'https://google.com/a.jpg', 'https://user:pass@example.org/a.jpg'):
            with self.assertRaises(ValueError):
                web.check_url(url)
        with patch.object(web.socket, 'getaddrinfo', return_value=[(None, None, None, None, ('127.0.0.1', 443))]):
            with self.assertRaises(ValueError):
                web.check_url('https://example.org/a.jpg')

    def test_robots_denial_no_image_request(self):
        with patch.object(web, 'check_url', return_value=web.urlsplit('https://example.org/a.jpg')), \
             patch.object(web, 'fetch', return_value=(b'User-agent: *\nDisallow: /', 'text/plain')) as fetch:
            with self.assertRaises(ValueError):
                web.download('https://example.org/a.jpg')
            self.assertEqual(fetch.call_count, 1)

    def test_http_failure_and_redirect_refused(self):
        with patch.object(web, 'check_url'), patch.object(web, 'build_opener') as builder:
            builder.return_value.open.side_effect = HTTPError('https://example.org/a', 403, 'Forbidden', {}, None)
            with self.assertRaises(HTTPError):
                web.fetch('https://example.org/a')
        with self.assertRaises(ValueError):
            web.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://other.org/a')


if __name__ == '__main__':
    unittest.main()
