from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.action_data import TourData, parse_data
from app.enums import Action, Role, Status
from app.exceptions import (
    ConditionNotMet,
    Forbidden,
    InvalidAction,
    RequestNotFound,
)
from app.models import TourRequest, TourRequestHistory
from app.states import get_state


def validate_actor(role, actor):
    try:
        role = Role(role)
    except ValueError as exc:
        raise Forbidden() from exc

    if (
        not isinstance(actor, str)
        or not actor.strip()
        or len(actor) > 200
    ):
        raise ConditionNotMet(
            "Некорректное имя исполнителя"
        )

    return role


def add_history(
    db,
    request,
    action,
    from_status,
    role,
    actor,
    comment=None,
):
    history = TourRequestHistory(
        request_id=request.id,
        action=action.value,
        from_status=from_status,
        to_status=request.status,
        actor_role=role.value,
        actor=actor,
        comment=comment,
    )

    db.add(history)


def create_application(
    db: Session,
    role,
    actor,
    data,
    comment=None,
):
    role = validate_actor(role, actor)

    if role != Role.CLIENT:
        raise Forbidden()

    validated = parse_data(TourData, data)

    with db.begin():
        request = TourRequest(
            **validated.model_dump(),
            status=Status.DRAFT.value,
        )

        db.add(request)
        db.flush()

        add_history(
            db=db,
            request=request,
            action=Action.CREATE_APPLICATION,
            from_status=None,
            role=role,
            actor=actor,
            comment=comment,
        )

    return request


def get_application(db: Session, request_id):
    request = db.get(TourRequest, request_id)

    if request is None:
        raise RequestNotFound()

    return request


def get_available_actions(
    db: Session,
    request_id,
    role,
):
    try:
        role = Role(role)
    except ValueError as exc:
        raise Forbidden() from exc

    request = get_application(db, request_id)

    state = get_state(request.status)

    return state.get_allowed_actions(role)


def execute_action(
    db: Session,
    request_id,
    action,
    role,
    actor,
    data=None,
    comment=None,
):
    role = validate_actor(role, actor)

    if data is None:
        data = {}

    with db.begin():
        request = db.get(
            TourRequest,
            request_id,
            populate_existing=True,
            with_for_update=True,
        )

        if request is None:
            raise RequestNotFound()

        try:
            action = Action(action)
        except ValueError as exc:
            raise InvalidAction() from exc

        from_status = request.status

        state = get_state(request.status)

        state.execute(
            request=request,
            action=action,
            role=role,
            data=data,
        )

        request.updated_at = datetime.now(timezone.utc)

        add_history(
            db=db,
            request=request,
            action=action,
            from_status=from_status,
            role=role,
            actor=actor,
            comment=comment,
        )

    return request