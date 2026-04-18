import logging
import traceback
from functools import wraps
from time import sleep
from typing import Tuple, Type


class RetryManager:
    # TODO: 9 Add retry tests
    def __init__(
        self,
        exceptions_to_retry: Tuple[Type[Exception], ...],
        times_to_retry: int = 3,
        backoff_func=None,
        initial_delay: float = 0.1,
        factor: int = 2,
        logger: logging.Logger = logging.getLogger(__name__),
    ):
        self._backoff_func = backoff_func
        self._exceptions_to_retry = exceptions_to_retry
        self._times_to_retry = times_to_retry
        self._initial_delay = initial_delay
        self._factor = factor
        self._logger = logger

    def __call__(self, func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            current_attempt = 1
            delay_time = self._initial_delay
            for i in range(0, self._times_to_retry):
                try:
                    return func(*args, **kwargs, retry_count=current_attempt)
                except self._exceptions_to_retry:
                    self._logger.warning(
                        "Caught exception on attempt number: %s.\n%s",
                        current_attempt,
                        traceback.format_exc(),
                    )

                sleep(delay_time * pow(self._factor, current_attempt - 1))
                current_attempt += 1
            else:
                self._call_backoff_func(*args, **kwargs)

        return wrapper

    def _call_backoff_func(self, *args, **kwargs):
        self._logger.warning("Backoff on function call")
        if self._backoff_func:
            self._backoff_func(*args, **kwargs)
