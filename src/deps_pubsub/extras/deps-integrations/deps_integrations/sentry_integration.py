#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#
from typing import Dict, List

from sentry_sdk.hub import Hub
from sentry_sdk.integrations import Integration
from sentry_sdk.tracing import Transaction

from deps_pubsub.events.common import DomainEvent
from deps_pubsub.events.publisher import DomainEventPublisher
from deps_pubsub.events.subscriber.domain_event_envelope import DomainEventEnvelope
from deps_pubsub.events.subscriber.domain_event_handler import DomainEventHandler


def setup_trace_headers():
    if not hasattr(DomainEventPublisher, "publish"):
        return

    old_publish = DomainEventPublisher.publish

    def sentry_publish(
        self: DomainEventPublisher,
        aggregate_type: str,
        aggregate_id: str,
        domain_events: List[DomainEvent],
        *,
        headers: Dict[str, str] = {}
    ) -> None:
        hub = Hub.current

        if hub.get_integration(SentryPubSubIntegration) is None:
            return old_publish(self, aggregate_type, aggregate_id, domain_events, headers=headers)

        sentry_trace_headers = dict(hub.iter_trace_propagation_headers())
        headers.update(sentry_trace_headers)

        return old_publish(self, aggregate_type, aggregate_id, domain_events, headers=headers)

    setattr(DomainEventPublisher, "publish", sentry_publish)


def setup_trace_transaction():
    if not hasattr(DomainEventHandler, "invoke"):
        return

    old_invoke = DomainEventHandler.invoke

    def sentry_invoke(self: DomainEventHandler, dee: DomainEventEnvelope[DomainEvent]) -> None:
        hub = Hub.current
        sentry_trace_value = dee.message.get_header("sentry-trace")

        if hub.get_integration(SentryPubSubIntegration) is None or sentry_trace_value is None:
            return old_invoke(self, dee)

        sentry_trace_header = {"sentry-trace": sentry_trace_value}
        transaction = Transaction.continue_from_headers(
            sentry_trace_header,
            op=self._handler.__name__,
            name=self.event_class.__name__,
            source="handler",
        )

        transaction.name = self.event_class.__name__
        transaction.set_status("ok")

        with hub.start_transaction(transaction):
            return old_invoke(self, dee)

    setattr(DomainEventHandler, "invoke", sentry_invoke)


class SentryPubSubIntegration(Integration):
    identifier = "pubsub"

    @staticmethod
    def setup_once() -> None:
        """
        Initialize the integration.

        This function is only called once, ever. Configuration is not available
        at this point, so the only thing to do here is to hook into exception
        handlers, and perhaps do monkeypatches.

        Inside those hooks `Integration.current` can be used to access the
        instance again.
        """
        setup_trace_transaction()
        setup_trace_headers()
