from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse

from mantra.db import init_db
from mantra.strava import client


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Mantra", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/auth/login")
def auth_login():
    return RedirectResponse(client.build_login_url())


@app.get("/auth/callback")
def auth_callback(code: str | None = None, error: str | None = None):
    if error or not code:
        raise HTTPException(status_code=400, detail=f"Strava authorization failed: {error}")
    data = client.exchange_code(code)
    athlete_id = data["athlete"]["id"]
    client.save_tokens(athlete_id, data)
    return {"status": "connected", "athlete_id": athlete_id}