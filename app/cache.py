"""
Azure Cache for Redis -- a scalability feature.

The dashboard's "latest videos" query is cached for a few seconds so that when
many replicas serve a traffic spike they hit Redis instead of hammering
PostgreSQL. Any write (new video / rating) invalidates the key. If Redis is not
configured the helpers become no-ops and the app reads straight from Postgres.
"""
import json
import redis
from flask import current_app

_client = None
_checked = False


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


def get_json(key):
    c = _redis()
    if not c:
        return None
    try:
        raw = c.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        return None


def set_json(key, value, ttl=None):
    c = _redis()
    if not c:
        return
    try:
        c.setex(key, ttl or current_app.config["CACHE_TTL"], json.dumps(value))
    except Exception:
        pass


def clear(prefix="home"):
    c = _redis()
    if not c:
        return
    try:
        for k in c.scan_iter(match=prefix + "*"):
            c.delete(k)
    except Exception:
        pass
