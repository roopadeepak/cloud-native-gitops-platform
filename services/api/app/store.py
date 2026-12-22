"""Item storage layer with pluggable Redis/in-memory behavior for clean testing."""

from __future__ import annotations

import json
import threading
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Protocol


@dataclass(frozen=True)
class Item:
    id: str
    title: str
    owner: str
    created_at: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


class ItemStore(Protocol):
    def list_items(self) -> list[Item]: ...
    def create_item(self, title: str, owner: str) -> Item: ...
    def get_item(self, item_id: str) -> Item | None: ...
    def ping(self) -> bool: ...


class InMemoryStore:
    """Thread-safe fallback store for unit tests and zero-dependency local runs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: dict[str, Item] = {}

    def list_items(self) -> list[Item]:
        with self._lock:
            return list(self._items.values())

    def create_item(self, title: str, owner: str) -> Item:
        item = Item(
            id=str(uuid.uuid4()),
            title=title.strip(),
            owner=owner.strip(),
            created_at=datetime.now(UTC).isoformat(),
        )
        with self._lock:
            self._items[item.id] = item
        return item

    def get_item(self, item_id: str) -> Item | None:
        with self._lock:
            return self._items.get(item_id)

    def ping(self) -> bool:
        return True


class RedisBackedStore:
    """Lightweight Redis-backed store for docker-compose / cluster demos."""

    def __init__(self, redis_url: str, fallback: InMemoryStore | None = None) -> None:
        import redis

        self._client = redis.Redis.from_url(redis_url, decode_responses=True, socket_connect_timeout=1.5)
        self._fallback = fallback or InMemoryStore()
        self._key = "platform:items"

    def list_items(self) -> list[Item]:
        raw = self._client.hvals(self._key)
        return [Item(**json.loads(entry)) for entry in raw]

    def create_item(self, title: str, owner: str) -> Item:
        item = Item(
            id=str(uuid.uuid4()),
            title=title.strip(),
            owner=owner.strip(),
            created_at=datetime.now(UTC).isoformat(),
        )
        self._client.hset(self._key, item.id, json.dumps(item.to_dict()))
        return item

    def get_item(self, item_id: str) -> Item | None:
        raw = self._client.hget(self._key, item_id)
        return Item(**json.loads(raw)) if raw else None

    def ping(self) -> bool:
        try:
            return bool(self._client.ping())
        except Exception:
            return False


def build_store(redis_url: str) -> tuple[ItemStore, str]:
    if redis_url:
        try:
            store = RedisBackedStore(redis_url)
            if store.ping():
                return store, "redis"
        except Exception:
            pass
    return InMemoryStore(), "memory"
