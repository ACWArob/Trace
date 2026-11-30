"""Fill the public album catalog with widely known albums from MusicBrainz, covers included.

First the most-listened release groups of all time on ListenBrainz (MusicBrainz's
open listening statistics; only those with Cover Art Archive art), then the best
tagged albums for international and regional styles, each front cover confirmed with
the Cover Art Archive. Only studio albums are kept (primary type Album with no
secondary type such as Compilation, Live, Soundtrack or Remix), in the shape live
album searches use. Saved through CatalogStore; no account or library table is touched.

    TRACE_DATABASE_URL=... python3 scripts/seed_albums.py [--top 2500] [--pages 1] [--limit 0] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from urllib.parse import quote, urlencode, urlparse
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_catalog import _identity, _musicbrainz_items  # noqa: E402
from seed_anime import http_fetch as _http_fetch  # noqa: E402

TAGS = [
    'jazz', 'classical', 'blues', 'folk', 'country', 'gospel', 'reggae', 'dub', 'ska',
    'latin', 'salsa', 'bossa nova', 'mpb', 'samba', 'tango', 'cumbia', 'reggaeton', 'flamenco', 'fado',
    'chanson', 'french pop', 'italo pop', 'schlager', 'afrobeat', 'afrobeats', 'highlife', 'soukous', 'mbalax',
    'desert blues', 'raï', 'chaabi', 'gnawa', 'arabic', 'khaleeji', 'turkish pop', 'anatolian rock', 'persian',
    'qawwali', 'indian classical', 'j-pop', 'j-rock', 'city pop', 'k-pop', 'mandopop', 'cantopop',
    'thai pop', 'opm', 'dangdut', 'russian rock', 'balkan', 'klezmer', 'celtic',
]
UA = {'User-Agent': 'Trace/0.1 (https://github.com/ACWArob/Trace)', 'Accept': 'application/json'}
COVER_HOSTS = ('coverartarchive.org', 'archive.org')


def top_url(offset):
    return 'https://api.listenbrainz.org/1/stats/sitewide/release-groups?' + urlencode({
        'range': 'all_time', 'count': 100, 'offset': offset})


def lookup_url(identifiers):
    return 'https://musicbrainz.org/ws/2/release-group/?' + urlencode({
        'query': ' OR '.join('rgid:' + i for i in identifiers), 'fmt': 'json', 'limit': 100}, quote_via=quote)


def top_ids(data):
    """ListenBrainz page -> release-group IDs, most listened first, that have cover art."""
    payload = data.get('payload') if isinstance(data, dict) else None
    rows = payload.get('release_groups') if isinstance(payload, dict) else None
    found = []
    for row in rows if isinstance(rows, list) else []:
        identifier = row.get('release_group_mbid') if isinstance(row, dict) else None
        if type(row.get('caa_id') if isinstance(row, dict) else None) is int and _uuid(identifier):
            found.append(identifier.lower())
    return found


def _uuid(value):
    try:
        return isinstance(value, str) and str(UUID(value)) == value.lower()
    except ValueError:
        return False


def search_url(tag, page):
    return 'https://musicbrainz.org/ws/2/release-group/?' + urlencode({
        'query': f'tag:"{tag}" AND primarytype:album', 'fmt': 'json', 'limit': 100, 'offset': page * 100}, quote_via=quote)


def cover_url(identifier):
    return 'https://coverartarchive.org/release-group/' + identifier


def candidates(data):
    """MusicBrainz search page -> album items (live-search shape) with no secondary type."""
    groups = data.get('release-groups') if isinstance(data, dict) else None
    rows = [row for row in (groups if isinstance(groups, list) else [])
            if isinstance(row, dict) and not row.get('secondary-types')]
    items = []
    for start in range(0, len(rows), 30):  # _musicbrainz_items reads 30 rows at a time.
        items.extend(_musicbrainz_items({'release-groups': rows[start:start + 30]}))
    return [item for item in items if item['creator'] and _identity(item['creator']) != 'various artists']


def has_front(data):
    """True when the Cover Art Archive lists an approved front image on its own hosts."""
    images = data.get('images') if isinstance(data, dict) else None
    for image in images if isinstance(images, list) else []:
        url = image.get('image') if isinstance(image, dict) else None
        if not isinstance(url, str) or not url.startswith('https://'):
            continue
        try:
            host = urlparse(url).hostname or ''
        except ValueError:
            continue
        if (image.get('front') is True and image.get('approved') is not False
                and any(host == h or host.endswith('.' + h) for h in COVER_HOSTS)):
            return True
    return False


def collect(fetch, top=2500, pages=1, seen=None, limit=0):
    """Yield (label, new albums): popular first, then tagged; repeats by release group or title + artist skipped."""
    seen = set() if seen is None else seen
    found = 0

    def fresh(item, cover=None):
        """True for an unseen album that passes `cover`; a rejected release group is never rechecked."""
        name = (_identity(item['title']), _identity(item['creator']))
        if item['externalId'] in seen or name in seen:
            return False
        seen.add(item['externalId'])
        if cover and not cover(item):
            return False  # Another release group with this title and artist may still have a cover.
        seen.add(name)
        return True

    def room(batch):
        return not limit or found + len(batch) < limit

    for offset in range(0, top, 100):
        identifiers = [i for i in top_ids(fetch(top_url(offset))) if i not in seen]
        for start in range(0, len(identifiers), 50):
            chunk = identifiers[start:start + 50]
            order = {identifier: n for n, identifier in enumerate(chunk)}
            items = sorted((i for i in candidates(fetch(lookup_url(chunk))) if i['externalId'] in order),
                           key=lambda i: order[i['externalId']])
            batch = []
            for item in items:
                if room(batch) and fresh(item):
                    batch.append(item)
            found += len(batch)
            yield f'top {offset + start}', batch
            if limit and found >= limit:
                return
    for tag in TAGS:
        for page in range(pages):
            batch = []
            for item in candidates(fetch(search_url(tag, page))):
                if room(batch) and fresh(item, lambda i: has_front(fetch(cover_url(i['externalId'])))):
                    batch.append(item)
            found += len(batch)
            yield f'{tag} p{page}', batch
            if limit and found >= limit:
                return


def http_fetch(context):
    """MusicBrainz asks for one request per second and an identifying User-Agent."""
    return _http_fetch(context, UA)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--top', type=int, default=2500, help='most-listened release groups to consider')
    parser.add_argument('--pages', type=int, default=1, help='pages of 100 search results per tag')
    parser.add_argument('--limit', type=int, default=0, help='stop after this many albums (0 = no limit)')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    import server
    from catalog_store import CatalogStore
    store = None if args.dry_run else CatalogStore(server.get_database())
    total = 0
    for label, batch in collect(http_fetch(server.create_tls_context()), args.top, args.pages, limit=args.limit):
        if store and batch:
            for start in range(0, len(batch), 250):
                store.save('album', None, {'items': batch[start:start + 250]})
        total += len(batch)
        print(f'{label}: +{len(batch)} (total {total})', flush=True)
    print(json.dumps({'saved' if store else 'found': total}), flush=True)


if __name__ == '__main__':
    main()
