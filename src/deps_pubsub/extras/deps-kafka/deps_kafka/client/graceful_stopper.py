import logging
import os
import signal
from typing import Any, Dict, List, Optional


class GracefulStopper:
    def __init__(
        self,
        signals_to_handle: List[int],
        shutdown_timeout_sec: int,
        logger: logging.Logger = logging.getLogger(__name__),
    ):
        self.stop = False
        self._logger = logger
        self._sent_signal: Optional[int] = None
        self._original_handlers_map: Dict[int, Any] = {}
        self._signals_to_handle = signals_to_handle
        self._shutdown_timeout_sec = shutdown_timeout_sec

    def __enter__(self):
        self._logger.info("Start graceful stopper for process: %s", os.getpid())
        self._replace_signal_handlers()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._sent_signal:
            self._logger.info(
                "Gracefully stopped process: %s with signal: %s",
                os.getpid(),
                self._sent_signal,
            )
            self._restore_signal_handlers()
            os.kill(os.getpid(), self._sent_signal)

    def _handler(self, signum: int, trace):
        self._logger.info("Got signal to stop process: %s signal: %s", os.getpid(), signum)
        self.stop = True
        self._sent_signal = signum
        self._logger.info("Setting shutdown timer for %s seconds", self._shutdown_timeout_sec)
        signal.alarm(self._shutdown_timeout_sec)

    def _alarm_handler(self, signum: int, trace):
        self._logger.error("Killing process %s on timeout, graceful stop was prevented", os.getpid())
        os._exit(1)

    def _replace_signal_handlers(self) -> None:
        self._original_handlers_map = {sig: signal.signal(sig, self._handler) for sig in self._signals_to_handle}
        signal.signal(signal.SIGALRM, self._alarm_handler)

    def _restore_signal_handlers(self) -> None:
        for signum, handler in self._original_handlers_map.items():
            signal.signal(signum, handler)
