"""Closed-beta usage report: aggregate counts only, never names, notes or titles.

    TRACE_DATABASE_URL=... python3 scripts/beta_usage.py [--json]

Sign-ins are approximated from session creation (sessions last 30 days), so a
member who stays signed in is not counted again until their session renews.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from database import Database  # noqa: E402

DAY = 86400
SESSION_SECONDS = 30 * DAY  # matches SocialStore session lifetime


def usage(database, now=None):
    with database.connect('repeatable read') as db:  # one consistent snapshot
        return _usage(db, time.time() if now is None else now)


def _usage(db, now):
    week, month = now - 7 * DAY, now - 30 * DAY

    def one(sql, params=()):
        return db.execute(sql, params).fetchone()[0] or 0

    entries = Counter()
    per_user = Counter()
    for user_id, entry in db.execute('SELECT user_id,entry FROM private_library_entries WHERE entry IS NOT NULL'):
        try:
            kind = json.loads(entry).get('type', 'other')
        except (TypeError, ValueError, AttributeError):
            kind = 'other'
        entries[kind if isinstance(kind, str) else 'other'] += 1
        per_user[user_id] += 1
    users = one('SELECT count(*) FROM users')
    counts = sorted(per_user.values())
    return {
        'members': users,
        'newMembers7d': one('SELECT count(*) FROM users WHERE created_at>=?', (week,)),
        'invitesClaimed': one('SELECT count(*) FROM beta_invites WHERE claimed_at IS NOT NULL'),
        'invitesOpen': one('SELECT count(*) FROM beta_invites WHERE claimed_at IS NULL AND expires_at>?', (now,)),
        'signIns7d': one('SELECT count(DISTINCT user_id) FROM sessions WHERE expires_at-?>=?', (SESSION_SECONDS, week)),
        'signIns30d': one('SELECT count(DISTINCT user_id) FROM sessions WHERE expires_at-?>=?', (SESSION_SECONDS, month)),
        'membersWithShelf': len(per_user),
        'membersWith10Plus': sum(1 for n in counts if n >= 10),
        'medianShelfSize': statistics.median(counts) if counts else 0,
        'shelfEntries': sum(entries.values()),
        'shelfEntriesByType': dict(sorted(entries.items())),
        'reviews': one('SELECT count(*) FROM reviews WHERE deleted_at IS NULL'),
        'reviews7d': one('SELECT count(*) FROM reviews WHERE deleted_at IS NULL AND created_at>=?', (week,)),
        'reviewers': one('SELECT count(DISTINCT user_id) FROM reviews WHERE deleted_at IS NULL'),
        'comments': one('SELECT count(*) FROM comments WHERE deleted_at IS NULL'),
        'likes': one('SELECT count(*) FROM likes'),
        'follows': one('SELECT count(*) FROM follows'),
        'membersFollowingSomeone': one('SELECT count(DISTINCT follower) FROM follows'),
        'photos': one('SELECT count(*) FROM photos WHERE deleted_at IS NULL'),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    report = usage(Database.from_env())
    if args.json:
        print(json.dumps(report, indent=2))
        return
    width = max(map(len, report))
    for key, value in report.items():
        print(f'{key:<{width}}  {value}')


if __name__ == '__main__':
    main()
