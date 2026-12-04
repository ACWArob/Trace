"""Beta usage report: aggregate counts only, recent windows, no private text."""
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))

import beta_usage  # noqa: E402
from tests.pg_support import PostgresTestCase  # noqa: E402

NOW = 2_000_000_000.0
DAY = 86400


class BetaUsageTests(PostgresTestCase):
    def setUp(self):
        super().setUp()
        with self.database.connect() as db:
            for uid, age in (('u1', 2), ('u2', 20), ('u3', 1)):
                db.execute('INSERT INTO users VALUES(?,?,?,?,?,?,?)', (uid, uid, uid, '', b's', b'h', NOW - age * DAY))
            db.execute('INSERT INTO beta_invites VALUES(?,?,?,?)', ('i1', NOW + DAY, NOW - DAY, None))
            db.execute('INSERT INTO beta_invites VALUES(?,?,?,?)', ('i2', NOW + DAY, None, None))
            db.execute('INSERT INTO beta_invites VALUES(?,?,?,?)', ('i3', NOW - DAY, None, None))
            # Sessions are created with a 30-day lifetime: u1 signed in 1 day ago, u2 25 days ago.
            db.execute('INSERT INTO sessions VALUES(?,?,?,?)', ('t1', 'u1', 'c', NOW + 29 * DAY))
            db.execute('INSERT INTO sessions VALUES(?,?,?,?)', ('t2', 'u2', 'c', NOW + 5 * DAY))
            entries = [('u1', f'm{i}', json.dumps({'type': 'movie', 'notes': 'private'})) for i in range(10)]
            entries += [('u2', 'b1', json.dumps({'type': 'book'})), ('u2', 'gone', None), ('u2', 'untyped', json.dumps({'title': 'x'}))]
            for i, (uid, eid, entry) in enumerate(entries):
                db.execute('INSERT INTO private_library_entries VALUES(?,?,?,?)', (uid, eid, entry, i))
            db.execute('INSERT INTO reviews VALUES(?,?,?,?,?,?,?,?,?)', ('r1', 'u1', '{}', 'x', 4, False, NOW - DAY, NOW - DAY, None))
            db.execute('INSERT INTO reviews VALUES(?,?,?,?,?,?,?,?,?)', ('r2', 'u2', '{}', 'x', 3, False, NOW - 9 * DAY, NOW, None))
            db.execute('INSERT INTO reviews VALUES(?,?,?,?,?,?,?,?,?)', ('r3', 'u2', '{}', 'x', 3, False, NOW, NOW, NOW))
            db.execute('INSERT INTO follows VALUES(?,?)', ('u3', 'u1'))
            db.execute('INSERT INTO likes VALUES(?,?)', ('r1', 'u3'))
            db.commit()

    def test_counts_members_activity_and_shelves(self):
        report = beta_usage.usage(self.database, now=NOW)
        self.assertEqual({k: report[k] for k in ('members', 'newMembers7d', 'invitesClaimed', 'invitesOpen',
                                                  'signIns7d', 'signIns30d', 'membersWithShelf', 'membersWith10Plus')},
                         {'members': 3, 'newMembers7d': 2, 'invitesClaimed': 1, 'invitesOpen': 1,
                          'signIns7d': 1, 'signIns30d': 2, 'membersWithShelf': 2, 'membersWith10Plus': 1})
        self.assertEqual(report['shelfEntriesByType'], {'book': 1, 'movie': 10, 'other': 1})
        self.assertEqual((report['reviews'], report['reviews7d'], report['reviewers']), (2, 1, 2))
        self.assertEqual((report['follows'], report['membersFollowingSomeone'], report['likes']), (1, 1, 1))

    def test_report_holds_no_private_text(self):
        text = json.dumps(beta_usage.usage(self.database, now=NOW))
        for secret in ('private', 'u1', 'u2', 'm0'):
            self.assertNotIn(secret, text)


if __name__ == '__main__':
    import unittest
    unittest.main()
