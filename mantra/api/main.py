import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse

from mantra import jobs
from mantra.config import settings
from mantra.db import init_db
from mantra.strava import client

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Mantra", lifespan=lifespan)

@app.get("/health")
def health():
    return {"status": "ok"}

# Auth Endpoints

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

# Webhook Endpoints

@app.get("/webhook")
def webhook_verify(request: Request):
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == settings.strava_verify_token and challenge:
        return {"hub.challenge": challenge}
    raise HTTPException(status_code=403, detail="Verification failed")

@app.post("/webhook")
async def webhook_event(request: Request):
    payload = await request.json()
    logger.info("Strava Webhook Recieved: %s", payload)

    if payload.get("object_type") == "activity":
        jobs.enqueue_activity_event(payload)
        logger.info("Enqueued activty %s (%s)", payload["object_id"], payload["aspect_type"])

    return {"Status": "Received"}