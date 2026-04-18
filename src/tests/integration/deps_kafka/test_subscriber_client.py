import logging
import multiprocessing
import os
import signal
import sys
import time
from contextlib import contextmanager
from functools import partial
from typing import List, Optional

import pytest
from deps_kafka.client.kafka_consumer import KafkaConsumerClient
from deps_kafka.client.kafka_producer import KafkaProducerClient

import tests.integration.deps_kafka.config as config
from tests.integration.deps_kafka.kafka_utils import read_from_topic, write_to_topic

data = b"2022"


def message_handler(msg):
    int(msg)


@pytest.mark.kafka
def test_consumer__read_from_one_topic():
    with run_consumer_in_process(
        bootstrap_servers=config.servers,
        topics=[config.consumer_topic],
        callback=message_handler,
    ) as (process, finish_event, result):
        write_to_topic(config.servers, config.consumer_topic, data)
        # Starting new consumer group could take time
        res = result.get(timeout=5)

        assert res == data


@pytest.mark.kafka
def test_consumer__invalid_message__message_sent_to_dlx():
    data = b"a"
    with run_consumer_in_process(
        bootstrap_servers=config.servers,
        topics=[config.consumer_topic],
        callback=message_handler,
        dlx_topic=config.dlx_topic,
    ) as (
        process,
        finish_event,
        result,
    ):
        write_to_topic(config.servers, config.consumer_topic, data)
        finish_event.wait(2)

        key, mes, h = read_from_topic(config.servers, "subs_dlx_test", config.dlx_topic)

        assert mes == data


@pytest.mark.kafka
def test_consumer__many_messages__successfully_committed():
    with run_consumer_in_process(
        config.servers,
        [config.consumer_topic],
        message_handler,
        "many_message_consumer",
    ) as (
        process,
        finish_event,
        result,
    ):
        message_count = 10
        for i in range(message_count):
            write_to_topic(config.servers, config.consumer_topic, str(i).encode())
        messages = [result.get(timeout=2) for i in range(message_count)]

        assert len(messages) == message_count
        assert set(messages) == set([str(i).encode() for i in range(message_count)])


@pytest.mark.kafka
def test_consumer__invalid_message__continue_from_next_message():
    with run_consumer_in_process(
        bootstrap_servers=config.servers,
        topics=[config.consumer_topic],
        callback=message_handler,
    ) as (process, finish_event, result):
        write_to_topic(config.servers, config.consumer_topic, b"a")
        write_to_topic(config.servers, config.consumer_topic, data)
        # Starting new consumer group could take time
        res = result.get(timeout=2)

        assert res == data


def finish_callback(finish_event, result_queue, callback, msg, topic, headers):
    try:
        callback(msg)
    except Exception:
        raise
    else:
        result_queue.put(msg)
        finish_event.set()


def run_in_process(
    topics,
    bootstrap_server,
    finish_event,
    result_queue,
    callback,
    group,
    dlx_topic=None,
):
    dlx_producer = KafkaProducerClient({"bootstrap.servers": bootstrap_server}) if dlx_topic else None
    l = logging.getLogger("subs")
    l.setLevel(logging.DEBUG)
    l.addHandler(logging.StreamHandler(sys.stdout))
    consumer = KafkaConsumerClient(
        {
            "bootstrap.servers": bootstrap_server,
            "group.id": group,
            "enable.auto.commit": False,
            "auto.offset.reset": "latest",
        },
        logger=l,
        dlx_producer=dlx_producer,
    )
    consumer.subscribe(
        topics,
        partial(finish_callback, finish_event, result_queue, callback),
        dlx_topic=dlx_topic,
    )
    consumer.start_consuming()


@contextmanager
def run_consumer_in_process(
    bootstrap_servers: str,
    topics: List[str],
    callback,
    group: str = "consumer",
    dlx_topic: Optional[str] = None,
):
    finish_event = multiprocessing.Event()
    result_queue = multiprocessing.Queue()
    process = multiprocessing.Process(
        target=run_in_process,
        args=(
            topics,
            bootstrap_servers,
            finish_event,
            result_queue,
            callback,
            group,
            dlx_topic,
        ),
        daemon=True,
    )
    process.start()
    # Waiting to group re-balancing, because default auto reset config is "latest"
    time.sleep(10)

    try:
        yield process, finish_event, result_queue
    finally:
        os.kill(process.pid, signal.SIGTERM)
        process.join()
