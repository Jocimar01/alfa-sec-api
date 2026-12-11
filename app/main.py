from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.config import settings
from app.database import SessionLocal, init_db
from app.limiter import limiter
from app.routers import assets, auth, controls, evidences, reports, risks, tracking
from app.seed import seed_all


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="API da UC01488 — segurança da informação no processo de pagamentos da ALFA Manufacturing, Lda.",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS "fino": só os métodos e cabeçalhos realmente usados pela API, nunca "*" em produção.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(assets.router)
app.include_router(risks.router)
app.include_router(controls.router)
app.include_router(evidences.router)
app.include_router(tracking.router)
app.include_router(reports.router)
app.include_router(reports.audit_router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}
