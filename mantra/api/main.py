from fastapi import FastAPI

app = FastAPI(title="Mantra")

@app.get("/health")
def health():
    return {"status": "ok"}