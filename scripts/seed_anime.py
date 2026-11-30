"""Fill the public anime catalog with the most popular Kitsu series and films, posters included.

Pages through Kitsu by popularity rank and saves TV/web series as anime and films as
movies (the item shape live anime searches use), skipping adult titles and rows
without a Kitsu poster. Saved through CatalogStore; no account or library table is touched.

    TRACE_DATABASE_URL=... python3 scripts/seed_anime.py [--pages 200] [--limit 0] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cover_sources import KITSU_IMAGE_HOSTS, _image  # noqa: E402
from screen_catalog import kitsu_item  # noqa: E402

PAGE_SIZE = 20  # Kitsu's maximum page size.
SUBTYPES = {'TV', 'ONA', 'movie'}  # Series, web series and films; not OVAs, specials or music videos.
UA = {'User-Agent': 'TraceCatalog/1.0 (media diary; public anime catalog seed)', 'Accept': 'application/vnd.api+json'}


def page_url(page):
    return 'https://kitsu.app/api/edge/anime?' + urlencode({
        'sort': 'popularityRank', 'page[limit]': PAGE_SIZE, 'page[offset]': page * PAGE_SIZE,
        'include': 'categories', 'fields[categories]': 'title'})


def safe(row):
    attrs = row.get('attributes') if isinstance(row, dict) else None
    return (isinstance(attrs, dict) and isinstance(row.get('id'), str) and re.fullmatch(r'[1-9]\d{0,9}', row['id'])
            and attrs.get('subtype') in SUBTYPES and attrs.get('nsfw') is False and attrs.get('ageRating') != 'R18'
            and isinstance(attrs.get('posterImage'), dict) and _image(attrs['posterImage'].get('medium'), KITSU_IMAGE_HOSTS)
            and isinstance(attrs.get('titles') or {}, dict) and isinstance(row.get('relationships') or {}, dict))


def page_items(data):
    """Kitsu JSON:API page -> catalog items for safe, postered series and films."""
    rows = data.get('data') if isinstance(data, dict) else None
    included = data.get('included') if isinstance(data, dict) else None
    names = {r['id']: r['attributes']['title'] for r in (included if isinstance(included, list) else [])
             if isinstance(r, dict) and r.get('type') == 'categories' and isinstance(r.get('id'), str)
             and isinstance(r.get('attributes'), dict) and isinstance(r['attributes'].get('title'), str)}
    items = []
    for row in rows if isinstance(rows, list) else []:
        if not safe(row):
            continue
        categories = (row.get('relationships') or {}).get('categories') or {}
        categories = categories.get('data') if isinstance(categories, dict) else None
        attrs = row['attributes']
        rating = attrs.get('averageRating')
        attrs = {**attrs, 'titles': attrs.get('titles') or {},
                 'startDate': attrs['startDate'] if isinstance(attrs.get('startDate'), str) else '',
                 'synopsis': attrs['synopsis'] if isinstance(attrs.get('synopsis'), str) else '',
                 'averageRating': rating if isinstance(rating, str) and re.fullmatch(r'\d{1,3}(?:\.\d+)?', rating) else None}
        row = {**row, 'attributes': attrs, 'relationships': {'categories': {'data': [
            c for c in (categories if isinstance(categories, list) else []) if isinstance(c, dict) and 'id' in c]}}}
        item = kitsu_item(row, names)
        if isinstance(item['title'], str) and item['title'].strip():
            items.append(item)
    return items


def collect(fetch, pages, seen=None, limit=0):
    """Yield (page, new items) by popularity; stop after `limit` items when it is set."""
    seen = set() if seen is None else seen
    total = 0
    for page in range(pages):
        batch = []
        for item in page_items(fetch(page_url(page))):
            if item['externalId'] not in seen and not (limit and total + len(batch) >= limit):
                seen.add(item['externalId'])
                batch.append(item)
        total += len(batch)
        yield page, batch
        if limit and total >= limit:
            return


def http_fetch(context, headers=None, interval=1.0):
    """JSON fetcher: one request per second per host, Retry-After honored, {} on failure or 404."""
    last = {}

    def fetch(url):
        host = urlparse(url).hostname
        for attempt in range(4):
            wait = last.get(host, 0) + interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            last[host] = time.monotonic()
            try:
                with urlopen(Request(url, headers=headers or UA), timeout=60, context=context) as response:
                    return json.loads(response.read(8_000_000))
            except HTTPError as error:
                if 400 <= error.code < 500 and error.code not in (408, 429):
                    return {}  # Missing or refused: retrying will not help.
                retry = (error.headers or {}).get('Retry-After', '')
                delay = float(retry) if retry.isdigit() else 5 * (attempt + 1)
                print('retry', error.code, flush=True)
                time.sleep(min(delay, 120))
            except Exception as error:  # Network blips: back off, then skip.
                print('retry', type(error).__name__, flush=True)
                time.sleep(5 * (attempt + 1))
        return {}
    return fetch


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--pages', type=int, default=200, help=f'pages of {PAGE_SIZE} by popularity (200 = top 4,000)')
    parser.add_argument('--limit', type=int, default=0, help='stop after this many items (0 = no limit)')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    import server
    from catalog_store import CatalogStore
    store = None if args.dry_run else CatalogStore(server.get_database())
    total = 0
    for page, batch in collect(http_fetch(server.create_tls_context()), args.pages, limit=args.limit):
        if store and batch:
            for start in range(0, len(batch), 250):
                store.save('anime', None, {'items': batch[start:start + 250]})
        total += len(batch)
        films = sum(item['type'] == 'movie' for item in batch)
        print(f'page {page}: +{len(batch)} ({films} films, total {total})', flush=True)
    print(json.dumps({'saved' if store else 'found': total}), flush=True)


if __name__ == '__main__':
    main()
