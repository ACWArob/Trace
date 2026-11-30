# Trace IDE handoff

Updated November 28, 2026. Trace is a local-first shelf and diary for movies, TV and anime, books, albums, and photo memories. The hosted beta uses Vercel Functions, Neon Postgres, and private Vercel Blob. Verify the current hosted release and use its stable HTTPS origin for the friends’ Android and iPhone builds. Capacity for up to 1,000 daily active users remains a public launch target.

## Open the current checkout

Open `/Users/adamw/Documents/ChatGPT/Trace` in the other IDE. Read [AGENTS.md](../AGENTS.md) and run `git status -sb`. The release branch is `codex/friends-beta-release`, with `b5b2fbd` as the tracked upstream baseline at handoff. Check out that branch if you clone [ACWArob/Trace](https://github.com/ACWArob/Trace). Keep local configuration, private data, and signing files out of Git.

The Codex schedule “Continue building Trace” runs daily at 10 AM Central on this workspace. Coordinate active editing between IDEs and check Git status before starting a change.

## Run and orient

From the repo root on this Mac, use `.venv/bin/python`. In a fresh checkout, create the environment with `python3.11 -m venv .venv` and run `.venv/bin/python -m pip install -r requirements.txt`. Then start an isolated shell preview on a separate browser origin from the normal shelf on port 5173.

```sh
trace_preview_data=$(mktemp -d)
env -u TRACE_DATABASE_URL -u DATABASE_URL -u TRACE_PUBLIC_ORIGIN \
  TRACE_ENV=development TRACE_DATA_DIR="$trace_preview_data" .venv/bin/python server.py 5187
```

Open [the isolated preview](http://127.0.0.1:5187/). For API work, use a disposable local Postgres instance via `scripts/dev_postgres.sh`, or set `TRACE_TEST_DATABASE_URL` to a dedicated test database. The Postgres tests create their own schemas. Use [the migration plan](vercel-migration-plan.md) for the backend setup and [native development setup](native-apps.md) for Capacitor debug builds.

| Area | Start here |
| --- | --- |
| Shelf, Cinema/TV rooms, Diary, import, and Tracewall | `app.js`, `styles.css`, `core.mjs`, `views.mjs`, `letterboxd_zip.mjs` |
| Catalog, cached public scores, and providers | `server.py`, `catalog_store.py`, `screen_catalog.py`, `book_catalog.py`, `music_catalog.py`, `ratings.py`, `score_service.py` |
| Private library, photos, and shared social features | `library_store.py`, `library_sync.mjs`, `photo_store.py`, `social.py`, `social.js` |
| Native config, API transport, and release builds | `native/`, `native_transport.mjs`, `scripts/build-native.mjs`, `scripts/prepare-release.mjs` |
| Hosted runtime, database, and maintenance | `vercel.json`, `api/index.py`, `production.py`, `database.py`, `migrations/`, `scripts/build_public.py`, `score_queue.py` |

## Pick up the beta

1. **Verify the current Vercel release.** Check which Git revision is deployed, confirm the stable `TRACE_PUBLIC_ORIGIN` with the owner, and verify `/api/health`. Use an isolated preview database and synthetic accounts for invite signup, catalog, sync, and private photo checks. The [Vercel migration plan](vercel-migration-plan.md) has the environment and staging details. The VPS runbooks and November SQLite archives document the earlier deployment path.
2. **Record a recovery drill for Postgres and Blob.** The old `.trace/release-status.json` is a local pre-Vercel checkpoint. Confirm that the hosted backup covers both data stores and verify recovery in a scratch environment. See steps 11 and 13 of the [Vercel migration plan](vercel-migration-plan.md#step-11--backups-and-restore-tooling--m--parallel-after-1).
3. **Build both phones against the stable HTTPS origin.** Installed apps pin that address. Follow the [friends beta guide](friends-beta.md) for `scripts/prepare-release.mjs`, Android signing, and TestFlight. Verify sign-in, camera permissions, offline edits, and updates on physical phones over mobile data. Record the build, deployed revision, and test results alongside the release.
4. **Finish the public launch gates.** Work through moderation, privacy, store submission, and sustained and burst traffic checks. The [public launch plan](public-launch-plan.md) remains useful for those gates and capacity targets. Use the Vercel plan for deployment and storage details.

## Verification to carry forward

The previous Caddy and Waitress rehearsal established local restart and account isolation. Its short traffic tests apply to that packaging only. Run the hosted staging checks for Vercel before drawing capacity conclusions. The iPhone camera purpose string was verified in a simulator build. Capture and permission denial still need a physical device test. Signed connected builds and a hosted recovery drill need release evidence.

Run the focused check for the area you change. For example:

```sh
node --test tests/release_build.test.mjs
.venv/bin/python -m unittest discover -s tests -p 'test_vercel_config.py'
git diff --check
```

## Paste into the next IDE

> Read `AGENTS.md` and `docs/handoff.md` in the current Trace checkout. Inspect Git status and confirm the Vercel beta revision and stable HTTPS origin before preparing connected Android and iOS builds. Use the Vercel migration plan for hosted work. Preserve existing work, personal data, ratings, notes, photos, dates, and IDs. Use synthetic data and an isolated database for verification. Follow the approval and review rules in `AGENTS.md`. Keep credentials and private exports out of prompts, logs, packages, and Git.
