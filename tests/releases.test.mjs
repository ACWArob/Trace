import test from 'node:test';
import assert from 'node:assert/strict';
import {RELEASES, upcomingReleases, releaseLabel} from '../releases.mjs';

const list = [
  {title: 'Past', releaseDate: '2026-12-04'},
  {title: 'Old', releaseDate: '2026-11-01'},
  {title: 'Soon', releaseDate: '2026-12-18'},
  {title: 'Today', releaseDate: '2026-12-14'},
  {title: 'Far', releaseDate: '2027-02-01'},
  {title: 'Bad', releaseDate: 'December 20'},
];

test('shows upcoming soonest first, then recent releases newest first', () => {
  const rows = upcomingReleases(list, new Date(2026, 11, 14, 23, 30));
  assert.deepEqual(rows.map(r => [r.title, r.releaseLabel]),
    [['Today', 'Out today'], ['Soon', 'In 4 days'], ['Past', 'Out now']]);
});

test('labels tomorrow and counts whole days across months', () => {
  assert.equal(releaseLabel(1), 'Tomorrow');
  const [row] = upcomingReleases([{title: 'Jan', releaseDate: '2027-01-02'}], new Date(2026, 11, 31));
  assert.equal(row.releaseLabel, 'In 2 days');
});

test('the shipped list has valid dates, types and provider covers for December 2026', () => {
  const rows = upcomingReleases(RELEASES, new Date(2026, 11, 14));
  assert.ok(rows.length >= 8);
  for (const r of RELEASES) {
    assert.match(r.releaseDate, /^2026-12-\d{2}$/);
    assert.ok(['movie', 'tv', 'anime', 'book', 'album'].includes(r.type), r.title);
    assert.ok(r.releaseNote && r.title);
    if (r.image) assert.match(r.image, /^https:\/\/(upload\.wikimedia\.org|static\.tvmaze\.com|covers\.openlibrary\.org|media\.kitsu\.app|coverartarchive\.org)\//);
  }
  assert.ok(RELEASES.some(r => r.title === 'Avengers: Doomsday' && r.releaseDate === '2026-12-18'));
  assert.ok(RELEASES.some(r => r.title === 'Dune: Part Three' && r.releaseDate === '2026-12-18'));
});
