from fastapi import FastAPI
from app.api.health import router as health_router
from app.api.incidents import router as incidents_router
from app.api.alerts import router as alerts_router
from app.api.investigations import router as investigations_router
import app.api.simulator as simulator


APP_TITLE = "Incident Command Center"
APP_DESC = "AI-Powered Incident Investigation & Root Cause Analysis (RCA) Platform"
PREFIX = "/api/v1"
ROOT = "/"


app = FastAPI(title=APP_TITLE, description=APP_DESC, version="1.0.0")

app.include_router(health_router, prefix=PREFIX)
app.include_router(incidents_router, prefix=PREFIX)
app.include_router(alerts_router, prefix=PREFIX)
app.include_router(investigations_router, prefix=PREFIX)
app.include_router(simulator.router, prefix=PREFIX)


@app.get(ROOT, tags=["Health"])
def root():
    return {"application": APP_TITLE, "status": "running", "docs": "/docs", "note": APP_DESC}
