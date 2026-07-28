import queue

import pytest
from deps_gcp_pubsub.settings import GooglePubSubSettings

from deps_message_flow.messaging.common import Message

from .utils import (
    GCP_DEAD_LETTER_TOPIC_PREFIX,
    GCP_PROJECT_NAME,
    GCP_SERVICE_ACCOUNT_INFO,
    GCP_SUBSCRIPTION_NAME,
    GCP_TOPIC_PREFIX,
    HEADERS,
    HEADERS_WITH_CONTEXT,
    PAYLOAD,
)


@pytest.fixture
def gcp_pubsub_settings():
    return GooglePubSubSettings(
        project_id=GCP_PROJECT_NAME,
        topic_prefix=GCP_TOPIC_PREFIX,
        subscription=GCP_SUBSCRIPTION_NAME,
        service_account_info=GCP_SERVICE_ACCOUNT_INFO,
        dead_letter_topic_prefix=GCP_DEAD_LETTER_TOPIC_PREFIX,
        process_dead_letter_topics=True,
    )


@pytest.fixture
def message():
    yield Message(payload=PAYLOAD, headers=HEADERS)


@pytest.fixture
def message_with_context():
    yield Message(payload=PAYLOAD, headers=HEADERS_WITH_CONTEXT)


@pytest.fixture
def message_queue():
    mes_queue = queue.Queue()
    yield mes_queue
    mes_queue.queue.clear()
