"""One shape for every error the API returns.
Part 3.2 fixes the JSON; nothing else in the app may invent its own error body.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

# The message shown above a form when single fields carry their own messages.
FIELDS_MESSAGE = "Please fix the marked fields."


class AppError(Exception):
    """An error we meant to send: a known code, a readable sentence, and fields.

    `fields` maps a field name to its own message, so a form can mark the
    offending input. It stays empty for errors that belong to no single field.
    `extra` carries the few answers that need more than a sentence, such as
    the list of findings behind a `check_failed`.
    """

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        fields: dict[str, str] | None = None,
        extra: dict[str, object] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields or {}
        self.extra = extra or {}


def error_body(
    code: str,
    message: str,
    fields: dict[str, str] | None = None,
    extra: dict[str, object] | None = None,
) -> dict:
    """Build the body of Part 3.2. `fields` is left out when it is empty."""
    error: dict[str, object] = {"code": code, "message": message}
    if fields:
        error["fields"] = fields
    if extra:
        error.update(extra)
    return {"error": error}


def not_authenticated() -> AppError:
    """401: there is no usable session cookie."""
    return AppError(401, "not_authenticated", "Please sign in.")


def forbidden(message: str = "You may not do this.", code: str = "forbidden") -> AppError:
    """403: the caller is signed in but the role does not allow this."""
    return AppError(403, code, message)


def not_found(message: str = "This was not found.") -> AppError:
    """404: the row the path asks for does not exist."""
    return AppError(404, "not_found", message)


def conflict(
    message: str, fields: dict[str, str] | None = None, code: str = "conflict"
) -> AppError:
    """409: the request fights with data that is already stored."""
    return AppError(409, code, message, fields)


def in_use(message: str) -> AppError:
    """409: the row is referenced somewhere else, so it cannot be deleted."""
    return AppError(409, "in_use", message)


def validation_error(fields: dict[str, str], message: str = FIELDS_MESSAGE) -> AppError:
    """422: the body was readable but a value is not allowed."""
    return AppError(422, "validation_error", message, fields)


def field_message(message: str) -> str:
    """Strip the wrapper Pydantic puts in front of our own sentences.

    A validator that raises ValueError("Use at least 10 characters.") is
    reported as "Value error, Use at least 10 characters.". The committee
    should read the sentence we wrote, not Pydantic's prefix.
    """
    prefix = "Value error, "
    return message[len(prefix) :] if message.startswith(prefix) else message


def field_name(location: tuple) -> str:
    """Turn Pydantic's location tuple into the field name a form knows.

    Pydantic reports ("body", "email"); the form only knows "email". Nested
    parts are joined with a dot so the frontend can still find them.
    """
    parts = [str(part) for part in location if part not in ("body", "query", "path")]
    return ".".join(parts) if parts else "_"


def install_error_handlers(app: FastAPI) -> None:
    """Teach the application to answer every failure in the shape of Part 3.2."""

    @app.exception_handler(AppError)
    def handle_app_error(request: Request, error: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=error.status,
            content=error_body(error.code, error.message, error.fields, error.extra),
        )

    @app.exception_handler(RequestValidationError)
    def handle_validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
        # Keep the first message per field: a form shows one line under an input.
        fields: dict[str, str] = {}
        for item in error.errors():
            name = field_name(item.get("loc", ()))
            message = field_message(item.get("msg", "This value is not allowed."))
            fields.setdefault(name, message)
        return JSONResponse(
            status_code=422,
            content=error_body("validation_error", FIELDS_MESSAGE, fields),
        )

    @app.exception_handler(Exception)
    def handle_unknown_error(request: Request, error: Exception) -> JSONResponse:
        # The real reason goes to the log, never to the caller: it can name
        # tables, file paths or values that the caller may not see.
        logger.exception("Unhandled error while answering %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content=error_body("server_error", "Something went wrong. Please try again."),
        )
