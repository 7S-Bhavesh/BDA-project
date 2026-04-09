"""
schema.py — Cassandra Keyspace & Table Definitions
Social Network Data Storage using Cassandra

Run this FIRST to initialize the database schema.
"""

from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

# ─── Connection Settings ───────────────────────────────────────────────────────
CASSANDRA_HOSTS = ["127.0.0.1"]
CASSANDRA_PORT  = 9042
KEYSPACE        = "social_network"

# ─── CQL Statements ────────────────────────────────────────────────────────────

CREATE_KEYSPACE = f"""
CREATE KEYSPACE IF NOT EXISTS {KEYSPACE}
WITH replication = {{
    'class': 'SimpleStrategy',
    'replication_factor': 1
}};
"""

# Table 1 — Users (profile lookup by user_id)
CREATE_USERS = """
CREATE TABLE IF NOT EXISTS social_network.users (
    user_id    UUID PRIMARY KEY,
    username   TEXT,
    email      TEXT,
    bio        TEXT,
    location   TEXT,
    avatar_url TEXT,
    created_at TIMESTAMP
);
"""

# Table 1b — User Stats (COUNTER columns must be in their own table or mixed carefully)
CREATE_USER_STATS = """
CREATE TABLE IF NOT EXISTS social_network.user_stats (
    user_id         UUID PRIMARY KEY,
    followers_count COUNTER,
    following_count COUNTER,
    posts_count     COUNTER
);
"""

# Table 2 — Posts (query: "get all posts by a user")
CREATE_POSTS = """
CREATE TABLE IF NOT EXISTS social_network.posts (
    user_id    UUID,
    post_id    TIMEUUID,
    content    TEXT,
    hashtags   LIST<TEXT>,
    likes      INT,
    retweets   INT,
    media_url  TEXT,
    created_at TIMESTAMP,
    PRIMARY KEY (user_id, post_id)
) WITH CLUSTERING ORDER BY (post_id DESC);
"""

# Table 3 — Followers (query: "who follows user X?")
CREATE_FOLLOWERS = """
CREATE TABLE IF NOT EXISTS social_network.followers (
    user_id       UUID,
    follower_id   UUID,
    username      TEXT,
    followed_at   TIMESTAMP,
    PRIMARY KEY (user_id, follower_id)
);
"""

# Table 4 — Following (query: "who does user X follow?")
CREATE_FOLLOWING = """
CREATE TABLE IF NOT EXISTS social_network.following (
    user_id      UUID,
    followee_id  UUID,
    username     TEXT,
    followed_at  TIMESTAMP,
    PRIMARY KEY (user_id, followee_id)
);
"""

# Table 5 — User Timeline (home feed, denormalized for fast reads)
# Stores posts from people the user follows
CREATE_USER_TIMELINE = """
CREATE TABLE IF NOT EXISTS social_network.user_timeline (
    user_id    UUID,
    post_id    TIMEUUID,
    author_id  UUID,
    author     TEXT,
    content    TEXT,
    hashtags   LIST<TEXT>,
    likes      INT,
    created_at TIMESTAMP,
    PRIMARY KEY (user_id, post_id)
) WITH CLUSTERING ORDER BY (post_id DESC);
"""

# Table 6 — Hashtag Index (query: "get posts with hashtag #cassandra")
CREATE_HASHTAG_POSTS = """
CREATE TABLE IF NOT EXISTS social_network.hashtag_posts (
    hashtag    TEXT,
    post_id    TIMEUUID,
    user_id    UUID,
    username   TEXT,
    content    TEXT,
    likes      INT,
    created_at TIMESTAMP,
    PRIMARY KEY (hashtag, post_id)
) WITH CLUSTERING ORDER BY (post_id DESC);
"""

# Table 7 — User Activity / Notification Feed
CREATE_USER_ACTIVITY = """
CREATE TABLE IF NOT EXISTS social_network.user_activity (
    user_id      UUID,
    activity_id  TIMEUUID,
    activity_type TEXT,   -- 'like', 'follow', 'retweet', 'mention'
    actor_id     UUID,
    actor_name   TEXT,
    target_id    UUID,    -- post_id or user_id
    message      TEXT,
    created_at   TIMESTAMP,
    PRIMARY KEY (user_id, activity_id)
) WITH CLUSTERING ORDER BY (activity_id DESC);
"""

ALL_TABLES = [
    ("users",          CREATE_USERS),
    ("user_stats",     CREATE_USER_STATS),
    ("posts",          CREATE_POSTS),
    ("followers",      CREATE_FOLLOWERS),
    ("following",      CREATE_FOLLOWING),
    ("user_timeline",  CREATE_USER_TIMELINE),
    ("hashtag_posts",  CREATE_HASHTAG_POSTS),
    ("user_activity",  CREATE_USER_ACTIVITY),
]


def get_session():
    """Connect to Cassandra and return a session."""
    cluster = Cluster(CASSANDRA_HOSTS, port=CASSANDRA_PORT)
    session = cluster.connect()
    return cluster, session


def create_schema():
    """Create keyspace and all tables."""
    cluster, session = get_session()
    try:
        log.info("Creating keyspace '%s'...", KEYSPACE)
        session.execute(CREATE_KEYSPACE)
        session.set_keyspace(KEYSPACE)

        for name, cql in ALL_TABLES:
            log.info("Creating table: %s", name)
            session.execute(cql)

        log.info("Done: Schema created successfully!")
    finally:
        cluster.shutdown()


def drop_schema():
    """Drop the keyspace entirely (for reset)."""
    cluster, session = get_session()
    try:
        session.execute(f"DROP KEYSPACE IF EXISTS {KEYSPACE}")
        log.info("Keyspace '%s' dropped.", KEYSPACE)
    finally:
        cluster.shutdown()


if __name__ == "__main__":
    create_schema()
