#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

from typing import Any, Mapping, Optional, Set, Type

from deps_asb.client import ASBClient
from deps_asb.config import ASBSettings
from deps_asb.subscription import ASBNoPreparationSubscription, ASBSubscription, Binding
from deps_asb.subscription_strategy import ASBSubscriptionStrategy

from deps_pubsub.messaging.consumer import IMessageConsumer


class ASBConsumer(IMessageConsumer):
    _SUBSCRIPTIONS_STRATEGIES_MAPPING: Mapping[ASBSubscriptionStrategy, Type[ASBSubscription]] = {
        ASBSubscriptionStrategy.DEFAULT: ASBSubscription,
        ASBSubscriptionStrategy.NO_PREPARATION: ASBNoPreparationSubscription,
    }

    def __init__(
        self,
        client: ASBClient,
        *,
        asb_settings: Optional[ASBSettings] = None,
        topic_name: str,
        custom_subscription_name: Optional[str] = None,
    ):
        self._settings = asb_settings or ASBSettings()
        self._custom_subscription_name = custom_subscription_name

        self._subscription = self._SUBSCRIPTIONS_STRATEGIES_MAPPING[self._settings.subscription_strategy](
            client=client,
            topic_name=topic_name,
        )

    def subscribe(self, channels: Set[str], handler: Any, *, queue: Optional[str] = None) -> None:
        for channel in channels:
            self._subscription.bind(
                Binding(
                    channel=channel,
                    handler=handler,
                    queue=queue,
                ),
                self._custom_subscription_name,
            )

    def start_consuming(self) -> None:
        self._subscription.start_consuming()
