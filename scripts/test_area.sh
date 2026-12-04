#!/usr/bin/env bash
# Run the tests for one feature area (see docs/feature-map.md).
#   scripts/test_area.sh <area>    scripts/test_area.sh all    scripts/test_area.sh list
set -euo pipefail
cd "$(dirname "$0")/.."
PY=(python3); [ -x .venv/bin/python ] && PY=(.venv/bin/python)
# The venv's psycopg wheels are x86_64; an arm64 shell must run Python under Rosetta.
if [ "$(uname -m)" = arm64 ] && file .venv/lib/python3*/site-packages/psycopg_binary/pq.*.so 2>/dev/null | grep -q x86_64; then PY=(arch -x86_64 "${PY[@]}"); fi

area_tests() {  # prints "py:<module>" / "node:<file>" entries for an area
  case "$1" in
    shelf)    echo node:views node:artwork ;;
    diary)    echo node:core node:views ;;
    catalog)  echo node:releases py:catalog_store py:screen_catalog py:movie_catalog py:music_catalog py:catalog_seed py:server py:server_cache py:catalog_tls ;;
    seeds)    echo py:seed_books py:seed_movies py:seed_anime py:seed_albums py:public_catalog_transfer ;;
    covers)   echo node:cover_backfill py:cover_sources py:cover_maintenance py:letterboxd_poster ;;
    scores)   echo node:media_consensus py:media_scores py:ratings py:score_service py:score_queue ;;
    imports)  echo node:core node:letterboxd_zip py:profile_feeds ;;
    wall)     echo node:tracewall ;;
    accounts) echo node:social_ui py:social py:beta_accounts py:release_policy py:durable_budget ;;
    circle)   echo node:social_ui py:social ;;
    sync)     echo node:library_sync py:library_store py:library_http ;;
    photos)   echo py:photo_store ;;
    backup)   echo node:core py:backup_database ;;
    hosting)  echo node:release_build py:production py:database py:maintenance py:beta_usage py:vercel_config py:package_server py:bootstrap_server ;;
    native)   echo node:native_build node:native_transport node:mobile ;;
    *) return 1 ;;
  esac
}
AREAS="shelf diary catalog seeds covers scores imports wall accounts circle sync photos backup hosting native"

case "${1:-}" in
  ''|-h|--help|list) echo "areas: $AREAS all"; exit 0 ;;
  all)
    node --test tests/*.test.mjs
    exec "${PY[@]}" -m unittest discover -s tests -p 'test_*.py' ;;
esac

entries=$(area_tests "$1") || { echo "unknown area: $1 (areas: $AREAS all)" >&2; exit 2; }
node=(); py=()
for e in $entries; do
  case "$e" in node:*) node+=("tests/${e#node:}.test.mjs") ;; py:*) py+=("tests.test_${e#py:}") ;; esac
done
status=0
if [ ${#node[@]} -gt 0 ]; then node --test "${node[@]}" || status=1; fi
if [ ${#py[@]} -gt 0 ]; then "${PY[@]}" -m unittest "${py[@]}" || status=1; fi
exit $status
