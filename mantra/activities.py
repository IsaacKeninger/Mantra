from psycopg.types.json import Jsonb

from mantra.db import get_conn


def save_activity(a: dict) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO activities
                (strava_id, athlete_id, name, type, start_date, distance_m,
                 moving_time_s, average_speed, average_heartrate, raw)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (strava_id) DO UPDATE SET
                name = EXCLUDED.name,
                type = EXCLUDED.type,
                start_date = EXCLUDED.start_date,
                distance_m = EXCLUDED.distance_m,
                moving_time_s = EXCLUDED.moving_time_s,
                average_speed = EXCLUDED.average_speed,
                average_heartrate = EXCLUDED.average_heartrate,
                raw = EXCLUDED.raw,
                updated_at = now()
            """,
            (
                a["id"],
                a["athlete"]["id"],
                a.get("name"),
                a.get("type"),
                a.get("start_date"),
                a.get("distance"),
                a.get("moving_time"),
                a.get("average_speed"),
                a.get("average_heartrate"),
                Jsonb(a),
            ),
        )

def delete_activity(strava_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM activites WHERE strava_id = %s", (strava_id,))