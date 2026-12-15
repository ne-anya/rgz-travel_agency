class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        error: str,
        detail: str,
    ):
        self.status_code = status_code
        self.error = error
        self.detail = detail

        super().__init__(detail)


class RequestNotFound(AppError):
    def __init__(self):
        super().__init__(
            404,
            "not_found",
            "Заявка не найдена",
        )


class Forbidden(AppError):
    def __init__(self):
        super().__init__(
            403,
            "forbidden",
            "Роль не имеет права выполнять это действие",
        )


class InvalidAction(AppError):
    def __init__(self):
        super().__init__(
            409,
            "invalid_action",
            "Действие недопустимо в текущем состоянии",
        )


class ConditionNotMet(AppError):
    def __init__(self, detail: str):
        super().__init__(
            422,
            "condition_not_met",
            detail,
        )