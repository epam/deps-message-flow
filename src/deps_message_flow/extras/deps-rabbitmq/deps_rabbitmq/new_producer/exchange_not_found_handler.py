from functools import wraps
from http import HTTPStatus

from pika.exceptions import ChannelClosedByBroker

from deps_message_flow.messaging.common import IMessage

__all__ = ["exchange_not_found_handler"]


def exchange_not_found_handler(method):
    @wraps(method)
    def wrapper(self, channel: str, message: IMessage, *args, **kwargs):
        try:
            return method(self, channel, message, *args, **kwargs)
        except ChannelClosedByBroker as e:
            if e.reply_code == HTTPStatus.NOT_FOUND:
                self._logger.warning("Exchange '%s' does not exist, message not sent", channel)
            else:
                raise
        finally:
            self.close()

    return wrapper
