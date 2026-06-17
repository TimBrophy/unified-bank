"""FastAPI Backend for Elastic Demo Starter.

This backend acts as a proxy between the frontend and Elastic Agent Builder,
keeping API keys secure while enabling SSE streaming.

Architecture:
Frontend (Vite/React) <-> Backend (FastAPI) <-> Elastic Agent Builder (Kibana)
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .agno.routes import router as agno_v2_router
from .config import settings
from .otel import init_otel
from .routes.a2a import router as a2a_router
from .routes.agent import router as agent_router
from .routes.agent_management import router as agent_management_router
from .routes.agno_demo import router as agno_router
from .routes.analytics import router as analytics_router
from .routes.audit import router as audit_router
from .routes.branding import router as branding_router
from .routes.geo_search import router as geo_search_router
from .routes.context import router as context_router
from .routes.intent import router as intent_router
from .routes.mcp import router as mcp_router
from .routes.search import router as search_router
from .routes.search_fields import router as search_fields_router
from .routes.search_simple import router as search_simple_router
from .routes.profiles import router as profiles_router
from .routes.tracking import router as tracking_router
from .routes.voice import router as voice_router
from .routes.visual_search import router as visual_search_router
from .routes.workflows import router as workflows_router
from .routes.access import router as access_router
from .routes.monitoring import router as monitoring_router

logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Elastic Agent API",
    description="Backend proxy for Elastic Agent Builder",
    version="1.0.0",
)

# Validate configuration on startup
try:
    settings.validate()
except ValueError as e:
    logger.warning(f"Configuration warning: {e}")

# Initialize OpenTelemetry FIRST (before other middleware)
# This ensures proper traceparent header extraction for distributed tracing
# See: hive-mind/patterns/observability/OTEL_DISTRIBUTED_TRACING.md
init_otel(app)

# Configure CORS for frontend access (after OTel)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(agent_router)
app.include_router(agent_management_router)
app.include_router(audit_router)
app.include_router(branding_router)
app.include_router(mcp_router)
app.include_router(a2a_router)
app.include_router(agno_router, prefix="/api/agno", tags=["Agno (Legacy)"])
app.include_router(agno_v2_router, prefix="/api/agno/v2", tags=["Agno V2 (Framework)"])

# Search & Analytics routes (requires Elasticsearch connection)
app.include_router(geo_search_router)
app.include_router(visual_search_router, prefix="/api/visual-search", tags=["visual-search"])
app.include_router(search_simple_router)
app.include_router(search_router)
app.include_router(search_fields_router)
app.include_router(intent_router)
app.include_router(context_router)
app.include_router(analytics_router)
app.include_router(profiles_router)
app.include_router(tracking_router)

# Voice (requires Google Cloud TTS credentials — optional)
app.include_router(voice_router)

# Workflows (requires Kibana Workflows feature enabled)
app.include_router(workflows_router)

# Demo access control + monitoring console example (JSON fixtures)
app.include_router(access_router)
app.include_router(monitoring_router)


@app.get("/")
async def root():
    """Root endpoint - basic API info."""
    return {
        "name": "Elastic Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/agent/health",
    }


@app.get("/health")
async def health():
    """Global health check with config and connectivity validation."""
    checks = {"status": "ok"}

    # Config check
    config_ok = bool(settings.ELASTICSEARCH_URL and settings.ELASTIC_API_KEY)
    checks["config"] = "ok" if config_ok else "missing"

    # ES connectivity (only if configured)
    if config_ok:
        try:
            from elasticsearch import Elasticsearch

            es = Elasticsearch(
                settings.ELASTICSEARCH_URL,
                api_key=settings.ELASTIC_API_KEY,
                request_timeout=3,
            )
            es.info()
            checks["elasticsearch"] = "ok"
        except Exception:
            checks["elasticsearch"] = "unreachable"

    if all(v == "ok" for v in checks.values()):
        checks["status"] = "ok"
    else:
        checks["status"] = "degraded"

    return checks


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
