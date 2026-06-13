from redis import Redis as SyncRedis
from redis.asyncio import Redis

from app.core.config import get_settings

_redis_client: Redis | None = None
_sync_redis_client: SyncRedis | None = None


def get_redis() -> Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(
            get_settings().redis_url,
            decode_responses=True,
        )
    return _redis_client


def get_sync_redis() -> SyncRedis:
    global _sync_redis_client
    if _sync_redis_client is None:
        _sync_redis_client = SyncRedis.from_url(
            get_settings().redis_url,
            decode_responses=True,
        )
    return _sync_redis_client


async def close_redis() -> None:
    global _redis_client, _sync_redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None
    if _sync_redis_client is not None:
        _sync_redis_client.close()
        _sync_redis_client = None
