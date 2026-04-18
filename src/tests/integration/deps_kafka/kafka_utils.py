from multiprocessing import Manager
from typing import Dict, Optional

from confluent_kafka import Consumer, Producer
from confluent_kafka.admin import AdminClient


def create_topic():
    cl = AdminClient({"bootstrap.servers": bootstrap_servers})


def write_to_topic(
    bootstrap_servers: str,
    topic: str,
    message: bytes,
    headers: Optional[Dict[str, str]] = None,
):
    producer = Producer({"bootstrap.servers": bootstrap_servers})
    producer.produce(topic, message, headers=headers)
    producer.flush()


def read_from_topic(bootstrap_servers: str, group: str, topic: str) -> bytes:
    c = Consumer(
        {
            "bootstrap.servers": bootstrap_servers,
            "group.id": group,
            "auto.offset.reset": "earliest",
        }
    )
    c.subscribe([topic])

    for i in range(5):
        msg = c.poll(timeout=1)
        if msg:
            break
    c.close()

    if msg is None:
        raise RuntimeError(f"No message in topic {topic}")
    if msg.error():
        raise RuntimeError(f"Error on consuming message: {msg.error()}")

    return msg.key(), msg.value(), msg.headers()


class UserContext:
    def __init__(self):
        self._value = Manager().Value(dict, {})

    def get(self, default=None):
        return self._value.get() or default

    def set(self, value):
        self._value.set(value)

    def clear(self):
        self._value.set({})
