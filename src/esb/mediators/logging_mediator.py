"""Mediator that records incoming messages."""

import logging

from esb.core.mediator import Mediator
from esb.core.message import Message

logger = logging.getLogger(__name__)


class LoggingMediator(Mediator):
    """Write the incoming message to the ESB log and leave it unchanged."""

    def mediate(self, message: Message) -> Message:
        logger.info("Incoming message: %s", message.to_dict())
        return message
