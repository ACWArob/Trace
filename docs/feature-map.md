# Trace feature map

Every user-facing feature, the code behind it, the tests that cover it, and how to check it by hand.
Run one area's tests with `scripts/test_area.sh <area>` (the names are in the left column below).
`scripts/test_area.sh all` runs everything. Postgres-backed Python tests need `scripts/dev_postgres.sh`
running, or they skip with a message.

To find code, use `graphify query "<question>"` (the graph is in `graphify-out/`, and `graphify update .`
refreshes it for free).

## At a glance

| Area | What people see | Front end | API | Server | Tests |
|---|---|---|---|---|---|
| `shelf` | Shelf rooms: book spines, movie columns, TV room, albums, memory calendar | `app.js` (renderShelfContents, render*Room), `views.mjs`, `artwork.mjs`, `styles.css` | — (local) | — | views, artwork |
| `diary` | Log, edit and rate entries; diary by month | `app.js` (renderEntryForm, renderSearchModal, renderAttachments), `core.mjs` | `/api/search` | `server.py` | core, views |
| `catalog` | Discover: "Out this month" releases row, browse and search public movies, TV, anime, books, albums | `app.js` (discoverPage, releaseRow, renderCatalogItems), `releases.mjs` | `/api/catalog`, `/api/search`, `/api/book-description` | `catalog_store.py`, `screen_catalog.py`, `movie_catalog.py`, `book_catalog.py`, `music_catalog.py`, `catalog_seed.py`, migration 008 | releases, catalog_store, screen_catalog, movie_catalog, music_catalog, catalog_seed, server, server_cache, catalog_tls |
| `seeds` | How many titles Discover has (offline scripts) | — | — | `scripts/seed_*.py`, `scripts/public_catalog_transfer.py` | seed_books, seed_movies, seed_anime, seed_albums, public_catalog_transfer |
| `covers` | Posters and covers, upgraded in the background | `cover_backfill.mjs`, `core.mjs` (coverMatch) | `/api/cover`, `/api/letterboxd-poster`, `/api/cron/covers` | `cover_sources.py`, `cover_maintenance.py`, `server.py` | cover_backfill, cover_sources, cover_maintenance, letterboxd_poster |
| `scores` | Trace score /10 from IMDb, RT, Metacritic and others | `app.js` (detail), `core.mjs` | `/api/ratings` | `ratings.py`, `score_service.py`, `score_queue.py` | media_scores, ratings, score_service, score_queue, media_consensus |
| `imports` | Connect: Letterboxd ZIP/CSV, Goodreads CSV, public profile feeds | `app.js` (importsPage), `core.mjs`, `letterboxd_zip.mjs` | `/api/profile-connect` | `profile_feeds.py` | core, letterboxd_zip, profile_feeds |
| `wall` | Tracewall recap cards and export | `app.js` (renderWall, renderWallPicker) | — | — | tracewall |
| `accounts` | Join by invite, sign in, recovery codes, delete account | `social.js` (showAuth, showJoin, showAccountSettings), `app.js` (takeInviteLink) | `/api/auth/*` | `social.py`, `release_policy.py`, `durable_budget.py`, `scripts/manage_beta.py` | social, beta_accounts, release_policy, durable_budget, social_ui |
| `circle` | Circle: reviews, follow, like, comment, people search (members only) | `social.js` | `/api/social/*` | `social.py` | social, social_ui |
| `sync` | Shelf syncs to your account, offline queue, conflicts | `library_sync.mjs`, `app.js` (renderLibraryStatus, renderLibraryConflicts), `sw.js` | `/api/library`, `/api/library/sync` | `library_store.py` | library_sync, library_store, library_http |
| `photos` | Memory photos | `app.js` (memory form) | `/api/photos` | `photo_store.py` | photo_store |
| `backup` | Download / restore a backup file | `app.js` (backupCollection) | — | `scripts/backup_database.py` | core, backup_database |
| `hosting` | The live site: Vercel, Neon, cron, health | `sw.js`, `index.html` | `/api/health`, `/api/cron/maintenance` | `production.py`, `api/index.py`, `database.py`, `maintenance.py`, `scripts/migrate_db.py`, `scripts/build_public.py`, `vercel.json` | production, database, maintenance, beta_usage, vercel_config, release_build, package_server, bootstrap_server |
| `native` | iPhone / Android apps, home-screen install | `native-entry.mjs`, `native_transport.mjs`, `api_client.mjs`, `mobile.js` | same as web | `scripts/build-native.mjs`, `native/` | native_build, native_transport, mobile |

## Areas in detail

Each area lists what to check by hand before a release. These are the things automated tests miss.

### shelf
- **Code:** `app.js` renderShelfContents → renderBookRoom / renderMovieRoom / renderScreenRoom / renderTvBrowse / renderAlbumRoom / renderMemoryCalendar.
- **By hand:**
  - Each room renders with real covers.
  - A large movie list scrolls vertically without lag.
  - There is no sideways scroll at iPhone SE width (375 px).
  - An empty shelf shows "Log something" and the import button.

### diary
- **Code:** `app.js` renderEntryForm, renderSearchModal; merging and validation in `core.mjs`.
- **Rules:**
  - Unknown dates stay blank.
  - Ratings, notes, dates, IDs and attachments survive edits and enrichment.
- **By hand:** log a film from search (it gets a poster), rate it, edit it, then delete it.

### catalog
- **Code:** `catalog_store.py` (save, browse, search; 10-minute total/facet cache), plus one provider adapter per type.
- **Rules:**
  - Results are attributed to their provider.
  - Excluded records are hidden through `catalogExcludedReason`.
  - Movies and TV stay separate.
  - Albums are releases, never tracks.
- **By hand:**
  - Discover shows a count for every type.
  - Searching "Dune" finds the book and the film.
  - An Arabic or French title search returns results.
  - Browsing feels fast (under 0.5 s live).

- **Monthly:** update `releases.mjs` with next month's dated releases (exact provider records only). The row hides items more than 10 days old.

### seeds
- **Counts (2026-11-30):** books 13,047 · TV 82,628 · movies 53,678 · anime 2,703 · albums 1,675.
- Re-running a seed is safe because writes are upserts.
- **By hand:** after a seed, compare counts and spot-check 10 random covers.

### covers
- **Order:** each type's dedicated source first (Letterboxd, TVmaze, Kitsu, Open Library), then Wikimedia.
- **Rules:**
  - A photo or a cover the user chose is never replaced.
- **By hand:** a fresh Letterboxd import fills in covers within a few minutes.

### scores
- A movie blend needs two feeds. RT critics and audience scores stay distinct.
- **By hand:** open a well-known film's detail and check the sources line up.

### imports
- Letterboxd full ratings come from ratings.csv.
- Books match on title plus author surname.
- **By hand:** import a sample Letterboxd ZIP and a Goodreads CSV into a test account. Re-importing must not duplicate anything.

### wall
- **By hand:**
  - Pick covers from mixed types.
  - The export matches the preview.
  - The card fits a story frame.

### accounts
- **Rules:**
  - Signup mode comes from `TRACE_SIGNUP_MODE`; production defaults to invite.
  - Invites are stored hashed. `#join=CODE` links never reach the server.
  - Auth endpoints are rate-limited by `durable_budget.py` and return 429 with Retry-After.
- **By hand:**
  - Open an invite link in a fresh and in an already-open tab.
  - Sign up and save the recovery codes (Copy and Download).
  - Sign out, recover with a code, delete the account.
- **Gap:** no change-password option yet.

### circle
- **Rule:** signed-out reads return 401 unless signup is open.
- **By hand, signed out:**
  - Circle shows "Your circle is for members."
  - `curl -s -o /dev/null -w '%{http_code}' https://trace-shelf.vercel.app/api/social/people` prints 401.
- **By hand, signed in:** post a review, follow, like, comment and unfollow, using two accounts.
- **Gap:** no notifications for follows or comments.

### sync
- Saves are serialized and rebased onto the latest server state. The offline queue lives in IndexedDB. The body limit is 4 MB.
- **By hand:**
  - Edit in two tabs and resolve the conflict.
  - Go offline, edit, then reconnect.

### photos
- Phone photos are resized locally before upload and are private to the account.
- **By hand:** add a memory with a phone photo and reload.

### backup
- **By hand:** download a backup, then restore it into a test account.

### hosting
- **Deploy:** `npx vercel deploy --prod --yes`.
- **Migrations:** `scripts/migrate_db.py`.
- **Cron:** check with `vercel crons run /api/cron/maintenance` and the function logs.
- **By hand:**
  - `/api/health` returns 200.
  - After deploying, an installed app picks up the new service worker cache name.

- **Beta usage:** `TRACE_DATABASE_URL=... .venv/bin/python scripts/beta_usage.py` prints aggregate counts only (members, sign-ins, shelf sizes, reviews, follows).

### native
- **Build:** `npm run native:sync`. Use arm64 Node on this Mac.
- **By hand:** sign in on a phone build, add a photo with the camera, and confirm the download button is hidden.

## Release smoke test (10 minutes)
1. Run `scripts/test_area.sh all`. It should be green, with Postgres running.
2. Live site, signed out:
   - `/api/health` and `/api/auth/config` return 200.
   - `/api/social/people` returns 401.
3. Live site, with a test invite:
   - Join, save the codes, log a film, rate it, post a review.
   - From a second account: follow, like and comment.
4. Discover: browse every type and search one non-English title.
5. Phone width: shelf, Discover and Circle have no sideways scroll.
