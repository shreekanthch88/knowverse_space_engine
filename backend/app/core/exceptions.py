"""Domain exceptions and consistent FastAPI error handlers."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.core.logging import get_logger
from backend.app.schemas.common import ErrorDetail, ErrorResponse

logger = get_logger("errors")


class KnowverseError(Exception):
    """Base application exception with a structured error code and HTTP status."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "KNOWVERSE_ERROR",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: list[ErrorDetail] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or []


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def _error_payload(
    *,
    code: str,
    message: str,
    request_id: str | None = None,
    details: list[ErrorDetail] | None = None,
) -> dict[str, Any]:
    response = ErrorResponse(
        code=code,
        message=message,
        request_id=request_id,
        details=details or [],
    )
    return response.model_dump(mode="json")


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent JSON error handlers to the FastAPI application."""

    @app.exception_handler(KnowverseError)
    async def knowverse_error_handler(request: Request, exc: KnowverseError) -> JSONResponse:
        req_id = _request_id(request)
        logger.warning(
            "Application error code=%s status=%s request_id=%s message=%s",
            exc.code,
            exc.status_code,
            req_id,
            exc.message,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(
                code=exc.code,
                message=exc.message,
                request_id=req_id,
                details=exc.details,
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        req_id = _request_id(request)
        logger.warning(
            "HTTP error status=%s path=%s request_id=%s detail=%s",
            exc.status_code,
            request.url.path,
            req_id,
            exc.detail,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(
                code=f"HTTP_{exc.status_code}",
                message=str(exc.detail),
                request_id=req_id,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        req_id = _request_id(request)
        details = [
            ErrorDetail(
                field=".".join(str(part) for part in err.get("loc", ())),
                issue=str(err.get("msg", "Invalid input")),
            )
            for err in exc.errors()
        ]
        logger.warning(
            "Validation error path=%s request_id=%s count=%d",
            request.url.path,
            req_id,
            len(details),
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=_error_payload(
                code="VALIDATION_ERROR",
                message="Request validation failed.",
                request_id=req_id,
                details=details,
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        req_id = _request_id(request)
        logger.exception(
            "Unhandled server error path=%s request_id=%s",
            request.url.path,
            req_id,
            exc_info=exc,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_payload(
                code="INTERNAL_SERVER_ERROR",
                message="An unexpected internal error occurred.",
                request_id=req_id,
            ),
        )
