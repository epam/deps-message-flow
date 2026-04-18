from time import sleep

from deps_rabbitmq import RabbitMQConsumer

__all__ = ["consume_message"]


def consume_message(consumer: RabbitMQConsumer, created_queue_name: str):
    consumer = consumer._consumer
    while True:
        response = consumer.get_channel().basic_get(created_queue_name)
        if any(response):
            method_frame, properties, body = response
            response_data = dict(
                channel=consumer.get_channel(),
                body=body,
                properties=properties,
                method_frame=method_frame,
            )
            consumer.get_channel().basic_ack(method_frame.delivery_tag)
            return response_data
        sleep(1)
