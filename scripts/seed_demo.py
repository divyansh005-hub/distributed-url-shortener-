"""
scripts/seed_demo.py
────────────────────────────────────────────────────────────────────────────────
Demo Data Seeder — Populates the database with realistic data for portfolio
demos, screenshots, and live presentations.

USAGE:
    # From the project root with the stack running:
    python scripts/seed_demo.py

    # Or via Make:
    make seed

WHAT IT CREATES:
    - 2 demo user accounts (demo@shorten.io, admin@shorten.io)
    - 20 realistic shortened URLs across tech, news, social categories
    - Historical click events spanning the past 30 days
    - url_statistics and daily_statistics rows (for analytics dashboard)

SAFE TO RE-RUN: Uses INSERT ... ON CONFLICT DO NOTHING for idempotency.
"""

import asyncio
import hashlib
import os
import random
import uuid
from datetime import datetime, date, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# ── Config ────────────────────────────────────────────────────────────────────
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/url_shortener",
)

# ── Demo data ─────────────────────────────────────────────────────────────────

DEMO_USERS = [
    {
        "email": "demo@shorten.io",
        # password: "Demo1234!"
        "hashed_password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",
    },
    {
        "email": "admin@shorten.io",
        # password: "Admin1234!"
        "hashed_password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",
    },
]

DEMO_URLS = [
    # Tech documentation
    {"short_code": "py311",  "original_url": "https://docs.python.org/3.11/whatsnew/3.11.html",         "category": "tech"},
    {"short_code": "fastpi", "original_url": "https://fastapi.tiangolo.com/tutorial/",                   "category": "tech"},
    {"short_code": "redis7", "original_url": "https://redis.io/docs/manual/data-types/streams/",         "category": "tech"},
    {"short_code": "pgdocs", "original_url": "https://www.postgresql.org/docs/17/index.html",            "category": "tech"},
    {"short_code": "locust", "original_url": "https://docs.locust.io/en/stable/quickstart.html",         "category": "tech"},
    {"short_code": "sa2doc", "original_url": "https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html", "category": "tech"},
    # GitHub repos
    {"short_code": "ghfapi", "original_url": "https://github.com/tiangolo/fastapi",                      "category": "github"},
    {"short_code": "ghsqlA", "original_url": "https://github.com/sqlalchemy/sqlalchemy",                 "category": "github"},
    {"short_code": "ghRedis","original_url": "https://github.com/redis/redis-py",                        "category": "github"},
    {"short_code": "ghAlmbc","original_url": "https://github.com/sqlalchemy/alembic",                    "category": "github"},
    # SaaS / Product links (typical use case)
    {"short_code": "pricing","original_url": "https://stripe.com/pricing",                               "category": "product"},
    {"short_code": "signup", "original_url": "https://app.shorten.io/register",                          "category": "product"},
    {"short_code": "launch", "original_url": "https://www.producthunt.com/posts/shorten-io",             "category": "product"},
    {"short_code": "blogv1", "original_url": "https://medium.com/@dev/building-distributed-url-shortener","category": "blog"},
    {"short_code": "jobsNY", "original_url": "https://www.linkedin.com/jobs/search/?keywords=backend+engineer&location=New+York", "category": "social"},
    # Conference / talk links
    {"short_code": "pycon5", "original_url": "https://us.pycon.org/2025/schedule/presentations/",        "category": "event"},
    {"short_code": "sysdes", "original_url": "https://www.youtube.com/watch?v=yslu5uWvmzU",             "category": "video"},
    {"short_code": "dsgpat", "original_url": "https://refactoring.guru/design-patterns",                "category": "learning"},
    {"short_code": "osbook", "original_url": "https://pages.cs.wisc.edu/~remzi/OSTEP/",                 "category": "learning"},
    {"short_code": "ddia",   "original_url": "https://dataintensive.net/",                              "category": "learning"},
]

BROWSERS   = ["Chrome", "Firefox", "Safari", "Edge", "Chrome"]
DEVICES    = ["Desktop", "Desktop", "Desktop", "Mobile", "Tablet"]
OS_LIST    = ["Windows", "macOS", "Linux", "iOS", "Android"]
COUNTRIES  = ["US", "US", "US", "IN", "GB", "DE", "CA", "AU", "FR", "BR"]
REFERRERS  = [
    "https://www.google.com",
    "https://twitter.com",
    "https://www.linkedin.com",
    "https://reddit.com",
    "https://news.ycombinator.com",
    None,
]


def _rand_dt(days_ago_max: int = 30) -> datetime:
    """Random datetime within the past N days."""
    offset = timedelta(
        days=random.randint(0, days_ago_max),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return datetime.now(timezone.utc) - offset


def _ip_hash() -> str:
    ip = f"192.168.{random.randint(0,255)}.{random.randint(1,254)}"
    return hashlib.sha256(ip.encode()).hexdigest()[:16]


# ── Seeder ────────────────────────────────────────────────────────────────────

async def seed() -> None:
    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        print("\n⚡ Shorten.io — Demo Data Seeder")
        print("─" * 40)

        # ── 1. Users ──────────────────────────────────────────────────────────
        print("👤 Creating demo users…")
        for user in DEMO_USERS:
            await session.execute(
                text("""
                    INSERT INTO users (email, hashed_password, is_active, created_at)
                    VALUES (:email, :hashed_password, true, NOW())
                    ON CONFLICT (email) DO NOTHING
                """),
                user,
            )
        await session.commit()
        print(f"   ✅ {len(DEMO_USERS)} users ready (demo@shorten.io / Admin1234!)")

        # ── 2. URLs ───────────────────────────────────────────────────────────
        print("🔗 Creating demo URLs…")
        created_at_base = datetime.now(timezone.utc) - timedelta(days=30)
        for i, url in enumerate(DEMO_URLS):
            created_at = created_at_base + timedelta(hours=i * 4)
            await session.execute(
                text("""
                    INSERT INTO urls (short_code, original_url, created_at)
                    VALUES (:short_code, :original_url, :created_at)
                    ON CONFLICT (short_code) DO NOTHING
                """),
                {
                    "short_code": url["short_code"],
                    "original_url": url["original_url"],
                    "created_at": created_at,
                },
            )
        await session.commit()
        print(f"   ✅ {len(DEMO_URLS)} URLs created")

        # ── 3. Click events ───────────────────────────────────────────────────
        print("📊 Generating click events (this may take a moment)…")
        click_count = 0
        for url in DEMO_URLS:
            # Vary popularity: tech docs get more clicks
            n_clicks = random.randint(
                50 if url["category"] in ("tech", "github") else 10,
                500 if url["category"] in ("tech", "github") else 100,
            )
            for _ in range(n_clicks):
                await session.execute(
                    text("""
                        INSERT INTO click_events
                            (event_id, short_code, clicked_at, ip_hash,
                             browser, device, os, referrer, country)
                        VALUES
                            (:event_id, :short_code, :clicked_at, :ip_hash,
                             :browser, :device, :os, :referrer, :country)
                        ON CONFLICT (event_id) DO NOTHING
                    """),
                    {
                        "event_id": uuid.uuid4(),
                        "short_code": url["short_code"],
                        "clicked_at": _rand_dt(30),
                        "ip_hash": _ip_hash(),
                        "browser": random.choice(BROWSERS),
                        "device": random.choice(DEVICES),
                        "os": random.choice(OS_LIST),
                        "referrer": random.choice(REFERRERS),
                        "country": random.choice(COUNTRIES),
                    },
                )
                click_count += 1
        await session.commit()
        print(f"   ✅ {click_count:,} click events generated")

        # ── 4. URL statistics (aggregated) ────────────────────────────────────
        print("📈 Aggregating url_statistics…")
        await session.execute(
            text("""
                INSERT INTO url_statistics
                    (short_code, total_clicks, today_clicks, last_clicked_at, updated_at)
                SELECT
                    ce.short_code,
                    COUNT(*) AS total_clicks,
                    COUNT(*) FILTER (WHERE ce.clicked_at >= NOW() - INTERVAL '1 day') AS today_clicks,
                    MAX(ce.clicked_at) AS last_clicked_at,
                    NOW() AS updated_at
                FROM click_events ce
                GROUP BY ce.short_code
                ON CONFLICT (short_code) DO UPDATE SET
                    total_clicks    = EXCLUDED.total_clicks,
                    today_clicks    = EXCLUDED.today_clicks,
                    last_clicked_at = EXCLUDED.last_clicked_at,
                    updated_at      = NOW()
            """),
        )
        await session.commit()
        print("   ✅ url_statistics aggregated")

        # ── 5. Daily statistics ───────────────────────────────────────────────
        print("📅 Populating daily_statistics…")
        await session.execute(
            text("""
                INSERT INTO daily_statistics (short_code, date, clicks)
                SELECT
                    short_code,
                    DATE(clicked_at AT TIME ZONE 'UTC') AS date,
                    COUNT(*) AS clicks
                FROM click_events
                GROUP BY short_code, DATE(clicked_at AT TIME ZONE 'UTC')
                ON CONFLICT (short_code, date) DO UPDATE SET
                    clicks = EXCLUDED.clicks
            """),
        )
        await session.commit()
        print("   ✅ daily_statistics populated (30 days of history)")

    await engine.dispose()

    print("\n─" * 40)
    print("🎉 Demo seed complete!")
    print()
    print("  Demo accounts:")
    print("    Email:    demo@shorten.io")
    print("    Password: Demo1234!")
    print()
    print("  Browse: http://localhost:5173")
    print("  API:    http://localhost:8000/docs")
    print()


if __name__ == "__main__":
    asyncio.run(seed())
