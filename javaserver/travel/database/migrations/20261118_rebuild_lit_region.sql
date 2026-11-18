BEGIN;

DROP TABLE IF EXISTS lit_region;

CREATE TABLE lit_region (
    id BIGSERIAL PRIMARY KEY,
    path JSONB NOT NULL CHECK (
        jsonb_typeof(path) = 'array'
        AND jsonb_array_length(path) > 0
        AND (path -> -1) ? 'id'
    ),
    trajectory_id BIGINT REFERENCES trajectory(trajectory_id) ON DELETE CASCADE,
    footprint_id BIGINT REFERENCES footprint(footprint_id) ON DELETE CASCADE,
    type VARCHAR(20) GENERATED ALWAYS AS (
        CASE WHEN footprint_id IS NULL THEN 'transit' ELSE 'visited' END
    ) STORED,
    "time" TIMESTAMPTZ NOT NULL,
    record_year SMALLINT GENERATED ALWAYS AS (
        EXTRACT(YEAR FROM ("time" AT TIME ZONE 'Asia/Shanghai'))::SMALLINT
    ) STORED,
    CONSTRAINT chk_lit_region_source CHECK (
        (trajectory_id IS NOT NULL AND footprint_id IS NULL)
        OR (trajectory_id IS NULL AND footprint_id IS NOT NULL)
    )
);

CREATE UNIQUE INDEX idx_lit_region_trajectory_leaf
    ON lit_region (trajectory_id, (path -> -1 ->> 'id'))
    WHERE trajectory_id IS NOT NULL;
CREATE UNIQUE INDEX idx_lit_region_footprint_leaf
    ON lit_region (footprint_id, (path -> -1 ->> 'id'))
    WHERE footprint_id IS NOT NULL;
CREATE INDEX idx_lit_region_year ON lit_region (record_year);
CREATE INDEX idx_lit_region_time ON lit_region ("time");

WITH footprint_leaves AS (
    SELECT f.footprint_id,
           leaf.value ->> 'id' AS leaf_id,
           (
               SELECT jsonb_agg(node.value ORDER BY node.ordinal)
               FROM jsonb_array_elements(f.region_path) WITH ORDINALITY AS node(value, ordinal)
               WHERE node.ordinal <= leaf.ordinal
           ) AS path,
           COALESCE(f.visit_date::timestamp AT TIME ZONE 'Asia/Shanghai', f.created_at) AS visited_at
    FROM footprint f
    CROSS JOIN LATERAL (
        SELECT value, ordinal
        FROM jsonb_array_elements(f.region_path) WITH ORDINALITY AS node(value, ordinal)
        WHERE COALESCE((value ->> 'level')::integer, 0) > 0
          AND value ? 'id'
        ORDER BY ordinal DESC
        LIMIT 1
    ) leaf
    WHERE jsonb_typeof(f.region_path) = 'array'
      AND f.region_path <> '[]'::jsonb
)
INSERT INTO lit_region (footprint_id, path, "time")
SELECT footprint_id, path, visited_at
FROM footprint_leaves
WHERE path IS NOT NULL
ON CONFLICT DO NOTHING;

COMMIT;
