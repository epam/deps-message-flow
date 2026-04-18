from typing import TypedDict, Union

__all__ = ["RetryConfig"]


class RetryConfig(TypedDict, total=False):
    min_delay: float
    max_delay: float
    max_retries: int
    backoff: float
    jitter: Union[float, tuple[float, float]]
    reconnect_on: tuple[type[Exception], ...]
