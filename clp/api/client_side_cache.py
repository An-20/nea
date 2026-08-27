from __future__ import annotations

import time
import typing


class CachedResource:
    """
    A wrapper for a resource with an expensive operation (e.g. fetching
    data over a network) to get, that allows caching.
    """

    def __init__(
        self, getter: typing.Callable[[], typing.Any], ttl: float = 60
    ) -> None:
        """
        Initialises a CachedResource with a getter function for an expensive operation.
        The getter must take no arguments and return either data or None (if error
        occurs). Any error outputs e.g. printing / logging must be done upstream.
        """
        self.__getter: typing.Callable[[], typing.Any] = getter
        self.__underlying = None
        self.__underlying_ts: float | None = None
        self.__ttl: float = ttl

    def invalidate(self) -> None:
        """Invalidates the cache."""
        self.__underlying = None

    def get(self, allow_cache: bool = False) -> typing.Any:
        """Gets the underlying data, possibly from cached value."""
        cache_valid = (
            self.__underlying and time.time() - self.__underlying_ts < self.__ttl
        )
        if cache_valid and allow_cache:
            return self.__underlying

        data = self.__getter()
        if data is not None:
            self.__underlying = data
            self.__underlying_ts = time.time()
            return self.__underlying

        return None


class ParameterisedCachedResource:
    """
    A wrapper for a set of CachedResources with some parameter (a resource_id).
    """

    def __init__(
        self, getter: typing.Callable[[int], typing.Any | None], ttl: float = 60
    ) -> None:
        """
        Initialises a CachedResource with a getter function for an expensive operation.
        The getter function must take a single int, the resource_id, and return either
        data or None (if error occurs).
        """
        self.__resources: dict[int, CachedResource] = {}
        self.__getter: typing.Callable[[int], typing.Any | None] = getter
        self.__ttl: float = ttl

    def invalidate(self, resource_id: int) -> None:
        """Invalidates the cache for a given resource_id, if it exists."""
        if resource_id in self.__resources:
            self.__resources[resource_id].invalidate()

    def invalidate_all(self) -> None:
        """Invalidates the cache for all resources."""
        for resource in self.__resources.values():
            resource.invalidate()

    def get(self, resource_id: int, allow_cache: bool = False) -> typing.Any:
        """Gets underlying data for a given resource_id, possibly from cached value."""
        if resource_id not in self.__resources:
            self.__resources[resource_id] = CachedResource(
                lambda x=resource_id: self.__getter(x), self.__ttl
            )
        return self.__resources[resource_id].get(allow_cache)
