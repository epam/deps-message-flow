from contextlib import contextmanager

from deps_rabbitmq import RabbitMQConsumer

from .clear import clear_rabbitmq

__all__ = ["declare_exchange_and_queue"]


@contextmanager
def declare_exchange_and_queue(consumer: RabbitMQConsumer):
    new_consumer = consumer._consumer
    exchanges = [channel for subscription in new_consumer._subscriptions for channel in subscription.channels]
    for exchange in exchanges:
        new_consumer._declare_exchange(exchange)
        new_consumer._declare_queue(exchange)
        new_consumer._bind_topic_to_queue(exchange)
    try:
        yield
    finally:
        for subscription in new_consumer._subscriptions:
            for exchange in subscription.channels:
                exchange = exchange
                queue = new_consumer._id
                clear_rabbitmq(new_consumer.get_channel(), exchange_name=exchange, queue_name=queue)
