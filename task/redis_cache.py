"""Redis cache for online/offline IBE dispatch.

Offline phase: pre-compute deterministic heavy operations, store in Redis.
Online phase:  fetch cached data, skip O(B) commitment and digest work.
"""
import hashlib
import numpy as np
import redis

_pool = None


def _get_redis():
    global _pool
    if _pool is None:
        _pool = redis.ConnectionPool(host='localhost', port=6379, db=0)
    return redis.Redis(connection_pool=_pool, decode_responses=False)


def _make_digest_key(S):
    """Deterministic key for an identity set S (order-independent)."""
    canonical = "|".join(sorted(str(s) for s in S))
    h = hashlib.sha256(canonical.encode()).hexdigest()[:16]
    return f"ibe:digest:{h}"


def _serialize_matrix(mat):
    """numpy array -> bytes: 4B magic + 4B ndim + ndim*u4 shape + raw data."""
    arr = np.array(mat, dtype=np.int64)
    header = b'NP64'
    ndim = arr.ndim.to_bytes(4, 'little')
    shape = b''.join(d.to_bytes(4, 'little') for d in arr.shape)
    return header + ndim + shape + arr.tobytes()


def _deserialize_matrix(data):
    """bytes -> numpy array."""
    if data[:4] != b'NP64':
        raise ValueError("invalid serialized matrix")
    ndim = int.from_bytes(data[4:8], 'little')
    shape = tuple(int.from_bytes(data[8 + 4*i:12 + 4*i], 'little')
                  for i in range(ndim))
    offset = 8 + 4 * ndim
    return np.frombuffer(data[offset:], dtype=np.int64).reshape(shape).copy()


# ------------------------------------------------------------
# Commitment cache
# ------------------------------------------------------------

def cache_commitment(id_str, B, C_x):
    """Store pre-computed C_x = commit(construct_ID_vector(id, B))."""
    r = _get_redis()
    key = f"ibe:commit:{id_str}:{B}"
    r.set(key, _serialize_matrix(C_x))
    r.expire(key, 86400)  # 24h TTL


def get_commitment(id_str, B):
    """Retrieve cached C_x, or None on miss."""
    r = _get_redis()
    key = f"ibe:commit:{id_str}:{B}"
    data = r.get(key)
    if data is None:
        return None
    return _deserialize_matrix(data)


# ------------------------------------------------------------
# Digest cache
# ------------------------------------------------------------

def cache_digest(S, dig, y):
    """Store pre-computed digest and y-vector for identity set S."""
    r = _get_redis()
    key = _make_digest_key(S)
    pipe = r.pipeline()
    pipe.set(f"{key}:dig", _serialize_matrix(dig))
    pipe.set(f"{key}:y", _serialize_matrix(y.reshape(-1, 1)))
    pipe.expire(f"{key}:dig", 86400)
    pipe.expire(f"{key}:y", 86400)
    pipe.execute()


def get_digest(S):
    """Retrieve cached (dig, y) tuple, or (None, None) on miss."""
    r = _get_redis()
    key = _make_digest_key(S)
    pipe = r.pipeline()
    pipe.get(f"{key}:dig")
    pipe.get(f"{key}:y")
    dig_data, y_data = pipe.execute()
    if dig_data is None or y_data is None:
        return None, None
    dig = _deserialize_matrix(dig_data)
    y = _deserialize_matrix(y_data).flatten()
    return dig, y


# ------------------------------------------------------------
# Cache stats
# ------------------------------------------------------------

def cache_stats():
    r = _get_redis()
    keys = r.keys("ibe:*")
    commits = sum(1 for k in keys if b'commit' in k)
    digests = sum(1 for k in keys if b'digest' in k)
    memory = r.info('memory')
    return {
        "total_keys": len(keys),
        "commits": commits,
        "digests": digests // 2,  # each digest has dig + y
        "used_memory": memory.get('used_memory_human', 'N/A'),
    }


def flush_cache():
    """Clear all IBE cache entries."""
    r = _get_redis()
    keys = r.keys("ibe:*")
    if keys:
        r.delete(*keys)
    return len(keys)
