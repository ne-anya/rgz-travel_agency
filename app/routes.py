from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.enums import Status
from app.exceptions import ConditionNotMet
from app.models import TourRequest, TourRequestHistory
from app.schemas import (
    ActionRequest,
    CreateApplicationRequest,
    HistoryResponse,
    TourRequestListResponse,
    TourRequestResponse,
)
from app.services import (
    create_application,
    execute_action,
    get_application,
    get_available_actions,
)


router = APIRouter(
    prefix="/api/v1/tour-requests",
    tags=["Tour requests"],
)


DbSession = Annotated[Session, Depends(get_db)]
RoleHeader = Annotated[str, Header(alias="X-Role")]
ActorHeader = Annotated[str, Header(alias="X-Actor")]


@router.post(
    "",
    response_model=TourRequestResponse,
    status_code=201,
)
def create_request(
    body: CreateApplicationRequest,
    db: DbSession,
    role: RoleHeader,
    actor: ActorHeader,
):
    return create_application(
        db=db,
        role=role,
        actor=actor,
        data=body.model_dump(exclude={"comment"}),
        comment=body.comment,
    )

def normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value


@router.get(
    "",
    response_model=TourRequestListResponse,
)
def list_requests(
    db: DbSession,
    status: Annotated[
        list[Status] | None, Query()
    ] = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    destination: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    filters = []

    if status:
        filters.append(
            TourRequest.status.in_(
                [item.value for item in status]
            )
        )

    if created_from is not None:
        created_from = normalize_datetime(created_from)

        filters.append(
            TourRequest.created_at >= created_from
        )

    if created_to is not None:
        created_to = normalize_datetime(created_to)

        filters.append(
            TourRequest.created_at <= created_to
        )

    if (
        created_from is not None
        and created_to is not None
        and created_from > created_to
    ):
        raise ConditionNotMet(
            "Начало периода позднее его окончания"
        )

    if destination:
        filters.append(
            TourRequest.destination == destination
        )

    count_query = (
        select(func.count())
        .select_from(TourRequest)
        .where(*filters)
    )

    total = db.scalar(count_query) or 0

    query = (
        select(TourRequest)
        .where(*filters)
        .order_by(
            TourRequest.created_at.desc(),
            TourRequest.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )

    requests = db.scalars(query).all()

    return {
        "items": requests,
        "total": total,
    }


@router.get(
    "/{request_id}",
    response_model=TourRequestResponse,
)
def read_request(
    request_id: UUID,
    db: DbSession,
):
    return get_application(
        db=db,
        request_id=request_id,
    )


@router.get(
    "/{request_id}/actions",
    response_model=list[str],
)
def read_actions(
    request_id: UUID,
    db: DbSession,
    role: RoleHeader,
):
    return get_available_actions(
        db=db,
        request_id=request_id,
        role=role,
    )


@router.post(
    "/{request_id}/actions/{action}",
    response_model=TourRequestResponse,
)
def perform_action(
    request_id: UUID,
    action: str,
    body: ActionRequest,
    db: DbSession,
    role: RoleHeader,
    actor: ActorHeader,
):
    return execute_action(
        db=db,
        request_id=request_id,
        action=action,
        role=role,
        actor=actor,
        data=body.model_dump(
            exclude={"comment"},
            exclude_unset=True,
        ),
        comment=body.comment,
    )


@router.get(
    "/{request_id}/history",
    response_model=list[HistoryResponse],
)
def read_history(
    request_id: UUID,
    db: DbSession,
):
    get_application(
        db=db,
        request_id=request_id,
    )

    query = (
        select(TourRequestHistory)
        .where(
            TourRequestHistory.request_id == request_id
        )
        .order_by(TourRequestHistory.id.asc())
    )

    return db.scalars(query).all()