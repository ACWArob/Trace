CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA public;

-- Match catalog_store.VISIBLE_CATALOG so excluded records stay out of browse indexes.
CREATE INDEX IF NOT EXISTS catalog_visible_kind_title ON catalog (kind, lower(title), item_key)
    WHERE coalesce(payload->>'catalogExcludedReason', '') = '';

CREATE INDEX IF NOT EXISTS catalog_search_trgm ON catalog
    USING gin ((title_norm || ' ' || creator_norm) gin_trgm_ops)
    WHERE coalesce(payload->>'catalogExcludedReason', '') = '';
