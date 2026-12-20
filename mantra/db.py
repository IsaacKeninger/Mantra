import psycopg
from psycopg.rows import dict_row

from mantra.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS tokens (
    athlete_id    BIGINT PRIMARY KEY,
    access_token  TEXT NOT NULL,
    refresh_token TEXT NOT NULL,
    expires_at    TIMESTAMPTZ NOT NULL,
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS processed_events (
    activity_id  BIGINT NOT NULL,
    aspect_type  TEXT   NOT NULL,
    event_time   BIGINT NOT NULL,
    status       TEXT   NOT NULL DEFAULT 'processing',
    claimed_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (activity_id, aspect_type, event_time)
);

CREATE TABLE IF NOT EXISTS activities (
    strava_id         BIGINT PRIMARY KEY,
    athlete_id        BIGINT NOT NULL,
    name              TEXT,
    type              TEXT,
    start_date        TIMESTAMPTZ,
    distance_m        DOUBLE PRECISION,
    moving_time_s     INTEGER,
    average_speed     DOUBLE PRECISION,
    average_heartrate DOUBLE PRECISION,
    raw               JSONB NOT NULL,
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""

def get_conn() -> psycopg.Connection:
    return psycopg.connect(settings.database_url, row_factory=dict_row)

def init_db() -> None:
    with get_conn() as conn:
        conn.execute(SCHEMA)