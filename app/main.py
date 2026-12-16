import logging
from http import HTTPStatus

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

from app.database import get_db
from app.exceptions import AppError
from app.routes import router
from app.schemas import ErrorResponse, HealthResponse


logger = logging.getLogger(__name__)


app = FastAPI(
    title="Travel Agency API",
    description="Система обработки заявок на тур",
    version="1.0.0",
    responses={
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)


app.include_router(router)


@app.exception_handler(AppError)
async def app_error_handler(
    request: Request,
    exc: AppError,
):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error,
            "detail": exc.detail,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
):
    details = []

    for error in exc.errors():
        field = ".".join(
            str(part) for part in error["loc"]
        )

        details.append(
            f"{field}: {error['msg']}"
        )

    return JSONResponse(
        status_code=422,
        content={
            "error": "validation_error",
            "detail": "; ".join(details),
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(
    request: Request,
    exc: StarletteHTTPException,
):
    try:
        error_code = HTTPStatus(
            exc.status_code
        ).name.lower()
    except ValueError:
        error_code = "http_error"

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": error_code,
            "detail": str(exc.detail),
        },
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(
    request: Request,
    exc: Exception,
):
    logger.error(
        "Unexpected application error",
        exc_info=exc,
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "detail": "Внутренняя ошибка сервера",
        },
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    responses={
        503: {"model": ErrorResponse},
    },
)
def health(
    db: Session = Depends(get_db),
):
    try:
        db.execute(text("SELECT 1"))

    except SQLAlchemyError as exc:
        raise AppError(
            503,
            "database_unavailable",
            "База данных недоступна",
        ) from exc

    return {
        "status": "ok",
        "db": "ok",
    }