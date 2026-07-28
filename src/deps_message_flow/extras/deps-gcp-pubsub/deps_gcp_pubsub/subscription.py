from dataclasses import dataclass
from typing import Callable, Optional

from google.cloud.pubsub_v1 import SubscriberClient
from google.cloud.pubsub_v1.subscriber import futures

__all__ = ["Subscription"]


@dataclass
class Subscription:
    name: str
    aggregate: str
    handler: Callable
    streaming_pull_future: Optional[futures.StreamingPullFuture] = None
    subscriber: Optional[SubscriberClient] = None
