from backend.core.security_headers import SecurityHeadersMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from backend.core.request_size import RequestBodyLimitMiddleware
from backend.core.rate_limit import limiter
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from backend.core.config import settings
from backend.database.connection import Base, engine
from backend.models import User, Scan
from backend.routes.health import router as health_router
from backend.routes.auth import router as auth_router
from backend.routes.scam import router as scam_router
from backend.routes.url import router as url_router
from backend.routes.qr import router as qr_router
from backend.routes.social import router as social_router
from backend.routes.risk import router as risk_router
from backend.routes.transaction import router as transaction_router
from backend.routes.history import router as history_router
from backend.routes.dashboard import router as dashboard_router
from backend.routes.multilingual_review import router as multilingual_review_router

FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    try:
        yield
    finally:
        engine.dispose()

IS_PRODUCTION = settings.ENVIRONMENT.lower() == "production"

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered financial scam detection platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json"
)

# Register rate limiter
app.state.limiter = limiter

# Handle rate-limit errors
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

# Request body limit: 6 MB
app.add_middleware(RequestBodyLimitMiddleware, max_body_size=6 * 1024 * 1024)

# Security headers must wrap the request-size middleware
app.add_middleware(SecurityHeadersMiddleware)
# API routes
app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(scam_router, prefix="/api")
app.include_router(url_router, prefix="/api")
app.include_router(qr_router, prefix="/api")
app.include_router(social_router, prefix="/api")
app.include_router(risk_router, prefix="/api")
app.include_router(transaction_router, prefix="/api")
app.include_router(history_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(multilingual_review_router, prefix="/api")

@app.get("/")
def home():
    return {
        "message": "Welcome to FT-02 Financial Scam Prevention Assistant",
        "status": "running",
        "version": "1.0.0"
    }

# Serve frontend files at /frontend/
app.mount(
    "/frontend",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="frontend"
)
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )