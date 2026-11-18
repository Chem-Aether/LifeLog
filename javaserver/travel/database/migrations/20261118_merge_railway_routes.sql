BEGIN;

ALTER TABLE trajectory
    ALTER COLUMN route_geometry TYPE geometry(MultiLineString, 4326)
    USING CASE
        WHEN route_geometry IS NULL THEN NULL
        ELSE ST_Multi(ST_Force2D(route_geometry))
    END;

ALTER TABLE train_record ADD COLUMN trajectory_id BIGINT;

UPDATE train_record
SET trajectory_id = nextval(pg_get_serial_sequence('trajectory', 'trajectory_id')::regclass);

INSERT INTO trajectory (
    trajectory_id,
    name,
    activity_type,
    started_at,
    ended_at,
    route_geometry,
    point_count
)
SELECT
    train_id.trajectory_id,
    CONCAT(train_id.train_no, ' ', train_id.start_station_name, ' - ', train_id.end_station_name),
    'train',
    train_id.departure_time AT TIME ZONE 'Asia/Shanghai',
    train_id.arrival_time AT TIME ZONE 'Asia/Shanghai',
    CASE
        WHEN train_id.route_geometry IS NULL THEN NULL
        ELSE ST_Multi(ST_Force2D(train_id.route_geometry))
    END,
    0
FROM (
    SELECT train_id, trajectory_id, train_no, start_station_name, end_station_name,
           departure_time, arrival_time, route_geometry
    FROM train_record
) AS train_id;

ALTER TABLE train_record ALTER COLUMN trajectory_id SET NOT NULL;
ALTER TABLE train_record
    ADD CONSTRAINT uq_train_record_trajectory UNIQUE (trajectory_id),
    ADD CONSTRAINT fk_train_record_trajectory FOREIGN KEY (trajectory_id)
        REFERENCES trajectory (trajectory_id) ON DELETE RESTRICT;

DROP INDEX IF EXISTS idx_train_route_geometry;
ALTER TABLE train_record DROP COLUMN route_geometry;
ALTER TABLE train_waypoint DROP COLUMN arrival_time;
ALTER TABLE train_waypoint DROP COLUMN departure_time;

COMMIT;
