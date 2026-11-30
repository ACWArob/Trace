"""Public album catalog seed: popular and international MusicBrainz albums with real covers, no repeats."""
from pathlib import Path
import sys
import unittest
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))

import seed_albums  # noqa: E402

IDS = {name: f'00000000-0000-4000-8000-{n:012d}' for n, name in enumerate(
    ['ok', 'live', 'single', 'nocover', 'evilcover', 'same-title', 'second', 'various', 'top1', 'top2', 'topnocaa',
     'topcompilation'], 1)}


def group(name, title=None, artist='Artist', primary='Album', secondary=None):
    return {'id': IDS[name], 'title': title or 'Album ' + name, 'primary-type': primary,
            'secondary-types': secondary or [], 'first-release-date': '1997-05-21',
            'artist-credit': [{'name': artist, 'joinphrase': ''}], 'tags': [{'name': 'rock', 'count': 3}]}


def caa(image='https://coverartarchive.org/release/x/1.jpg', front=True):
    return {'images': [{'front': front, 'approved': True, 'image': image}]}


def top(name, caa_id=123):
    return {'release_group_mbid': IDS[name], 'release_group_name': name, 'caa_id': caa_id}


TAG_SEARCH = {'release-groups': [
    group('ok'), group('live', secondary=['Live']), group('single', primary='Single'), group('nocover'),
    group('evilcover'), group('same-title', title='Album OK'), group('second', artist='Other'),
    group('various', artist='Various Artists'), {'id': 'not-a-uuid', 'title': 'Bad', 'primary-type': 'Album'},
    group('top1', title='Popular One', artist='Star')]}
TOP = {'payload': {'release_groups': [top('top2'), top('top1'), top('topnocaa', None), top('topcompilation'),
                                      {'release_group_mbid': 'nope', 'caa_id': 1}]}}
ID_SEARCH = {'release-groups': [group('top1', title='Popular One', artist='Star'), group('top2', artist='Band'),
                                group('topcompilation', secondary=['Compilation'])]}
COVERS = {IDS['ok']: caa(), IDS['evilcover']: caa('https://evil.example/1.jpg'), IDS['second']: caa(front=False),
          IDS['same-title']: caa()}


def fake(urls, top_page=TOP):
    def fetch(url):
        urls.append(url)
        parsed = urlparse(url)
        if parsed.netloc == 'api.listenbrainz.org':
            return top_page if parse_qs(parsed.query)['offset'] == ['0'] else {}
        if parsed.netloc == 'musicbrainz.org':
            return ID_SEARCH if 'rgid:' in parse_qs(parsed.query)['query'][0] else TAG_SEARCH
        return COVERS.get(parsed.path.rsplit('/', 1)[-1], {})
    return fetch


def albums(fetch, **options):
    return [item for _, batch in seed_albums.collect(fetch, **options) for item in batch]


class SeedAlbumsTests(unittest.TestCase):
    def test_popular_albums_come_first_in_listening_order(self):
        urls = []
        kept = albums(fake(urls), top=200, pages=1)
        self.assertEqual([item['externalId'] for item in kept[:2]], [IDS['top2'], IDS['top1']])
        album = kept[1]
        self.assertEqual((album['type'], album['source'], album['creator'], album['year']),
                         ('album', 'MusicBrainz', 'Star', '1997'))
        self.assertEqual(album['image'], f"https://coverartarchive.org/release-group/{IDS['top1']}/front-500")
        self.assertEqual(album['sourceUrl'], 'https://musicbrainz.org/release-group/' + IDS['top1'])
        listens = [u for u in urls if 'listenbrainz' in u]
        self.assertEqual(len(listens), 2)
        self.assertEqual(parse_qs(urlparse(listens[1]).query)['offset'], ['100'])
        lookup = [u for u in urls if 'rgid%3A' in u or 'rgid:' in u][0]
        self.assertNotIn(IDS['topnocaa'], lookup)  # No cover image: never looked up.

    def test_tag_albums_need_a_real_front_cover_and_are_kept_once(self):
        urls = []
        kept = albums(fake(urls), top=100, pages=1)
        self.assertEqual([item['externalId'] for item in kept], [IDS['top2'], IDS['top1'], IDS['ok']])
        searches = [u for u in urls if 'musicbrainz.org' in u and 'rgid' not in u]
        self.assertEqual(len(searches), len(seed_albums.TAGS))
        query = parse_qs(urlparse(searches[0]).query)
        self.assertEqual(query['query'], [f'tag:"{seed_albums.TAGS[0]}" AND primarytype:album'])
        self.assertEqual(query['limit'], ['100'])
        # Each tag candidate's cover is checked once; rejected and repeated rows are never checked.
        covers = [u for u in urls if 'coverartarchive.org' in u]
        self.assertEqual(sorted(covers), sorted(seed_albums.cover_url(IDS[n]) for n in ('ok', 'nocover', 'evilcover', 'second')))

    def test_a_coverless_copy_does_not_block_a_covered_one(self):
        page = {'release-groups': [group('nocover', title='Same'), group('ok', title='Same')]}
        fetch = lambda url: page if 'musicbrainz' in url else COVERS.get(url.rsplit('/', 1)[-1], {})
        self.assertEqual([i['externalId'] for i in albums(fetch, top=0, pages=1)], [IDS['ok']])

    def test_limit_stops_early(self):
        urls = []
        self.assertEqual(len(albums(fake(urls), top=500, pages=3, limit=1)), 1)
        self.assertEqual(len(urls), 2)  # One popularity page and one detail lookup.

    def test_front_cover_requires_an_approved_front_on_the_archive(self):
        self.assertTrue(seed_albums.has_front(caa('https://archive.org/download/x/1.jpg')))
        self.assertFalse(seed_albums.has_front(caa(front=False)))
        self.assertFalse(seed_albums.has_front(caa('http://coverartarchive.org/x.jpg')))
        self.assertFalse(seed_albums.has_front(caa('https://coverartarchive.org.evil.example/x.jpg')))
        self.assertFalse(seed_albums.has_front({'images': 'x'}))
        self.assertFalse(seed_albums.has_front([]))

    def test_failed_requests_yield_nothing(self):
        for bad in ({}, [], {'release-groups': 'x'}, {'release-groups': [None]}, {'payload': {'release_groups': 'x'}}):
            self.assertEqual(albums(lambda url: bad, top=200, pages=1), [])


if __name__ == '__main__':
    unittest.main()
