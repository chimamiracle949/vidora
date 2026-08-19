"""
Dashboard cache -- a scalability feature.

The "latest videos" query is the hottest read on the site, so it is held for a
few seconds instead of hitting PostgreSQL on every visit. Any write (a new
video, a new rating) drops the key.

Two backends. If REDIS_URL is set the cache is shared by every replica, which
is what a production deployment wants. If it is not set the process keeps its
own small cache instead, so the behaviour is still there without another
service to pay for. The trade is that each replica then warms separately.
"""
import json
import threading
import time

import redis
from flask import current_app

_client = None
_checked = False

_local = {}
_local_lock = threading.Lock()
_LOCAL_MAX_KEYS = 64


def _redis():
    global _client, _checked
    if not _checked:
        _checked = True
        url = current_app.config.get("REDIS_URL")
        if url:
            try:
                _client = redis.from_url(url, socket_timeout=1,
                                         decode_responses=True)
                _client.ping()
            except Exception:
                _client = None
    return _client


def _prune(now):
    """Drop anything expired, and the oldest keys if the cache has grown."""
    for key in [k for k, (expires, _) in _local.items() if expires <= now]:
        _local.pop(key, None)
    if len(_local) > _LOCAL_MAX_KEYS:
        for key in sorted(_local, key=lambda k: _local[k][0])[:len(_local) - _LOCAL_MAX_KEYS]:
            _local.pop(key, None)


def get_json(key):
    client = _redis()
    if client:
        try:
            raw = client.get(key)
            return json.loads(raw) if raw else None
        except Exception:
            return None

    now = time.time()
    with _local_lock:
        entry = _local.get(key)
        if not entry:
            return None
        expires, value = entry
        if expires <= now:
            _local.pop(key, None)
            return None
        return value


def set_json(key, value, ttl=None):
    ttl = ttl or current_app.config["CACHE_TTL"]

    client = _redis()
    if client:
        try:
            client.setex(key, ttl, json.dumps(value))
        except Exception:
            pass
        return

    with _local_lock:
        _prune(time.time())
        _local[key] = (time.time() + ttl, value)


def clear(prefix="home"):
    client = _redis()
    if client:
        try:
            for key in client.scan_iter(match=prefix + "*"):
                client.delete(key)
        except Exception:
            pass
        return

    with _local_lock:
        for key in [k for k in _local if k.startswith(prefix)]:
            _local.pop(key, None)


def backend():
    """Reported on the health endpoint so the active backend is visible."""
    return "redis" if _redis() else "in-process"
