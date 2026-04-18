import time
from contextlib import contextmanager
from multiprocessing import Process

from deps_rabbitmq import RabbitMQConsumer

__all__ = ["background_consumer"]


@contextmanager
def background_consumer(consumer: RabbitMQConsumer):
    p1 = Process(target=consumer.start_consuming, daemon=True)
    p1.start()
    time.sleep(10)
    try:
        yield p1
    finally:
        if p1.is_alive():
            p1.terminate()
