# Architecture Decision Records — Shorten.io

> ADRs (Architecture Decision Records) document the significant technical decisions made in this project, the context in which they were made, the alternatives considered, and the rationale for the final choice.
>
> Format: [MADR](https://adr.github.io/madr/) (Markdown Architectural Decision Records)

---

## ADR-001: Async Python Runtime (FastAPI + asyncpg)

**Status:** Accepted  
**Date:** Phase 1

### Context

A URL shortener's redirect endpoint is almost entirely I/O-bound: it reads from Redis (or the DB on a cache miss) and returns an HTTP response. The choice of runtime model (sync vs async) directly determines maximum concurrent throughput.

### Decision

Use **FastAPI** with **SQLAlchemy 2.x async** + **asyncpg** as the database driver.

### Alternatives Considered

| Option | Pros | Cons |
|---|---|---|
| Flask + psycopg2 (sync) | Simple, mature | Blocks event loop; requires threads/gunicorn workers for concurrency |
| Django + channels | Built-in WebSocket | Heavy ORM, sync-first, overengineered for this use case |
| FastAPI + psycopg2 (sync) | FastAPI routing + simple driver | Sync driver blocks the async event loop |
| FastAPI + asyncpg (chosen) | Fully async, high performance | Slightly more complex session management |

### Consequences

- Single worker process handles hundreds of concurrent connections without OS threads.
- AsyncSession must be dependency-injected correctly to avoid cross-request contamination.
- Libraries not yet offering async APIs (e.g., standard bcrypt) must be run in a thread pool executor.

---

## ADR-002: Redis Cache-Aside Pattern

**Status:** Accepted  
**Date:** Phase 2

### Context

Every redirect request requires resolving a short_code to an original_url. Without caching, every redirect would hit PostgreSQL, creating a DB bottleneck at high throughput. The caching strategy must be simple, correct, and handle TTL-based expiry.

### Decision

Use the **Cache-Aside (Lazy Loading)** pattern:
1. On redirect: check Redis first.
2. On hit: return immediately (Redis GET only).
3. On miss: query PostgreSQL, populate Redis, return.

### Alternatives Considered

| Pattern | Description | Why Rejected |
|---|---|---|
| **Write-Through** | Populate cache on every write | Caches all URLs regardless of access frequency; wastes memory |
| **Read-Through** | Cache layer handles DB fallback transparently | Requires a caching middleware layer; adds complexity |
| **Write-Behind** | DB writes go to cache first, flushed async | Risk of data loss; complex durability guarantees |
| **Cache-Aside (chosen)** | Application manages cache explicitly | Simple, correct, demand-driven |

### Consequences

- Cache grows with actual access patterns (hot URLs cached, cold URLs not).
- First request to a URL (cache miss) has higher latency (~10ms) than subsequent requests (~2ms).
- Cache is self-healing: if Redis is flushed, it re-populates transparently.

---

## ADR-003: Consistent Hashing for Redis Cluster

**Status:** Accepted  
**Date:** Phase 2

### Context

Running a single Redis node is a single point of failure and limits cache capacity. Multiple Redis nodes are needed for reliability and scalability. Keys must be distributed across nodes deterministically.

### Decision

Implement **consistent hashing with virtual nodes** over 3 standalone Redis nodes.

Each physical node is represented by 150 virtual nodes on the ring. A key is assigned to the nearest virtual node clockwise, then mapped to its physical node.

### Alternatives Considered

| Option | Pros | Cons |
|---|---|---|
| **Redis Cluster** (official) | Production-proven, built-in sharding | Requires 6 nodes minimum (3 primary + 3 replica); complex setup |
| **Standard modulo (key % N)** | Simple | Remaps all keys on node add/remove → cache miss storm |
| **Rendezvous hashing** | No ring data structure needed | Higher computation per lookup |
| **Consistent hashing (chosen)** | Simple to implement; minimal remapping | Custom implementation (potential bugs vs battle-tested) |

### Consequences

- Adding a 4th node remaps only ~25% of keys (not all).
- 150 virtual nodes per physical node gives ≈ uniform distribution (< 5% deviation per node).
- The ring lookup is O(log n) binary search in-memory — negligible overhead.

---

## ADR-004: Redis Streams for Analytics Events

**Status:** Accepted  
**Date:** Phase 3

### Context

Click events must be tracked on every redirect without adding latency to the redirect path. The analytics pipeline must guarantee no data loss even if the analytics worker crashes.

### Decision

Use **Redis Streams** (`XADD`/`XREADGROUP`/`XACK`) as the event bus between the redirect endpoint (producer) and the analytics worker (consumer).

### Alternatives Considered

| Option | Durability | Latency Added | Operational Complexity |
|---|---|---|---|
| **Synchronous DB INSERT** | High | ~10ms (blocks redirect) | Low |
| **Redis Pub/Sub** | None (fire-and-forget) | ~1ms | Low |
| **FastAPI BackgroundTask** | Low (lost on process restart) | Negligible | Low |
| **Kafka** | High | ~1ms | Very High (separate cluster) |
| **Redis Streams (chosen)** | High (persistent log + PEL) | ~1ms | Low (already in stack) |

### Why not Kafka?

Kafka would be appropriate at 100K+ events/second sustained. For this project's scale, Kafka requires a separate cluster (Zookeeper/KRaft + 3 brokers minimum), adds significant operational complexity, and provides no meaningful advantage over Redis Streams. The principle of minimal stack footprint was applied.

### Consequences

- Consumer groups provide at-least-once delivery semantics.
- Crashed workers recover via XAUTOCLAIM on Pending Entries List.
- Occasional duplicate events (if worker crashes mid-batch) are acceptable for analytics counters.
- Stream memory is bounded: entries are acknowledged and trimmed periodically.

---

## ADR-005: Batched Statistics with a Flush Worker

**Status:** Accepted  
**Date:** Phase 3

### Context

Inserting a `url_statistics` row update for every single click event would hammer PostgreSQL with UPDATE statements proportional to redirect throughput. At 10K req/sec, that's 10K UPDATE/sec — far beyond sustainable write throughput.

### Decision

Use an in-Redis counter pattern with a dedicated **flush worker**:

1. Analytics worker: `INCR clicks:<short_code>` in Redis (atomic, O(1), ~0.1ms).
2. Flush worker: every 5 seconds, reads all counters, performs bulk `UPDATE url_statistics` in PostgreSQL, resets counters.

### Consequences

- PostgreSQL receives ~12 write batches/minute instead of 10K writes/second.
- Statistics have up to 5-second staleness (acceptable for a dashboard).
- WebSocket broadcast is triggered by the flush worker (after DB write), so the dashboard reflects confirmed data.
- Redis INCR is atomic — no lost increments under concurrent analytics workers.

---

## ADR-006: Sliding Window Rate Limiting via Redis ZADD

**Status:** Accepted  
**Date:** Phase 3.2

### Context

Unauthenticated API endpoints (URL creation, auth) must be rate-limited to prevent abuse without requiring a separate rate limiting service.

### Decision

Implement a **sliding window** rate limiter backed by Redis Sorted Sets:

```python
# Pseudocode
ZADD key score=now_ms member=request_id
ZREMRANGEBYSCORE key 0 (now_ms - window_ms)
count = ZCARD key
if count > limit: reject (429)
```

### Alternatives Considered

| Algorithm | Accuracy | Burst Handling | Complexity |
|---|---|---|---|
| **Fixed Window** | Low (boundary burst) | Allows 2× limit at window boundary | Low |
| **Token Bucket** | High | Allows controlled bursting | Medium |
| **Leaky Bucket** | High | Smooth, no bursting | Medium |
| **Sliding Window (chosen)** | High | Accurate per-window limiting | Low |

### Consequences

- Redis ZADD/ZRANGEBYSCORE operations are O(log N) — negligible overhead per request.
- Memory usage: O(requests per window per client) — bounded by the rate limit itself.
- Two Redis round trips per request (ZADD + ZCARD) vs one (INCR) for fixed window — acceptable.

---

## ADR-007: JWT Authentication (Stateless)

**Status:** Accepted  
**Date:** Phase 3.2

### Context

URL shorteners can benefit from user accounts (link ownership, analytics dashboard access). Authentication must be stateless for horizontal scaling — no session store required.

### Decision

Use **JWT (JSON Web Tokens)** with HS256 signing, issued on login, validated on every protected request.

### Alternatives Considered

| Option | Scalability | Logout Support | Complexity |
|---|---|---|---|
| **Session cookies + DB** | Low (session lookup on each request) | Easy (delete session) | Low |
| **JWT (chosen)** | High (no lookup, stateless) | Hard (tokens valid until expiry) | Medium |
| **OAuth2 (third-party)** | High | Delegated | High (external dependency) |

### Trade-off Accepted

JWTs cannot be instantly revoked (until expiry). Mitigation: short token expiry (configurable) + refresh token pattern (not implemented — future work). For a portfolio project, this trade-off is explicitly acceptable and worth discussing in interviews as a known limitation.

### Consequences

- Every API pod can validate tokens without a central session store.
- `python-jose` handles JWT signing/verification with standard algorithms.
- Passwords stored as bcrypt hashes with cost factor 12.

---

## ADR-008: Multi-Stage Dockerfile

**Status:** Accepted  
**Date:** Phase 5 Sprint 3

### Context

The production Docker image must be small (fast pull, small attack surface) while still being able to install packages that require C compilation (asyncpg uses C extensions, bcrypt requires libffi).

### Decision

Two-stage build:
- **Stage 1 (builder):** Full build environment with `gcc`, `libpq-dev`. Installs all packages.
- **Stage 2 (runtime):** Minimal `python:3.11-slim` image. Copies only the installed packages from builder.

### Consequences

- Final image size reduced from ~800 MB (with build tools) to ~200 MB.
- Non-root user (`appuser`) eliminates container privilege escalation risk.
- Build tools (gcc, make, headers) are absent from the runtime image — smaller attack surface.

---

## Future ADRs (Documented as "Considered, Not Implemented")

| Decision | Chosen Direction | Rationale |
|---|---|---|
| Short code generation at scale | Pre-generated batch from distributed counter (Snowflake ID → base62) | Eliminates collision retries under heavy write load |
| CDN-layer redirects | Cloudflare Workers / Lambda@Edge | Would bring redirect latency to < 1ms globally by eliminating network RTT |
| Database sharding | Shard by short_code prefix across PostgreSQL instances | Needed only at >10B URLs |
| Kafka vs Redis Streams | Kafka if sustained analytics > 100K events/sec | Not warranted at current scale |
| Kubernetes | Helm chart with HPA | Better multi-node orchestration than Docker Compose at large scale |
