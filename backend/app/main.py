"""Local FastAPI entry point for the academic prototype."""

import logging
import traceback
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ai_engine.speech.audio_decoding import MAX_UPLOAD_BYTES
from backend.app.api.routes.assessment import router as assessment_router
from backend.app.api.routes.auth import router as auth_router
from backend.app.api.routes.models import router as models_router
from backend.app.api.routes.workspace import router as workspace_router
from backend.app.config import (
    ALLOWED_HOSTS,
    APP_VERSION,
    FRONTEND_ORIGINS,
    LOG_LEVEL,
)
from backend.app.database.init_db import init_db
from backend.app.schemas.assessment import HealthResponse
from backend.app.security.encryption import DecryptionError
from backend.app.security.permissions import get_current_user
from backend.app.services import model_service
from backend.app.services.case_service import (
    CaseNotFoundError,
    ReviewConflictError,
)


logging.basicConfig(
    level=LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# Room for the multipart fields around the largest accepted audio file.
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield
    model_service.worker.stop()


app = FastAPI(
    title="Sahaara API",
    description=(
        "Academic support and case-review prototype using fictional examples "
        "only. It is not a clinical diagnostic or safety decision tool."
    ),
    version=APP_VERSION,
    lifespan=lifespan,
)


@app.middleware("http")
async def guard_requests(request: Request, call_next):
    """Apply request limits and turn unexpected errors into JSON."""
    origin = request.headers.get("origin")
    own_origin = f"{request.url.scheme}://{request.url.netloc}"
    foreign = origin not in {*FRONTEND_ORIGINS, own_origin}
    if request.method not in {"GET", "HEAD", "OPTIONS"} and (
        # Tools such as curl send neither header; they hold no cookie to abuse.
        foreign if origin else request.headers.get("sec-fetch-site") == "cross-site"
    ):
        # CORS hides responses but does not stop a form post from another site.
        return JSONResponse({"detail": "Origin not allowed"}, status_code=403)

    if "transfer-encoding" in request.headers:
        # A chunked body has no declared size, so the limit could not apply.
        return JSONResponse({"detail": "Content-Length is required"}, status_code=411)
    length = request.headers.get("content-length", "0")
    if not length.isdigit() or int(length) > MAX_REQUEST_BYTES:
        return JSONResponse({"detail": "Request is too large"}, status_code=413)

    try:
        response = await call_next(request)
    except Exception as error:
        # Messages can quote submitted text, so log only the type and location.
        logger.error(
            "Unhandled %s on %s\n%s",
            type(error).__name__,
            request.url.path,
            "".join(traceback.format_tb(error.__traceback__)),
        )
        response = JSONResponse(
            {"detail": "Internal server error"}, status_code=500
        )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


# Allow only the local frontend to call the API from a browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,  # The browser must send the session cookie.
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(
    _: Request, error: RequestValidationError
) -> JSONResponse:
    """Keep FastAPI's error shape but never echo the submitted text back."""
    return JSONResponse(
        {
            "detail": [
                {"type": item["type"], "loc": item["loc"], "msg": item["msg"]}
                for item in error.errors()
            ]
        },
        status_code=422,
    )


@app.exception_handler(CaseNotFoundError)
async def handle_missing_case(_: Request, __: CaseNotFoundError) -> JSONResponse:
    return JSONResponse({"detail": "Case not found"}, status_code=404)


@app.exception_handler(ReviewConflictError)
async def handle_review_conflict(
    _: Request, error: ReviewConflictError
) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=409)


@app.exception_handler(DecryptionError)
async def handle_unreadable_data(_: Request, error: DecryptionError) -> JSONResponse:
    logger.error("Stored data could not be decrypted: %s", error)
    return JSONResponse(
        {
            "detail": "This record could not be decrypted. It may be damaged, or "
            "the encryption key may have changed. Nothing was modified."
        },
        status_code=500,
    )


# Register routes
signed_in = [Depends(get_current_user)]
app.include_router(auth_router, prefix="/api/v1")
app.include_router(assessment_router, prefix="/api/v1", dependencies=signed_in)
app.include_router(workspace_router, prefix="/api/v1", dependencies=signed_in)
app.include_router(models_router, prefix="/api/v1", dependencies=signed_in)


# Health check endpoint
@app.get("/health", response_model=HealthResponse, tags=["health"])
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        data_mode="synthetic_only",
        human_review_required=True,
    )
