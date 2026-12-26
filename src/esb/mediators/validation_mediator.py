"""Mediator that checks required payload fields."""

from esb.core.mediator import Mediator
from esb.core.message import Message


class ValidationError(ValueError):
    """Raised when a message is missing data the service requires."""

    def __init__(self, missing_fields: list[str]) -> None:
        self.missing_fields = list(missing_fields)
        names = ", ".join(self.missing_fields)
        super().__init__(f"Missing required fields: {names}")


class ValidationMediator(Mediator):
    """Reject a message that does not contain every required field.

    A field is missing when it is absent, null, or an empty string.
    Numeric zero is accepted.
    """

    def __init__(self, required_fields: list[str]) -> None:
        self.required_fields = list(required_fields)

    def mediate(self, message: Message) -> Message:
        missing = [
            field
            for field in self.required_fields
            if field not in message.payload
            or message.payload[field] is None
            or message.payload[field] == ""
        ]
        if missing:
            raise ValidationError(missing)
        return message
