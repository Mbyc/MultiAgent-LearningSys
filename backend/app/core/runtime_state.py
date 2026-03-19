"""Runtime state helpers backed by Redis with in-memory fallbacks."""

from __future__ import annotations

import asyncio
import json
import time
from collections import defaultdict
from typing import Any, AsyncIterator

from app.core.config import settings

try:
    import redis
    from redis import asyncio as redis_async
except Exception:  # pragma: no cover - dependency installed later by the user
    redis = None
    redis_async = None


_LOCAL_STORE: dict[str, tuple[str, float | None]] = {}
_LOCAL_CHANNELS: dict[str, set[asyncio.Queue[str]]] = defaultdict(set)
_LOCAL_LISTS: dict[str, list[str]] = defaultdict(list)
_SYNC_REDIS_CLIENT: Any = None
_ASYNC_REDIS_CLIENTS: dict[int, Any] = {}


def research_status_key(session_id: str) -> str:
    return f"research:status:{session_id}"


def feynman_state_key(thread_id: str) -> str:
    return f"feynman:state:{thread_id}"


def _serialize(payload: Any) -> str:
    return json.dumps(payload, default=str)


def _deserialize(payload: str | bytes | None) -> Any:
    if payload is None:
        return None
    if isinstance(payload, bytes):
        payload = payload.decode("utf-8")
    return json.loads(payload)


def _read_local(key: str) -> Any:
    entry = _LOCAL_STORE.get(key)
    if entry is None:
        return None
    value, expires_at = entry
    if expires_at is not None and expires_at <= time.time():
        _LOCAL_STORE.pop(key, None)
        return None
    return _deserialize(value)


def _write_local(key: str, payload: Any, ttl_seconds: int | None = None) -> None:
    expires_at = time.time() + ttl_seconds if ttl_seconds else None
    _LOCAL_STORE[key] = (_serialize(payload), expires_at)


def _get_sync_redis():
    global _SYNC_REDIS_CLIENT
    if redis is None:
        return None
    if _SYNC_REDIS_CLIENT is None:
        try:
            _SYNC_REDIS_CLIENT = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
            _SYNC_REDIS_CLIENT.ping()
        except Exception:
            _SYNC_REDIS_CLIENT = False
    return _SYNC_REDIS_CLIENT or None


async def _get_async_redis():
    if redis_async is None:
        return None
    loop_id = id(asyncio.get_running_loop())
    client = _ASYNC_REDIS_CLIENTS.get(loop_id)
    if client is None:
        try:
            client = redis_async.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
            )
            await client.ping()
            _ASYNC_REDIS_CLIENTS[loop_id] = client
        except Exception:
            _ASYNC_REDIS_CLIENTS[loop_id] = False
            return None
    elif client is False:
        return None
    return client


async def store_json(key: str, payload: Any, ttl_seconds: int | None = None) -> None:
    loop_id = id(asyncio.get_running_loop())
    client = await _get_async_redis()
    if client is not None:
        try:
            if ttl_seconds:
                await client.setex(key, ttl_seconds, _serialize(payload))
            else:
                await client.set(key, _serialize(payload))
            return
        except Exception:
            _ASYNC_REDIS_CLIENTS[loop_id] = False
    _write_local(key, payload, ttl_seconds)


def store_json_sync(key: str, payload: Any, ttl_seconds: int | None = None) -> None:
    global _SYNC_REDIS_CLIENT
    client = _get_sync_redis()
    if client is not None:
        try:
            if ttl_seconds:
                client.setex(key, ttl_seconds, _serialize(payload))
            else:
                client.set(key, _serialize(payload))
            return
        except Exception:
            _SYNC_REDIS_CLIENT = False
    _write_local(key, payload, ttl_seconds)


async def load_json(key: str) -> Any:
    loop_id = id(asyncio.get_running_loop())
    client = await _get_async_redis()
    if client is not None:
        try:
            return _deserialize(await client.get(key))
        except Exception:
            _ASYNC_REDIS_CLIENTS[loop_id] = False
    return _read_local(key)


def load_json_sync(key: str) -> Any:
    global _SYNC_REDIS_CLIENT
    client = _get_sync_redis()
    if client is not None:
        try:
            return _deserialize(client.get(key))
        except Exception:
            _SYNC_REDIS_CLIENT = False
    return _read_local(key)


async def delete_key(key: str) -> None:
    loop_id = id(asyncio.get_running_loop())
    client = await _get_async_redis()
    if client is not None:
        try:
            await client.delete(key)
            return
        except Exception:
            _ASYNC_REDIS_CLIENTS[loop_id] = False
    _LOCAL_STORE.pop(key, None)


async def publish(channel: str, payload: Any) -> None:
    loop_id = id(asyncio.get_running_loop())
    serialized = _serialize(payload)
    client = await _get_async_redis()
    if client is not None:
        try:
            await client.publish(channel, serialized)
        except Exception:
            _ASYNC_REDIS_CLIENTS[loop_id] = False
    for queue in list(_LOCAL_CHANNELS[channel]):
        await queue.put(serialized)


def publish_sync(channel: str, payload: Any) -> None:
    global _SYNC_REDIS_CLIENT
    serialized = _serialize(payload)
    client = _get_sync_redis()
    if client is not None:
        try:
            client.publish(channel, serialized)
        except Exception:
            _SYNC_REDIS_CLIENT = False
    for queue in list(_LOCAL_CHANNELS[channel]):
        queue.put_nowait(serialized)


async def stream_channel(channel: str) -> AsyncIterator[str]:
    loop_id = id(asyncio.get_running_loop())
    client = await _get_async_redis()
    if client is not None:
        try:
            pubsub = client.pubsub()
            await pubsub.subscribe(channel)
            try:
                while True:
                    message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                    if message and message.get("data"):
                        yield str(message["data"])
                    await asyncio.sleep(0.1)
            finally:
                await pubsub.unsubscribe(channel)
                await pubsub.close()
            return
        except Exception:
            _ASYNC_REDIS_CLIENTS[loop_id] = False

    queue: asyncio.Queue[str] = asyncio.Queue()
    _LOCAL_CHANNELS[channel].add(queue)
    try:
        while True:
            yield await queue.get()
    finally:
        _LOCAL_CHANNELS[channel].discard(queue)


async def push_list(key: str, payload: Any, maxlen: int | None = None) -> None:
    loop_id = id(asyncio.get_running_loop())
    serialized = _serialize(payload)
    client = await _get_async_redis()
    if client is not None:
        try:
            await client.lpush(key, serialized)
            if maxlen:
                await client.ltrim(key, 0, maxlen - 1)
            return
        except Exception:
            _ASYNC_REDIS_CLIENTS[loop_id] = False

    bucket = _LOCAL_LISTS[key]
    bucket.insert(0, serialized)
    if maxlen is not None:
        del bucket[maxlen:]


def push_list_sync(key: str, payload: Any, maxlen: int | None = None) -> None:
    global _SYNC_REDIS_CLIENT
    serialized = _serialize(payload)
    client = _get_sync_redis()
    if client is not None:
        try:
            client.lpush(key, serialized)
            if maxlen:
                client.ltrim(key, 0, maxlen - 1)
            return
        except Exception:
            _SYNC_REDIS_CLIENT = False

    bucket = _LOCAL_LISTS[key]
    bucket.insert(0, serialized)
    if maxlen is not None:
        del bucket[maxlen:]


async def read_list(key: str, limit: int = 100) -> list[Any]:
    loop_id = id(asyncio.get_running_loop())
    client = await _get_async_redis()
    if client is not None:
        try:
            items = await client.lrange(key, 0, max(limit - 1, 0))
            return [_deserialize(item) for item in items]
        except Exception:
            _ASYNC_REDIS_CLIENTS[loop_id] = False

    return [_deserialize(item) for item in _LOCAL_LISTS[key][:limit]]
