"""Public anime catalog seed: popular Kitsu series and films with posters, never adult titles."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))

import seed_anime  # noqa: E402


def row(identifier, subtype='TV', poster='https://media.kitsu.app/anime/poster_images/{}/medium.jpg',
        nsfw=False, age='PG', categories=('1',)):
    return {'id': identifier, 'type': 'anime', 'attributes': {
        'canonicalTitle': 'Title ' + identifier, 'titles': {'en': 'English ' + identifier}, 'subtype': subtype,
        'startDate': '2016-08-26', 'averageRating': '83.32', 'synopsis': 'A synopsis.', 'nsfw': nsfw,
        'ageRating': age, 'posterImage': {'medium': poster.format(identifier)} if poster else None},
        'relationships': {'categories': {'data': [{'type': 'categories', 'id': c} for c in categories]}}}


PAGE = {'data': [row('1'), row('2', subtype='movie'), row('3', poster=''), row('4', poster='https://evil.example/{}.jpg'),
                 row('5', nsfw=True), row('6', age='R18'), row('7', subtype='music'), row('8', subtype='ONA')],
        'included': [{'type': 'categories', 'id': '1', 'attributes': {'title': 'Drama'}}]}


class SeedAnimeTests(unittest.TestCase):
    def test_keeps_safe_posters_once_and_types_films_as_movies(self):
        urls = []

        def fetch(url):
            urls.append(url)
            return PAGE

        batches = [batch for _, batch in seed_anime.collect(fetch, pages=2)]
        self.assertEqual([[i['externalId'] for i in batch] for batch in batches], [['1', '2', '8'], []])
        series, film, _ = batches[0]
        self.assertEqual((series['type'], film['type']), ('anime', 'movie'))
        self.assertEqual((series['source'], series['sourceUrl']), ('Kitsu', 'https://kitsu.app/anime/1'))
        self.assertEqual((series['title'], series['year'], series['genres']), ('English 1', '2016', ['Drama']))
        self.assertEqual(series['publicScores'][0]['value'], 83.32)
        self.assertEqual(series['description'], 'A synopsis.')
        url = urlparse(urls[1])
        query = parse_qs(url.query)
        self.assertEqual((url.scheme, url.netloc), ('https', 'kitsu.app'))
        self.assertEqual((query['sort'], query['page[limit]'], query['page[offset]']),
                         (['popularityRank'], ['20'], ['20']))

    def test_limit_stops_early(self):
        urls = []
        batches = list(seed_anime.collect(lambda url: urls.append(url) or PAGE, pages=10, limit=2))
        self.assertEqual(sum(len(b) for _, b in batches), 2)
        self.assertEqual(len(urls), 1)

    def test_failed_requests_yield_nothing(self):
        for bad in ({}, {'data': 'x'}, [], {'data': [None, {'id': '9'}]}):
            self.assertFalse(any(batch for _, batch in seed_anime.collect(lambda url: bad, pages=1)))


class HttpFetchTests(unittest.TestCase):
    def test_missing_is_empty_and_retry_after_is_honored(self):
        def error(code, headers=None):
            return HTTPError('https://kitsu.app/x', code, 'x', headers or {}, None)

        class Body:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, limit): return b'{"data": []}'

        with patch.object(seed_anime, 'urlopen', side_effect=[error(404)]), \
                patch.object(seed_anime.time, 'sleep') as sleep:
            self.assertEqual(seed_anime.http_fetch(None)('https://kitsu.app/a'), {})
        with patch.object(seed_anime, 'urlopen', side_effect=[error(429, {'Retry-After': '7'}), Body()]), \
                patch.object(seed_anime.time, 'sleep') as sleep:
            self.assertEqual(seed_anime.http_fetch(None)('https://kitsu.app/b'), {'data': []})
        self.assertIn(7.0, [call.args[0] for call in sleep.call_args_list])
        with patch.object(seed_anime, 'urlopen', side_effect=[error(403)]) as opened, patch.object(seed_anime.time, 'sleep'):
            self.assertEqual(seed_anime.http_fetch(None)('https://kitsu.app/d'), {})
        self.assertEqual(opened.call_count, 1)
        with patch.object(seed_anime, 'urlopen', side_effect=OSError('down')), patch.object(seed_anime.time, 'sleep'):
            self.assertEqual(seed_anime.http_fetch(None)('https://kitsu.app/c'), {})


if __name__ == '__main__':
    unittest.main()
