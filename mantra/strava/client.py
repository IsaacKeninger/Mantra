from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from mantra.config import settings
from mantra.db import get_conn

AUTH_URL = "https://www.strava.com/oauth/authorize"
TOKEN_URL = "https://www.strava.com/oauth/token"


class ActivityNotFound(Exception):
    pass

def build_login_url() -> str:
    params = {
        "client_id": settings.strava_client_id,
        "redirect_uri": settings.strava_redirect_uri,
        "response_type": "code",
        "approval_prompt": "auto",
        "scope": "read,activity:read_all",
    }
    return f"{AUTH_URL}?{urlencode(params)}"

def exchange_code(code: str) -> dict:
    resp = httpx.post(
        TOKEN_URL,
        data={
            "client_id": settings.strava_client_id,
            "client_secret": settings.strava_client_secret,
            "code": code,
            "grant_type": "authorization_code",
        },
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()

def refresh_tokens(refresh_token:str) -> dict:
    resp = httpx.post(
        TOKEN_URL,
        data={
            "client_id": settings.strava_client_id,
            "client_secret": settings.strava_client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        },
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()

def save_tokens(athlete_id: int, data:dict) -> None:
    expires_at = datetime.fromtimestamp(data["expires_at"], tz=timezone.utc)
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO tokens (athlete_id, access_token, refresh_token, expires_at)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (athlete_id) DO UPDATE SET
                access_token  = EXCLUDED.access_token,
                refresh_token = EXCLUDED.refresh_token,
                expires_at    = EXCLUDED.expires_at,
                updated_at    = now()
            """,
            (athlete_id, data["access_token"], data["refresh_token"], expires_at),
        )

def get_valid_access_token() -> str:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM tokens LIMIT 1").fetchone()

    if row is None:
        raise RuntimeError("No Strava Tokens stored. Visit /auth/login first.")

    if row["expires_at"] - timedelta(minutes=5) <= datetime.now(timezone.utc):
        data = refresh_tokens(row["refresh_token"])
        save_tokens(row["athlete_id"], data)
        return data["access_token"]
    
    return row["access_token"]

def get_activity(activity_id: int) -> dict:
    token = get_valid_access_token()
    resp = httpx.get(
        f"https://www.strava.com/api/v3/activities/{activity_id}",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    if resp.status_code == 404:
        raise ActivityNotFound(activity_id)
    resp.raise_for_status()
    return resp.json()