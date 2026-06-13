from fastapi import FastAPI, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from backend.database.base import init_db
from backend.api.auth.routes import router as auth_router
from backend.api.monitoring.routes import router as monitoring_router
from backend.api.analytics.routes import router as analytics_router
from backend.api.websocket import websocket_endpoint
from backend.core.config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.APP_NAME, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/api")
app.include_router(monitoring_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")

# WebSocket endpoint
app.websocket("/ws")(websocket_endpoint)

@app.on_event("startup")
def startup():
    init_db()
    logger.info("✓ CyberShield AI started (Phases 0-10 ready)")
    logger.info("  - Auth: register, login, profile")
    logger.info("  - Monitoring: /monitor/start, /stop, /status")
    logger.info("  - WebSocket: ws://localhost:8000/ws?token=JWT")
    logger.info("  - Services: moderation, severity, conversation_risk, offender_tracking, emergency")

@app.get("/health")
def health():
    return {"success": True, "message": "Running", "data": {}}

# Phase 11 & 12 routes to be added:
# - GET /api/analytics/overview
# - GET /api/analytics/trends
# - GET /api/alerts
# - GET /api/conversations
# - GET /api/offenders
