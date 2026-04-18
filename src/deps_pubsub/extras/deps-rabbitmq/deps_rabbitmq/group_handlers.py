from collections import defaultdict
from copy import deepcopy
from typing import Any, Callable

__all__ = ["Grouper"]


def merge_handlers(handlers) -> Callable:
    if len(handlers) == 1:
        return handlers[0]

    def combined_handler(*args, **kwargs):
        for handler in handlers:
            handler(*args, **kwargs)

    return combined_handler


class Grouper:
    def __init__(self, handler_channels_mapping: defaultdict[Any, set[str]]):
        self.handler_channels_mapping = handler_channels_mapping

    def group_handlers_of_one_channel(self) -> defaultdict[Any, set[str]]:
        """
        You're subscribing to the exchange with `DomainEventHandlersBuilder.for_aggregate_type(EXCHANGER)`
        and `CommandHandlersBuilder.from_channel(EXCHANGER)`.
        It will result in consumer as
        `self.get_channel().queue_bind(exchange=channel, queue=f"{channel}.{self._id}", routing_key="#")`
        self._id is an id of consumer, a.k.a. queue name. (But not exactly queue name, it's complicated).
        If EXCHANGER for command and event handler is the same, one handler will overwrite another in `.queue_bind`.
        In this case those handlers are executed by round-robin mechanism. Hence, some messages might get to the wrong
        handler and will never be processed.
        That's why we're attempting to merge handlers into one and run one-by-one when channel has several handlers.
        """
        if not (common_channels := self._find_common_channels()):
            return self.handler_channels_mapping
        return self._create_merged_handler_mapping(common_channels)

    def _create_merged_handler_mapping(self, common_channels: set[str]) -> defaultdict[Any, set[str]]:
        result_mapping = deepcopy(self.handler_channels_mapping)
        handler_groups: dict[tuple[Any, ...], set[str]] = defaultdict(set)

        for common_channel in common_channels:
            handlers = self._collect_handlers_for_channel(common_channel, result_mapping)
            handler_groups[tuple(handlers)].add(common_channel)

        for handler, channels in handler_groups.items():
            result_mapping[merge_handlers(handlers)] = channels

        return result_mapping

    def _collect_handlers_for_channel(self, channel: str, mapping: defaultdict[Any, set[str]]) -> list:
        """Collects and removes handlers associated with a specific channel."""
        handlers = []
        for handler, channels in mapping.items():
            if channel in channels:
                channels.remove(channel)
                handlers.append(handler)
        return handlers

    def _find_common_channels(self) -> set[str]:
        seen_channels: set[str] = set()
        common_channels: set[str] = set()
        for channels in self.handler_channels_mapping.values():
            common_channels.update(seen_channels.intersection(channels))
            seen_channels.update(channels)
        return common_channels
