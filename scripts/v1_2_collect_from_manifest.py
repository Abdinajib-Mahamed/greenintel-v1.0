"""Opt-in direct-URL collector. No crawling, authenticated requests or redirects."""
import argparse
import csv
import hashlib
import ipaddress
import json
from pathlib import Path
import socket
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser
import time

if __package__:
    from .v1_2_collection_common import (DEFAULT_METADATA, MAX_BYTES, CorruptImage,
        inspect_image, prepare, new_event, ingest, write_reports, read_metadata)
else:
    from v1_2_collection_common import (DEFAULT_METADATA, MAX_BYTES, CorruptImage,
        inspect_image, prepare, new_event, ingest, write_reports, read_metadata)

AGENT = 'GreenIntelPilotCollector/1.0'
DENIED_HOSTS = ('google.com', 'googleusercontent.com', 'gstatic.com', 'bing.com',
                'facebook.com', 'fbcdn.net', 'instagram.com', 'twitter.com', 'x.com',
                'tiktok.com', 'pinterest.com', 'reddit.com')


def check_url(url):
    parsed = urlsplit(url)
    host = (parsed.hostname or '').lower()
    if parsed.scheme != 'https' or not host or parsed.username or parsed.password or parsed.fragment:
        raise ValueError('Only explicit public HTTPS URLs without credentials/fragments are allowed')
    if parsed.port not in (None, 443):
        raise ValueError('Only standard HTTPS port allowed')
    if any(host == domain or host.endswith('.' + domain) for domain in DENIED_HOSTS) or any(part in ('google', 'bing') for part in host.split('.')):
        raise ValueError('Search/social-media sources are not supported')
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(item[4][0]).is_global for item in addresses):
        raise ValueError('Private, local or non-public network target refused')
    return parsed


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect refused: supply and approve the final direct URL')


def fetch(url, limit=MAX_BYTES):
    check_url(url)
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(Request(url, headers={'User-Agent': AGENT}), timeout=20) as response:
        if response.status != 200:
            raise ValueError('HTTP success 200 required')
        if response.headers.get('Content-Length') and int(response.headers['Content-Length']) > limit:
            raise ValueError('Response exceeds size limit')
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError('Response exceeds size limit')
        return data, response.headers.get_content_type()


def download(url):
    parsed = check_url(url)
    robots_url = f'https://{parsed.netloc}/robots.txt'
    try:
        raw, content_type = fetch(robots_url, 512 * 1024)
        if content_type != 'text/plain':
            raise ValueError('Unrecognized robots response; manual review required')
    except HTTPError as exc:
        if exc.code != 404:
            raise ValueError('Robots policy unavailable/denied; manual review required') from exc
        raw = b''  # Explicitly missing robots; manifest permission and terms still required.
    robot = RobotFileParser()
    robot.parse(raw.decode('utf-8', errors='replace').splitlines())
    if raw and not robot.can_fetch(AGENT, url):
        raise ValueError('Robots disallows this URL')
    delay = robot.crawl_delay(AGENT) or 1
    rate = robot.request_rate(AGENT)
    if rate:
        delay = max(delay, rate.seconds / rate.requests)
    if delay > 30:
        raise ValueError('Site requests a long crawl interval; use a separately approved export')
    time.sleep(max(1, delay))
    data, content_type = fetch(url)
    if not content_type.startswith('image/'):
        raise ValueError('Expected image Content-Type')
    return data


def collect(manifest, metadata=DEFAULT_METADATA, downloader=None):
    downloader = downloader or download
    metadata = Path(metadata)
    known = {row['file_sha256'].lower() for row in read_metadata(metadata)}
    with Path(manifest).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        template = Path(__file__).resolve().parents[1] / 'docs/templates/v1_2_collection_manifest.csv'
        with template.open(encoding='utf-8', newline='') as schema:
            required = next(csv.reader(schema))
        if not reader.fieldnames or not set(required) <= set(reader.fieldnames):
            raise ValueError('Manifest missing required column headers')
        rows = list(reader)
    events = []
    for raw in rows:
        if None in raw or any(value is None for value in raw.values()):
            raise ValueError('Malformed manifest row')
        row = {key: value.strip() for key, value in raw.items()}
        event = new_event(row)
        events.append(event)
        try:
            values, reason = prepare(row)
            event['reason'] = reason
            if values['label_confidence'] == 'REJECTED':
                event.update(outcome='rejected', label_confidence='REJECTED')
                continue
            if row.get('permission_status', '').lower() != 'approved' or row.get('terms_reviewed', '').lower() != 'yes':
                event.update(outcome='blocked', reason=reason + '; download permission/terms not approved')
                continue
            if not row.get('direct_image_url'):
                raise ValueError('Missing explicit direct_image_url')
            # Reference hosts must also be explicit permitted public sources, not search pages.
            check_url(row['source_url'])
            check_url(row['direct_image_url'])
            data = downloader(row['direct_image_url'])
            event['downloaded'] = 'true'
            width, height, extension = inspect_image(data)
            digest = hashlib.sha256(data).hexdigest()
            event.update(image_id='sha256-' + digest, width=str(width), height=str(height))
            if digest in known:
                event.update(outcome='duplicate', reason='Exact SHA-256 already registered; no image/metadata added')
                continue
            folder = metadata.parent.parent / 'review_needed'
            folder.mkdir(exist_ok=True)
            target = folder / (digest + extension)
            # Exclusive creation: existing files (including orphaned prior downloads) never overwritten.
            with target.open('xb') as stream:
                stream.write(data)
            event['filename'] = str(target.resolve())
            ingest(target, values, metadata, event, data)
            known.add(digest)
        except CorruptImage as exc:
            event.update(outcome='corrupt', label_confidence='REJECTED', reason=str(exc))
        except (ValueError, OSError) as exc:
            event.update(outcome='blocked', reason=str(exc))
    return write_reports(events, metadata)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--metadata', type=Path, default=DEFAULT_METADATA)
    parser.add_argument('--download-approved', action='store_true', required=True,
                        help='Explicitly authorize downloads from approved manifest rows')
    args = parser.parse_args()
    try:
        print(json.dumps(collect(args.manifest, args.metadata), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f'Collection stopped: {exc}\n')


if __name__ == '__main__':
    main()
