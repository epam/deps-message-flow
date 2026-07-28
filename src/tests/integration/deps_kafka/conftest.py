import json
import multiprocessing
import time
from contextlib import contextmanager
from functools import partial
from uuid import uuid4

import pytest
from confluent_kafka.admin import AdminClient, NewTopic
from deps_kafka import KafkaClient, KafkaConsumer, KafkaProducer, KafkaSettings

import tests.integration.deps_kafka.config as config
from deps_message_flow.messaging.common.message import Message


@pytest.fixture(autouse=True, scope="function")
def topics():
    # Creation and deletion takes time and seems like this commands have race conditions so we need  to wait some time
    time.sleep(10)
    client = AdminClient({"bootstrap.servers": config.servers})

    r = client.create_topics(
        [NewTopic(topic_name, 1, 1) for topic_name in config.topic_list],
        request_timeout=15,
    )
    for i in r.values():
        i.result()

    yield
    r = client.delete_topics(config.topic_list, operation_timeout=60, request_timeout=60)
    for i in r.values():
        i.result()


@pytest.fixture
def message():
    yield Message(
        payload=json.dumps({"document_id": "1"}).encode(),
        headers={"header": "message"},
    )


@pytest.fixture
def kafka_setting():
    yield KafkaSettings(
        dlx_topic=config.dlx_topic,
        default_topic_partition_count=1,
        auto_offset_reset="latest",
        enable_auto_commit=False,
        group_id=uuid4().hex,
        group_instance_id="test_instance_id",
        request_required_acks=-1,
        enable_idempotence=False,
    )


@pytest.fixture
def client(kafka_setting):
    yield KafkaClient(config.servers, settings=kafka_setting)


@pytest.fixture
def producer(client):
    yield KafkaProducer(client)


@pytest.fixture
def consumer(client):
    queue = multiprocessing.Queue()
    _consumer = KafkaConsumer(client)

    def handler(msg, topic_handler: None, raise_exception=False):
        if not topic_handler:
            topic_handler = lambda m: m
        queue.put(topic_handler(msg))
        if raise_exception:
            raise Exception

    @contextmanager
    def start_consumer(topics, user_context=None, raise_exception=False):
        if user_context:
            client.user_context = user_context
        for topic, topic_handler in topics.items():
            _consumer.subscribe(
                {topic},
                partial(
                    handler,
                    topic_handler=topic_handler,
                    raise_exception=raise_exception,
                ),
            )
        process = multiprocessing.Process(target=_consumer.start_consuming)
        process.start()
        process.join(5)
        try:
            yield queue
        finally:
            process.kill()

    return start_consumer
