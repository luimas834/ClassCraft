"""Field checks shared by several forms.
Each one raises the exact sentence Part 7 prints under that input.
"""

from pydantic import EmailStr, TypeAdapter, ValidationError

# Reuses Pydantic's own address check, but lets us replace the message with
# the one Part 7 prints.
_email_check = TypeAdapter(EmailStr)


def check_email(value: str | None) -> str | None:
    """An address, or None. An empty box counts as "not given"."""
    if value is None or not value.strip():
        return None
    try:
        return _email_check.validate_python(value.strip())
    except ValidationError:
        raise ValueError("This does not look like an email address.") from None


def check_code(value: str) -> str:
    """A short identifier: letters and digits only, stored upper case."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Enter a code.")
    if len(cleaned) > 8 or not cleaned.isalnum():
        raise ValueError("Use 1 to 8 letters or digits.")
    return cleaned.upper()


def check_name(value: str, empty_message: str, limit: int = 100) -> str:
    """A required name, with the sentence this form uses when it is missing."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(empty_message)
    if len(cleaned) > limit:
        raise ValueError(f"Use at most {limit} characters.")
    return cleaned
