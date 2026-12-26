"""Shared mediator interface."""

from abc import ABC, abstractmethod

from esb.core.message import Message


class Mediator(ABC):
    """One processing step in a sequence.

    A mediator receives a message and returns the message that the next
    mediator should see. Implementations may update the message in place
    and return it, or return a new message.
    """

    @abstractmethod
    def mediate(self, message: Message) -> Message:
        """Process ``message`` and return the result."""
