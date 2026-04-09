"""
models.py — CRUD Operations for Social Network Cassandra Tables

Provides a SocialNetworkDB class with methods to:
  - Create / get users
  - Create posts and fan-out to timelines
  - Follow / unfollow users
  - Query timelines, hashtag feeds, activity logs
"""

import uuid
import logging
from datetime import datetime, timezone
from cassandra.cluster import Cluster
from cassandra.query import BatchStatement, SimpleStatement
from cassandra import ConsistencyLevel
from cassandra.util import uuid_from_time

log = logging.getLogger(__name__)

CASSANDRA_HOSTS = ["127.0.0.1"]
KEYSPACE        = "social_network"


class SocialNetworkDB:
    def __init__(self):
        self.cluster = Cluster(CASSANDRA_HOSTS)
        self.session = self.cluster.connect(KEYSPACE)
        self._prepare_statements()

    def _prepare_statements(self):
        """Prepare all CQL statements for better performance."""
        self.insert_user = self.session.prepare("""
            INSERT INTO users (user_id, username, email, bio, location,
                               avatar_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """)

        self.insert_post = self.session.prepare("""
            INSERT INTO posts (user_id, post_id, content, hashtags, likes,
                               retweets, media_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """)

        self.insert_timeline = self.session.prepare("""
            INSERT INTO user_timeline (user_id, post_id, author_id, author,
                                       content, hashtags, likes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """)

        self.insert_hashtag = self.session.prepare("""
            INSERT INTO hashtag_posts (hashtag, post_id, user_id, username,
                                       content, likes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """)

        self.insert_follower = self.session.prepare("""
            INSERT INTO followers (user_id, follower_id, username, followed_at)
            VALUES (?, ?, ?, ?)
        """)

        self.insert_following = self.session.prepare("""
            INSERT INTO following (user_id, followee_id, username, followed_at)
            VALUES (?, ?, ?, ?)
        """)

        self.insert_activity = self.session.prepare("""
            INSERT INTO user_activity (user_id, activity_id, activity_type,
                                       actor_id, actor_name, target_id,
                                       message, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """)

        self.update_user_posts_count = self.session.prepare("""
            UPDATE user_stats SET posts_count = posts_count + 1 WHERE user_id = ?
        """)

        self.update_user_followers = self.session.prepare("""
            UPDATE user_stats SET followers_count = followers_count + 1 WHERE user_id = ?
        """)

        self.update_user_following = self.session.prepare("""
            UPDATE user_stats SET following_count = following_count + 1 WHERE user_id = ?
        """)

    # ──────────────────────────────────────────────────────────────────────────
    # USER OPERATIONS
    # ──────────────────────────────────────────────────────────────────────────

    def create_user(self, username, email, bio="", location="", avatar_url=""):
        """Create a new user and return their UUID."""
        user_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        self.session.execute(self.insert_user, (
            user_id, username, email, bio, location,
            avatar_url, now
        ))
        # Counters don't need explicit initialization to 0 in Cassandra,
        # but we can do an update of +0 if we want to ensure the row exists.
        # However, it's not strictly required.
        log.info("Created user: %s (%s)", username, user_id)
        return user_id

    def get_user(self, user_id):
        """Get a user by UUID, merging with stats."""
        u_row = self.session.execute(
            "SELECT * FROM users WHERE user_id = %s", (user_id,)
        ).one()
        if not u_row: return None
        
        user = dict(u_row._asdict())
        
        # Merge stats
        s_row = self.session.execute(
            "SELECT * FROM user_stats WHERE user_id = %s", (user_id,)
        ).one()
        if s_row:
            stats = s_row._asdict()
            user.update({
                "followers_count": (stats.get("followers_count") or 0),
                "following_count": (stats.get("following_count") or 0),
                "posts_count":     (stats.get("posts_count") or 0)
            })
        else:
            user.update({"followers_count": 0, "following_count": 0, "posts_count": 0})
            
        return user

    def get_all_users(self, limit=100):
        """Get all users (use with care — full table scan)."""
        rows = self.session.execute(f"SELECT * FROM users LIMIT {limit}")
        # Merge stats for each user for demo completeness
        return [self.get_user(r.user_id) for r in rows]

    # ──────────────────────────────────────────────────────────────────────────
    # POST OPERATIONS
    # ──────────────────────────────────────────────────────────────────────────

    def create_post(self, user_id, content, hashtags=None, media_url=""):
        """
        Create a post and fan-out to:
          1. posts table
          2. user_timeline of all followers
          3. hashtag_posts for each hashtag
        """
        if hashtags is None:
            hashtags = []

        now     = datetime.now(timezone.utc)
        post_id = uuid_from_time(now)

        # Get author info
        author = self.get_user(user_id)
        username = author["username"] if author else "unknown"

        batch = BatchStatement()

        # Insert into posts
        batch.add(self.insert_post, (
            user_id, post_id, content, hashtags, 0, 0, media_url, now
        ))
        self.session.execute(batch)

        # Update posts_count (counters cannot be batch-mixed with normal inserts)
        self.session.execute(self.update_user_posts_count, (user_id,))

        # Fan-out to follower timelines
        followers = self.get_followers(user_id)
        for follower in followers:
            self.session.execute(self.insert_timeline, (
                follower["follower_id"], post_id, user_id, username,
                content, hashtags, 0, now
            ))

        # Also add to author's own timeline
        self.session.execute(self.insert_timeline, (
            user_id, post_id, user_id, username, content, hashtags, 0, now
        ))

        # Index by hashtags
        for tag in hashtags:
            self.session.execute(self.insert_hashtag, (
                tag.lower(), post_id, user_id, username, content, 0, now
            ))

        log.info("Created post %s by %s", post_id, username)
        return post_id

    def get_posts_by_user(self, user_id, limit=20):
        """Get latest posts by a specific user."""
        rows = self.session.execute(
            "SELECT * FROM posts WHERE user_id = %s LIMIT %s",
            (user_id, limit)
        )
        return [dict(r._asdict()) for r in rows]

    def get_timeline(self, user_id, limit=30):
        """Get the home timeline for a user (posts from people they follow)."""
        rows = self.session.execute(
            "SELECT * FROM user_timeline WHERE user_id = %s LIMIT %s",
            (user_id, limit)
        )
        return [dict(r._asdict()) for r in rows]

    def get_posts_by_hashtag(self, hashtag, limit=20):
        """Get posts tagged with a specific hashtag."""
        rows = self.session.execute(
            "SELECT * FROM hashtag_posts WHERE hashtag = %s LIMIT %s",
            (hashtag.lower(), limit)
        )
        return [dict(r._asdict()) for r in rows]

    # ──────────────────────────────────────────────────────────────────────────
    # FOLLOWER OPERATIONS
    # ──────────────────────────────────────────────────────────────────────────

    def follow_user(self, follower_id, followee_id):
        """User follower_id follows user followee_id."""
        follower = self.get_user(follower_id)
        followee = self.get_user(followee_id)
        if not follower or not followee:
            return False

        now = datetime.now(timezone.utc)

        batch = BatchStatement()
        batch.add(self.insert_follower, (
            followee_id, follower_id, follower["username"], now
        ))
        batch.add(self.insert_following, (
            follower_id, followee_id, followee["username"], now
        ))
        self.session.execute(batch)

        # Update follower/following counts (counters separate from batch)
        self.session.execute(self.update_user_followers, (followee_id,))
        self.session.execute(self.update_user_following, (follower_id,))

        # Activity notification
        act_id = uuid_from_time(now)
        self.session.execute(self.insert_activity, (
            followee_id, act_id, "follow",
            follower_id, follower["username"],
            follower_id,
            f"{follower['username']} started following you",
            now
        ))

        log.info("%s now follows %s", follower["username"], followee["username"])
        return True

    def get_followers(self, user_id, limit=100):
        """Get all followers of a user."""
        rows = self.session.execute(
            "SELECT * FROM followers WHERE user_id = %s LIMIT %s",
            (user_id, limit)
        )
        return [dict(r._asdict()) for r in rows]

    def get_following(self, user_id, limit=100):
        """Get all users that user_id follows."""
        rows = self.session.execute(
            "SELECT * FROM following WHERE user_id = %s LIMIT %s",
            (user_id, limit)
        )
        return [dict(r._asdict()) for r in rows]

    # ──────────────────────────────────────────────────────────────────────────
    # ACTIVITY FEED
    # ──────────────────────────────────────────────────────────────────────────

    def get_activity(self, user_id, limit=20):
        """Get the activity/notification feed for a user."""
        rows = self.session.execute(
            "SELECT * FROM user_activity WHERE user_id = %s LIMIT %s",
            (user_id, limit)
        )
        return [dict(r._asdict()) for r in rows]

    # ──────────────────────────────────────────────────────────────────────────
    # STATS
    # ──────────────────────────────────────────────────────────────────────────

    def get_trending_hashtags(self, limit=10):
        """Get trending hashtags by counting posts per hashtag."""
        rows = self.session.execute(
            "SELECT hashtag, COUNT(*) as cnt FROM hashtag_posts GROUP BY hashtag"
        )
        results = sorted(
            [{"hashtag": r.hashtag, "count": r.cnt} for r in rows],
            key=lambda x: -x["count"]
        )
        return results[:limit]

    def get_stats(self):
        """Return overall database statistics."""
        users = self.session.execute("SELECT COUNT(*) FROM users").one().count
        posts = self.session.execute("SELECT COUNT(*) FROM posts").one().count
        follows = self.session.execute("SELECT COUNT(*) FROM followers").one().count
        # Cassandra doesn't support SELECT COUNT(DISTINCT ...)
        # For this demo, we'll just count them in Python
        rows = self.session.execute("SELECT hashtag FROM hashtag_posts")
        hashtags = len(set(r.hashtag for r in rows))
        return {
            "total_users": users,
            "total_posts": posts,
            "total_follows": follows,
            "unique_hashtags": hashtags,
        }

    def close(self):
        self.cluster.shutdown()
