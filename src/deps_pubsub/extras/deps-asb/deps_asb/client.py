#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

import logging
import time
from collections import defaultdict
from contextvars import ContextVar
from datetime import timedelta
from functools import partial, wraps
from threading import Thread, current_thread
from typing import Any, Callable, DefaultDict, Dict, Generator, Optional, Union
from weakref import ReferenceType, WeakKeyDictionary, ref

from azure.core.exceptions import ResourceExistsError
from azure.servicebus import (
    AutoLockRenewer,
    ServiceBusClient,
    ServiceBusMessage,
    ServiceBusReceivedMessage,
    ServiceBusSender,
)
from azure.servicebus.exceptions import AutoLockRenewFailed, AutoLockRenewTimeout
from azure.servicebus.management import ServiceBusAdministrationClient, SqlRuleFilter
from deps_asb.amqp_data import AMQPData
from deps_asb.config import ASBSettings


class _InfLockRenewer(AutoLockRenewer):
    def __init__(self, *args, logger: Optional[logging.Logger] = None, **kwargs):
        super().__init__(*args, **kwargs)
        self._logger = logger or logging.getLogger(__name__)

    def _auto_lock_renew_task(
        self,
        receiver,
        renewable,
        starttime,
        max_lock_renewal_duration,
        on_lock_renew_failure=None,
        renew_period_override=None,
    ):
        error = None
        clean_shutdown = False
        renew_period = renew_period_override or self._renew_period
        try:
            if self._renewable(renewable):
                self._logger.debug(
                    "%r seconds or less until lock expires - auto renewing.",
                    renew_period,
                )
                receiver.renew_message_lock(renewable)  # type: ignore
                time.sleep(self._sleep_time)

                if self._renewable(renewable):
                    self._renew_tasks.put(
                        (
                            receiver,
                            renewable,
                            starttime,
                            max_lock_renewal_duration,
                            on_lock_renew_failure,
                            renew_period_override,
                        )
                    )
            clean_shutdown = not renewable._lock_expired
        except AutoLockRenewTimeout as e:
            error = e
            renewable.auto_renew_error = e
            clean_shutdown = not renewable._lock_expired
        except Exception as err:
            self._logger.warning("Failed to auto-renew lock: %r. Closing thread.", err)
            error = AutoLockRenewFailed("Failed to auto-renew lock", error=err)
            renewable.auto_renew_error = error
        finally:
            if on_lock_renew_failure and not clean_shutdown:
                on_lock_renew_failure(renewable, error)


class _MagicSenderManager(WeakKeyDictionary):
    _remove: Callable

    def __init__(self, client: ServiceBusClient, *, logger: Optional[logging.Logger] = None):
        super().__init__()
        self.data: DefaultDict[ReferenceType[Thread], Dict[str, ServiceBusSender]] = defaultdict(dict)

        self._client = client
        self._logger = logger or logging.getLogger(__name__)

    def __getitem__(self, topic_name: str):
        if current_thread() in self and topic_name in self.data[ref(current_thread())]:
            return super().__getitem__(current_thread())[topic_name]

        return self._create_sender(topic_name)

    def _create_sender(self, topic_name: str) -> ServiceBusSender:
        sender = self._client.get_topic_sender(topic_name)
        self.data[ref(current_thread(), self._close_senders(self._remove))][topic_name] = sender

        return sender

    def _close_senders(self, func):
        @wraps(func)
        def wrapper(k, **kwargs):
            senders = self.data[k]
            self._logger.debug("Close ASB senders %s", senders)
            for sender in senders.values():
                sender.close()

            return func(k, **kwargs)

        return wrapper


class ASBClient:
    _default_rule = "$Default"

    def __init__(
        self,
        connection_string,
        *,
        asb_settings: Optional[ASBSettings] = None,
        filter_by_channel: bool = True,
        logger: Optional[logging.Logger] = None,
    ):
        self._administration_client = ServiceBusAdministrationClient.from_connection_string(connection_string)
        self._client = ServiceBusClient.from_connection_string(connection_string, logging_enable=True)
        self._settings = asb_settings or ASBSettings()
        self._logger = logger or logging.getLogger(__name__)
        self._renewer_creator = partial(_InfLockRenewer, logger=logger)
        self._sender_manager: _MagicSenderManager = _MagicSenderManager(self._client)
        self.filter_by_channel = filter_by_channel

        self._connection_string = connection_string
        self.user_context: Optional[ContextVar[Dict[str, Any]]] = None

    def create_topic(self, topic_name: str) -> None:
        try:
            self._administration_client.create_topic(
                topic_name,
                size_in_bytes=self._settings.topic_size,
                default_message_time_to_live=timedelta(seconds=self._settings.default_message_ttl),
                auto_delete_on_idle=timedelta(seconds=self._settings.topic_delete_on_idle),
            )
        except ResourceExistsError:
            self._logger.warning("Topic '%s' already exists", topic_name)

    def create_subscription(
        self,
        topic_name: str,
        subscription_name: str,
        *,
        rule_expression: Optional[str] = None,
    ) -> None:
        try:
            self._administration_client.create_subscription(
                topic_name,
                subscription_name,
                max_delivery_count=self._settings.max_delivery_count,
                lock_duration=timedelta(seconds=self._settings.lock_duration),
                default_message_time_to_live=timedelta(seconds=self._settings.default_message_ttl),
                forward_dead_lettered_messages_to=self._settings.dead_queue,
                dead_lettering_on_message_expiration=self._settings.dead_lettering_on_message_expiration,
                auto_delete_on_idle=timedelta(seconds=self._settings.subscription_delete_on_idle),
            )
        except ResourceExistsError:
            self._logger.warning(
                "Subscription '%s' for topic '%s' already exists",
                subscription_name,
                topic_name,
            )

        if rule_expression:
            self._update_rule(topic_name, subscription_name, rule_expression)

    def publish_message(self, topic_name: str, amqp_data: AMQPData) -> None:
        message = self._prepare_message(amqp_data)
        self._sender_manager[topic_name].send_messages(message)
        self._logger.info("Message with correlation id: %s was published", message.correlation_id)

    def receive_messages(self, topic_name: str, subscription_name: str) -> Generator[Union[AMQPData, None], bool, None]:
        while True:
            with self._client.get_subscription_receiver(topic_name, subscription_name, max_wait_time=120.0) as receiver:
                message: ServiceBusReceivedMessage
                for message in receiver:
                    with self._renewer_creator() as renewer:
                        renewer.register(receiver, message)

                        amqp_data = self._prepare_amqp_data(message)
                        is_handled = yield amqp_data
                        is_handled = False if not is_handled else True
                        if is_handled:
                            receiver.complete_message(message)
                            self._logger.info(
                                "Message with correlation id: %s was successful handled",
                                message.correlation_id,
                            )
                        else:
                            self._logger.warning(
                                "Message with correlation id: %s was not handled. Delivery count: %s",
                                amqp_data.id,
                                amqp_data.retry_count,
                            )
                            receiver.abandon_message(message)
                    yield None

            self._client = ServiceBusClient.from_connection_string(self._connection_string, logging_enable=True)

    def close(self) -> None:
        self._administration_client.close()
        self._client.close()

    def _update_rule(self, topic_name: str, subscription_name: str, rule_expression: str) -> None:
        default_rule = self._administration_client.get_rule(topic_name, subscription_name, self._default_rule)
        default_rule.filter = SqlRuleFilter(rule_expression)
        self._administration_client.update_rule(topic_name, subscription_name, default_rule)

    def _prepare_message(self, amqp_data: AMQPData) -> ServiceBusMessage:
        if self.user_context is not None:
            user = self.user_context.get({})
            amqp_data.user_credentials = user
            if tenant := user.get("organisation"):
                amqp_data.tenant = tenant
        return amqp_data.to_message()

    def _prepare_amqp_data(self, message: ServiceBusReceivedMessage) -> AMQPData:
        amqp_data = AMQPData.from_message(message)
        if self.user_context:
            self.user_context.set(amqp_data.user_credentials)

        return amqp_data
