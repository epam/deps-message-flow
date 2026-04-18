__all__ = ["clear_rabbitmq"]


def clear_rabbitmq(channel, exchange_name: str, queue_name: str):
    channel.exchange_delete(exchange_name)
    channel.exchange_delete("dlx_" + exchange_name)
    channel.queue_delete(f"{exchange_name}.{queue_name}")
    channel.queue_delete(f"{exchange_name}.{queue_name}-dlx")
