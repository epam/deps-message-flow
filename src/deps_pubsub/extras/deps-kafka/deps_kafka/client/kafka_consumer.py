import json
import logging
import signal
import traceback
from functools import partial
from logging import Logger
from typing import Any, Callable, Dict, List, Optional, Tuple

from confluent_kafka import (
    Consumer,
    KafkaError,
    KafkaException,
    Message,
    TopicPartition,
)
from deps_kafka.client.graceful_stopper import GracefulStopper
from deps_kafka.client.kafka_producer import KafkaProducerClient
from deps_kafka.client.retry_manager import RetryManager
from deps_kafka.constants import CompositeHeaders


class KafkaConsumerClient:
    def __init__(
        self,
        config: Dict[str, Any],
        *,
        logger: Logger = logging.getLogger(__name__),
        dlx_producer: Optional[KafkaProducerClient] = None,
    ) -> None:
        # TODO 2: Elchyn create better signal handling for faster producer removing from consumer group
        self._config = config

        self._logger = logger

        self._consumer = Consumer(self._config, logger=self._logger)

        if dlx_producer is None:
            self._logger.warning("No dlx producer have been provided. Invalid messages will be ignored")

        self._dlx_producer = dlx_producer
        self._dlx_topic: Optional[str] = None

        self._handler: Any = None

        self._message_handler_with_retry = RetryManager(
            exceptions_to_retry=(Exception,),
            backoff_func=self._handle_callback_failure,
            logger=logger,
        )

    def subscribe(
        self,
        topics: List[str],
        handler: Callable[[bytes, Dict[str, str], str], Any],
        *,
        dlx_topic: Optional[str] = None,
    ) -> None:
        self._consumer.subscribe(topics=topics)
        self._handler = handler

        self._dlx_topic = dlx_topic

    def start_consuming(self) -> None:
        self._logger.info(
            "Start consuming for group id: %s and instance id: %s",
            self._config.get("group.id"),
            self._config.get("group.instance.id"),
        )
        with GracefulStopper(
            signals_to_handle=[signal.SIGINT, signal.SIGTERM], shutdown_timeout_sec=20 * 60, logger=self._logger
        ) as graceful_stopper:
            try:
                self._consume_messages(self._handler, graceful_stopper)
            finally:
                self.close_connection()

    def close_connection(self) -> None:
        self._logger.info("Closing connection")
        self._consumer.close()

    def _consume_messages(
        self, callback: Callable[[bytes, Dict[str, str], str], Any], graceful_stopper: GracefulStopper
    ) -> None:
        poll_timeout_seconds = 1
        while not graceful_stopper.stop:
            msg = self._consumer.poll(poll_timeout_seconds)
            if msg is None:
                self._logger.debug("No messages continue waiting")
                continue

            if msg.error():
                self._handle_message_error(msg)
            else:
                self._handle_message(msg, callback)

    def _handle_message_error(self, msg: Message) -> None:
        if msg.error().code() == KafkaError._MAX_POLL_EXCEEDED:
            return

        self._logger.error(msg.error())
        raise KafkaException(msg.error())

    def _handle_message(self, msg: Message, callback: Callable[[bytes, Dict[str, str], str], Any]) -> None:
        process_message = self._message_handler_with_retry(partial(self._call_callback, callback))
        self._logger.debug(
            "Received message from topic: %s, partition: %s, offset: %s",
            msg.topic(),
            msg.partition(),
            msg.offset(),
        )

        if self._is_auto_offset_store_off():
            self._consumer.commit(offsets=[TopicPartition(msg.topic(), msg.partition(), msg.offset() + 1)])

        process_message(msg)

        if self._is_auto_commit_off():
            self._consumer.commit(msg)

    def _call_callback(self, callback, msg: Message, *, retry_count: int) -> None:
        return callback(msg.value(), headers=self._prepare_headers(msg, retry_count), topic=msg.topic())

    def _handle_callback_failure(self, msg: Message) -> None:
        self._logger.error(
            "Message from topic: %s, partition: %s, offset: %s is invalid or there is an internal error."
            " Reason: \n%s",
            msg.topic(),
            msg.partition(),
            msg.offset(),
            traceback.format_exc(),
        )
        self._send_message_to_dlx(msg)

    def _send_message_to_dlx(self, msg: Message) -> None:
        if self._is_dlx_provided():
            msg_value = msg.value() if msg.value() is not None else ""
            # TODO 8: Elchyn add tracing payload to check msg topic and other info
            # Ignore producer is None since we check it in _is_dlx_provided
            self._dlx_producer.publish(self._dlx_topic, msg_value)  # type: ignore
            self._logger.info(
                "Message from topic: %s, partition: %s, offset: %s sent to dlx topic: %s",
                msg.topic(),
                msg.partition(),
                msg.offset(),
                self._dlx_topic,
            )
        else:
            self._logger.warning(
                "Message from topic: %s, partition: %s, offset: %s is invalid and have been ignored! "
                "Provide dlx topic and producer to enable dead lettering",
                msg.topic(),
                msg.partition(),
                msg.offset(),
            )

    def _is_dlx_provided(self) -> bool:
        return self._dlx_producer is not None and self._dlx_topic is not None

    def _is_auto_offset_store_off(self) -> bool:
        return not self._config.get("enable.auto.offset.store", True)

    def _is_auto_commit_off(self) -> bool:
        return not self._config.get("enable.auto.commit", True)

    @staticmethod
    def _prepare_headers(msg: Message, retry_count: int) -> Dict[str, Any]:
        row_headers: List[Tuple[str, bytes]] = msg.headers() or []
        headers: Dict[str, Any] = {}
        composit_headers = list(CompositeHeaders)
        for key, value in row_headers:
            headers[key] = json.loads(value.decode()) if key in composit_headers else value.decode()

        # TODO: Valery Litskevich
        # TODO: add retry_count for messaging.common.message.Message class (headers are Dict[str, str])
        headers["x-retry-count"] = retry_count  # type: ignore

        return headers
