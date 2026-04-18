#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

from dataclasses import dataclass
from typing import Optional

from deps_pubsub.common.deps_settings import BaseSettings


@dataclass(init=False)
class GooglePubSubSettings(BaseSettings):
    project_id: str
    subscription: str

    topic_prefix: Optional[str] = ""  # Can be used for splitting topics between environments in one GCP project
    service_account_info: Optional[
        str
    ] = None  # Bytes string with key-value associated pairs for access to the resource
    max_delivery_attempts: Optional[int] = 10  # Number of delivery attempts that Pub/Sub makes for a specific message
    dead_letter_prefix: Optional[str] = "dead-letter-"  # String prefix for dead-letter topic naming
    ack_deadline_seconds: Optional[
        int
    ] = 600  # Time in seconds a subscriber has to ack a message before it's considered unacked
    process_dead_letter_topics: Optional[bool] = False  # Bool value for setting to process or not a dead-letter topics
    enable_message_ordering: Optional[bool] = True  # Bool value for setting to order or not a messages in topics

    class Config:
        env_prefix: str = "GCP_"
