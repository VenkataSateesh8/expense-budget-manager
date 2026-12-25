"""Exceptions raised by the service layer."""


class AppError(Exception):
    status = 400
    title = "Request failed"

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class ValidationError(AppError):
    title = "Invalid input"

    def __init__(self, errors):
        """errors: {field_name: message}"""
        super().__init__(" ".join(errors.values()))
        self.errors = errors


class NotFoundError(AppError):
    status = 404
    title = "Not found"


class ConflictError(AppError):
    status = 409
    title = "Conflict"
