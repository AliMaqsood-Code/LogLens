from fastapi import FastAPI

from app.routes import analysis

app = FastAPI(title="LogLens", version="0.1.0")
app.include_router(analysis.router)


@app.get("/health")
def health():
    return {"status": "ok"}