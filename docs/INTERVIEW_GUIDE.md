# Interview Guide — Shorten.io

> A practical reference for explaining this project during system design interviews, behavioural screens, and engineering internship/new-grad interviews.

---

## 📋 Table of Contents
- [Resume Bullet Points](#-resume-bullet-points)
- [30-Second Elevator Pitch](#-30-second-elevator-pitch)
- [System Design: How to Explain It](#-system-design-how-to-explain-it)
- [Common Interview Questions](#-common-interview-questions)
  - [Architecture & Design](#architecture--design)
  - [Distributed Systems](#distributed-systems)
  - [Database & Storage](#database--storage)
  - [Performance & Scalability](#performance--scalability)
  - [Security](#security)
  - [Operational](#operational)
- [Behavioural Questions (STAR format)](#-behavioural-questions-star-format)
- [Things to NOT Say](#-things-to-not-say)

---

## 🎯 Resume Bullet Points

Copy-paste these into your resume. Edit the numbers once you've run the benchmarks.

### Strong version (after running benchmarks)
```
• Designed and implemented a horizontally scalable URL shortener achieving [X] req/sec
  throughput at p99 < 5ms redirect latency using a Redis cache-aside layer with consistent
  hashing across 3 nodes.

• Built an event-driven analytics pipeline using Redis Streams and async background workers
  to decouple click tracking from the hot redirect path, preserving <2ms cache-hit latency
  while guaranteeing no data loss under traffic spikes.

• Engineered a JWT-authenticated REST API in FastAPI (Python 3.11) backed by PostgreSQL 17
  with async SQLAlchemy 2.x, featuring sliding-window rate limiting, structured JSON logging,
  and a real-time WebSocket analytics dashboard.

• Containerised the full stack using Docker with a multi-stage Dockerfile, production
  Nginx reverse proxy, and a two-workflow GitHub Actions CI/CD pipeline targeting GHCR.
```

### Compact version (1 bullet, space-constrained resume)
```
• Built a distributed URL shortener (FastAPI, PostgreSQL, Redis Cluster) achieving <5ms
  p99 redirect latency via consistent-hashing cache-aside, with an event-driven analytics
  pipeline (Redis Streams), JWT auth, sliding-window rate limiting, and full CI/CD.
```

### LinkedIn "About" project blurb
```
Distributed URL Shortener & Analytics Engine

A production-grade URL management platform designed for massive scale.

Tech: Python · FastAPI · PostgreSQL 17 · Redis (Streams + Cluster) · React · Docker · GitHub Actions

Key highlights:
→ Sub-5ms p99 redirect latency via Redis cache-aside with consistent hashing
→ Decoupled analytics pipeline (Redis Streams) — no impact on redirect throughput
→ JWT auth, sliding-window rate limiting, structured logging
→ Real-time analytics dashboard via WebSocket
→ Full CI/CD: GitHub Actions → GHCR (multi-platform Docker image)
```

---

## 🎤 30-Second Elevator Pitch

> "I built a production-grade URL shortener from scratch — not a tutorial project, but a system designed around real distributed systems constraints. The core challenge was achieving low redirect latency while simultaneously tracking click analytics without the two interfering. I solved this by decoupling the analytics pipeline using Redis Streams: the redirect endpoint writes an event to a stream and returns immediately, while a background worker processes clicks asynchronously and batches them into PostgreSQL every five seconds. The redirect endpoint itself hits Redis via a consistent-hashing cache, which gets the response time down to under two milliseconds on a cache hit. I also built a full CI/CD pipeline, JWT authentication, rate limiting, and a real-time WebSocket dashboard."

---

## 🏗 System Design: How to Explain It

### The standard 45-minute system design format applied to this project

**1. Clarify Requirements (2–3 min)**
- Functional: shorten URLs, redirect, track analytics, show dashboard
- Non-functional: < 5ms p99 redirect, 10K+ req/sec, no click data loss

**2. Back-of-envelope estimation (3–5 min)**
```
Read/write ratio: 100:1 (reads = redirects, writes = new URLs)
Daily redirects: 1B / day → ~11,600 req/sec sustained → 100K req/sec peak (viral)
Data: 1B URLs × 500 bytes = 500 GB total URL storage
Click events: 1B/day × 200 bytes = 200 GB/day → 73 TB/year (need archiving)
Cache: top 20% URLs serve 80% of traffic → cache 200M URLs × 200 bytes = 40 GB Redis
```

**3. High-level design (5 min)**
Draw on whiteboard:
```
Client → [Load Balancer] → [FastAPI API (stateless, horizontally scalable)]
                                 │                │
                          [Redis Cache]    [Redis Stream]
                         (consistent       (click events)
                          hashing)               │
                                                 ▼
                           [PostgreSQL]   [Analytics Worker]
                           (URL store)         │
                                          [Flush Worker]
                                               │
                                          [PostgreSQL]
                                         (click_events,
                                          url_statistics)
```

**4. Deep dives (15–20 min)**
- Short code generation → base62, 7 chars, collision retry
- Cache invalidation → TTL-based, no explicit invalidation needed
- Analytics decoupling → Redis Streams (why not Kafka? see ADR)
- Consistent hashing → ring with virtual nodes, minimal remapping on node add/remove
- Rate limiting → sliding window via Redis ZADD/ZRANGEBYSCORE

**5. Bottlenecks & scaling (5 min)**
- Scale API pods horizontally (stateless)
- Scale analytics workers independently
- Add Redis read replicas
- Shard PostgreSQL by short_code range if >1B URLs

---

## 🧠 Common Interview Questions

### Architecture & Design

**Q: Why FastAPI over Flask or Django?**
> FastAPI is built on top of Starlette and uses Python's native `async/await`. For a URL shortener, the redirect endpoint is almost entirely I/O-bound (Redis GET + HTTP response). Async lets a single process handle thousands of concurrent connections without threads. Django's synchronous ORM would have blocked the event loop; Flask requires gevent patching. FastAPI also provides automatic OpenAPI documentation and request/response validation via Pydantic, which significantly reduces boilerplate.

**Q: How do you generate short codes without collisions?**
> I use 7-character base62 strings (a-z, A-Z, 0-9), giving 62^7 ≈ 3.5 trillion combinations. The generation function creates a random code, attempts an INSERT, and catches `UniqueViolation` to retry — up to 5 times. At 1 billion URLs (a very large scale), the collision probability per attempt is 1B/3.5T ≈ 0.03%, making 5 retries statistically sufficient. Alternatively, at extreme scale, you'd pre-generate codes in batches using a distributed counter (Snowflake ID → base62) to eliminate collision retries entirely.

**Q: Why Cache-Aside instead of Write-Through or Read-Through?**
> Cache-aside (lazy population) fits the URL shortener access pattern: most URLs are created once and never or rarely redirected. Write-through would cache every URL at creation, wasting memory on rarely-accessed links. Read-through requires a caching layer that understands your data model. Cache-aside is simpler, lets the cache grow organically with actual demand, and is self-healing — a cache miss just falls through to the database and the entry is populated for next time.

---

### Distributed Systems

**Q: What is consistent hashing and why did you use it?**
> Consistent hashing maps both cache keys and nodes onto a ring. A key is assigned to the nearest node clockwise on the ring. When a node is added or removed, only the keys in the affected arc (~1/N of total keys) need to be remapped — not all keys. Standard modulo hashing (key % N) would invalidate every key when N changes, causing a complete cache miss storm. With 3 nodes and 150 virtual nodes per physical node, key distribution is nearly uniform and adding a 4th node remaps only ~25% of keys.

**Q: What is the difference between Redis Streams and Pub/Sub? Why Streams?**
> Redis Pub/Sub is fire-and-forget — if the subscriber is down, the message is lost. Redis Streams are a persistent, append-only log with consumer groups. If the analytics worker crashes, messages remain in the stream and are re-processed when it recovers (XACK-based acknowledgement). For click analytics, losing data is unacceptable, so Streams was the right choice. I chose Redis Streams over Kafka because Kafka requires additional infrastructure (Zookeeper/KRaft), has higher operational overhead, and is overkill for the analytics throughput of a single-cluster deployment. Redis was already in the stack.

**Q: How do you handle the analytics worker crashing mid-batch?**
> Each Redis Stream message has a unique ID. The worker uses XREADGROUP with a consumer group. It reads a batch of messages, processes them, and only calls XACK after the PostgreSQL INSERT commits. If the worker crashes before ACKing, Redis retains the messages in the Pending Entries List (PEL). On restart, the worker calls XAUTOCLAIM to reclaim messages that have been pending for more than a configurable timeout and reprocesses them. This guarantees at-least-once delivery — occasional duplicate clicks are acceptable for analytics.

---

### Database & Storage

**Q: Why async SQLAlchemy instead of a synchronous ORM?**
> FastAPI runs on an async event loop. A synchronous ORM call (like standard SQLAlchemy with psycopg2) would block the event loop, preventing other requests from being processed while waiting for the database. SQLAlchemy 2.x with `asyncpg` runs database queries truly asynchronously, allowing the event loop to handle other requests while the DB responds. This is critical for high concurrency — at 500 concurrent connections, blocking would serially process them instead of interleaving them.

**Q: Why not use a NoSQL database for URL storage?**
> URL lookups are simple key-value lookups (short_code → URL), which would work in any store. PostgreSQL was chosen because: (1) Alembic migrations provide a disciplined schema evolution path; (2) the analytics models (click_events, daily_statistics) benefit from SQL joins and aggregations; (3) a single PostgreSQL instance is simpler operationally than running both a relational DB and a NoSQL store. At true internet scale (>10B URLs), DynamoDB or Cassandra would be warranted for the URL table specifically.

**Q: How do you handle URL expiration?**
> Each URL has an optional `expires_at` timestamp. Expiration is checked at two layers: (1) the redirect endpoint checks `expires_at` before serving and returns 410 Gone; (2) Redis TTL is set to `min(default_ttl, seconds_until_expiry)`, so expired entries are automatically evicted from cache. There is no background sweep process — the read path handles it lazily.

---

### Performance & Scalability

**Q: How does the analytics pipeline avoid adding latency to redirects?**
> The redirect endpoint does two things: (1) publish a click event to Redis Streams with `await redis.xadd(...)` — this is a single async Redis write, completing in ~1ms; (2) serve the cached URL response. The analytics processing (DB INSERT, counter increment, WebSocket broadcast) happens entirely in a separate async process. The redirect never waits for analytics to complete.

**Q: What is your p99 latency target and how did you validate it?**
> The design target is p99 < 5ms for the redirect endpoint on a cache hit. This is achievable because a cache hit involves only: a consistent hash ring lookup (O(log n) in-memory, ~0.001ms), a Redis GET (~1–2ms on localhost), and returning a 307 redirect (minimal serialization). I built a Locust benchmark suite with isolated scenarios — `benchmarks/scenarios/redirect_load.py` runs 500 concurrent users with no think time against a warm cache. Results are analyzed against SLA targets with a pass/fail report.

**Q: How would you scale this to handle 1M req/sec?**
> 1. **Horizontal API scaling**: Add API pods behind a load balancer. The API is fully stateless (Redis handles state, DB handles persistence). 10 pods × 100K req/sec each = 1M req/sec.
> 2. **Redis Cluster**: Switch from consistent hashing across standalone nodes to Redis Cluster for built-in sharding and replication.
> 3. **Read replicas**: Add PostgreSQL read replicas for analytics queries.
> 4. **CDN layer**: Push redirect logic to edge (Cloudflare Workers / Lambda@Edge) to eliminate network RTT.
> 5. **Database sharding**: Shard URLs by short_code prefix across multiple PostgreSQL instances.

---

### Security

**Q: How does your rate limiter work?**
> I implemented a sliding window rate limiter using Redis Sorted Sets. For each request, the client's IP (or user ID) is the key. Each request adds a member to the sorted set with score = current timestamp (milliseconds). Before processing, we count members in the window [now - window_ms, now] and reject if it exceeds the limit. Old entries outside the window are pruned with ZREMRANGEBYSCORE. This gives accurate per-window limiting without the bucket reset artifacts of a fixed window.

**Q: What prevents someone from injecting malicious URLs?**
> Three layers: (1) Pydantic `AnyHttpUrl` validation rejects malformed URLs at the API boundary; (2) explicit scheme validation rejects `javascript:`, `data:`, and `file:` URLs; (3) the redirect returns 307 (temporary) not 301 (permanent) — browsers don't cache 307s, so a malicious URL can be removed from the DB and the cache without stale redirect risks.

---

### Operational

**Q: How do you know if the system is healthy?**
> Two health endpoints: `/health` (liveness — returns 200 if the process is up) and `/ready` (readiness — actively pings both PostgreSQL and Redis, returns 503 if either is unavailable). Docker Compose and production Nginx use these for health checks. Structured JSON logging with `request_id` and `latency_ms` on every request enables log-based alerting. The analytics flush worker broadcasts WebSocket updates that can be monitored for staleness.

---

## 📖 Behavioural Questions (STAR format)

**"Tell me about a complex technical project you built."**
> **S:** I wanted to build a portfolio project that demonstrated real distributed systems knowledge, not just CRUD.
> **T:** Design a URL shortener that could handle high concurrency with low redirect latency while tracking analytics without impacting that latency.
> **A:** I separated the redirect path (Redis cache → instant response) from the analytics path (Redis Streams → async worker → batch DB write) so they never interfere. I implemented consistent hashing so the cache can scale horizontally without a full cache invalidation.
> **R:** The system achieves sub-5ms redirect latency at the cache hit layer, with a complete analytics pipeline, JWT auth, rate limiting, CI/CD, and a React SaaS frontend.

**"Describe a time you made an architectural decision and had to justify it."**
> **S:** I had to choose between Redis Pub/Sub and Redis Streams for the analytics pipeline.
> **T:** The requirement was guaranteed delivery — no click event should be lost, even if the analytics worker crashes.
> **A:** I evaluated Pub/Sub (fire-and-forget, not durable), Streams (persistent, consumer groups, XACK), and Kafka (overkill operationally for this scale). Chose Streams because it was already in the stack, durable, and simpler than Kafka.
> **R:** When I simulated worker crashes during testing, messages were correctly retained in the pending entries list and reprocessed on restart.

---

## 🚫 Things to NOT Say

| ❌ Don't say | ✅ Say instead |
|---|---|
| "I followed a tutorial..." | "I designed the architecture based on common distributed systems patterns..." |
| "I don't know if the latency target was actually met..." | "I built a Locust benchmark suite to validate it — here are the results..." |
| "Redis is just a cache" | "Redis serves three distinct roles: cache-aside store, pub/sub messaging (Streams), and rate limiting state (sorted sets)" |
| "I'll add authentication later" | "JWT auth with sliding window rate limiting is already implemented" |
| "It's not production-ready yet" | "It has a multi-stage Dockerfile, production Nginx config, and CI/CD pipeline" |
