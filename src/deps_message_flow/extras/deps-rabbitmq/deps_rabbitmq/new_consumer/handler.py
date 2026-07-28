import logging
import os
import signal
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Callable, Generator

from pika.adapters.blocking_connection import BlockingChannel
from pika.spec import Basic, BasicProperties

from deps_message_flow.messaging.common import Message

from .amqp_data import AMQPData
from .dead_letters import DeadLetters

__all__ = ["Handler"]


class Handler:
    def __init__(
        self,
        message_handler: Callable[..., None],
        dead_letters: DeadLetters,
        user_context: ContextVar[dict[str, Any]],
    ) -> None:
        self._logger = logging.getLogger(__name__)

        self._message_handler = message_handler
        self._dead_letters = dead_letters

        self._user_context = user_context

    def __call__(
        self,
        channel: BlockingChannel,
        method: Basic.Deliver,
        properties: BasicProperties,
        body: bytes,
    ) -> None:
        amqp_data = AMQPData(channel, method, properties, body)

        self._update_user_context(amqp_data)
        self._handle_body(amqp_data)

    def _update_user_context(self, amqp_data: AMQPData) -> None:
        self._user_context.set(amqp_data.user_credentials)

    def _handle_body(self, amqp_data: AMQPData) -> None:
        with self._handle_message(amqp_data):
            success = True

            try:
                self._message_handler(Message(amqp_data.body, amqp_data.headers))
            except Exception as error:
                self._logger.error("%s: %s occurred.", error.__class__.__name__, error)

                success = False

        if success:
            amqp_data.send_ack()
        else:
            amqp_data.send_nack(self._dead_letters.is_requeue_needed(amqp_data.headers))

    @contextmanager
    def _handle_message(self, amqp_data: AMQPData) -> Generator[None, None, None]:
        def health_check_thread(amqp_data: AMQPData, event: threading.Event) -> None:
            while not event.wait(timeout=5):
                try:
                    amqp_data.health_check()
                except:  # noqa: E722
                    os.kill(os.getppid(), signal.SIGTERM)

        stop_event = threading.Event()
        health_thread = threading.Thread(
            target=health_check_thread,
            args=(
                amqp_data,
                stop_event,
            ),
            daemon=True,
        )

        try:
            health_thread.start()
            yield
        finally:
            self._logger.debug("Stopping health check thread.")
            stop_event.set()
