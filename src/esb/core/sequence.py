"""Ordered execution of mediators."""

from esb.core.mediator import Mediator
from esb.core.message import Message


class Sequence:
    """Run mediators one after another.

    The message returned by each mediator is the input of the next one.
    An exception from a mediator stops the sequence and propagates to the caller.
    """

    def __init__(self, mediators: list[Mediator]) -> None:
        self.mediators = list(mediators)

    def execute(self, message: Message) -> Message:
        """Pass ``message`` through every mediator in registration order."""
        current = message
        for mediator in self.mediators:
            current = mediator.mediate(current)
        return current
