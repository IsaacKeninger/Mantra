from mantra.db import get_conn

STALE_AFTER_SECONDS = 120


def claim_event(activity_id: int, aspect_type: str, event_time: int) -> str:
    # Returns 'New, duplicate, or in progress'
    with get_conn() as conn:
        inserted = conn.execute(
            """
            INSERT INTO processed_events (activity_id, aspect_type, event_time)
            VALUES (%s, %s, %s)
            ON CONFLICT DO NOTHING
            RETURNING 1
            """,
            (activity_id, aspect_type, event_time),
        ).fetchone()
        if inserted:
            return "new"

        row = conn.execute(
            """
            SELECT status, claimed_at < now() - make_interval(secs => %s) AS stale
            FROM processed_events
            WHERE activity_id = %s AND aspect_type = %s AND event_time = %s
            """,                
            (STALE_AFTER_SECONDS, activity_id, aspect_type, event_time),
            ).fetchone()

        if row["status"] == "done":
            return "duplicate"
        if row["stale"]:
            # A worker claimed this and likely crashed.
            conn.execute(
                """
                UPDATE processed_events SET claimed_at = now()
                WHERE activity_id = %s AND aspect_type = %s AND event_time = %s
                """,
                (activity_id, aspect_type, event_time),
            )
            return "new"
        return "in_progress"

def release_claim(activity_id: int, aspect_type: str, event_time: int) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            DELETE FROM processed_events
            WHERE activity_id = %s AND aspect_type = %s AND event_time = %s
              AND status = 'processing'
            """,
            (activity_id, aspect_type, event_time),
        )
def mark_done(activity_id: int, aspect_type: str, event_time: int) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE processed_events SET status = 'done'
            WHERE activity_id = %s AND aspect_type = %s AND event_time = %s
            """,
            (activity_id, aspect_type, event_time),
        )        

