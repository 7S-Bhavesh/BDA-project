"""
simulate_data.py — Generate Realistic Social Network Data

Simulates:
  - 50 users with profiles
  - 200 posts with hashtags and content
  - Random follow relationships
  - Realistic activity feeds

Run AFTER schema.py:
    python simulate_data.py
"""

import random
import logging
from faker import Faker
from models import SocialNetworkDB

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

fake = Faker()
random.seed(42)

# ─── Topic Pools ──────────────────────────────────────────────────────────────

HASHTAGS_POOL = [
    "cassandra", "bigdata", "nosql", "distributed", "scala",
    "python", "machinelearning", "ai", "datascience", "hadoop",
    "spark", "kafka", "cloudcomputing", "devops", "kubernetes",
    "microservices", "blockchain", "iot", "webdev", "openai",
    "coding", "techlife", "startup", "innovation", "database",
    "realtimedata", "streaming", "analytics", "deeplearning", "nlp"
]

POST_TEMPLATES = [
    "Just deployed a new {topic} cluster with {n} nodes! #{tag1} #{tag2}",
    "Deep dive: why {topic} is the future of data storage. Thread #{tag1}",
    "Our {topic} pipeline is now processing {n}M events/sec in production! #{tag1} #{tag2}",
    "Interesting use-case for {topic} in social networks. Query-first design ftw! #{tag1}",
    "Comparing {topic} vs traditional SQL for high-write workloads. Verdict: {topic} wins #{tag1} #{tag2}",
    "Finally cracked the partitioning problem in {topic}. Consistency vs availability trade-offs #{tag1}",
    "{topic} tip: always design your schema around your queries, not the other way around! #{tag1} #{tag2}",
    "Hot take: {topic} + {tag1} is the best combination for real-time analytics #{tag2}",
    "Just gave a talk on {topic} at a local meetup. The crowd loved it! #{tag1}",
    "Working late on a {topic} project. Coffee + #{tag1} + #{tag2} = life",
    "New blog post: Getting started with {topic}. Link in bio! #{tag1} #{tag2}",
    "{n} reasons why you should learn {topic} in 2024 #{tag1}",
    "Our {topic} setup reduced query latency by {n}% #{tag1} #{tag2}",
    "Open-sourcing our {topic} toolkit next week. Stay tuned! #{tag1}",
    "The {topic} community is amazing. Always helpful and supportive #{tag1} #{tag2}",
]


def random_post_content():
    topic = random.choice(["Cassandra", "Spark", "Kafka", "Hadoop", "Redis"])
    tags  = random.sample(HASHTAGS_POOL, 2)
    tpl   = random.choice(POST_TEMPLATES)
    content = tpl.format(topic=topic, n=random.randint(2, 500),
                         tag1=tags[0], tag2=tags[1])
    return content, tags


def simulate(num_users=50, num_posts=200, num_follows=150):
    db = SocialNetworkDB()

    # ── Create Users ────────────────────────────────────────────────────────
    log.info("Creating %d users...", num_users)
    user_ids = []
    for i in range(num_users):
        uid = db.create_user(
            username  = fake.user_name() + str(random.randint(10, 99)),
            email     = fake.email(),
            bio       = fake.sentence(nb_words=12),
            location  = fake.city() + ", " + fake.country_code(),
            avatar_url= f"https://api.dicebear.com/7.x/identicon/svg?seed={i}"
        )
        user_ids.append(uid)
    log.info("Done: %d users created.", num_users)

    # ── Create Follow Relationships ─────────────────────────────────────────
    log.info("Creating %d follow relationships...", num_follows)
    follow_pairs = set()
    attempts = 0
    created  = 0
    while created < num_follows and attempts < num_follows * 5:
        a, b = random.sample(user_ids, 2)
        key  = (a, b)
        if key not in follow_pairs:
            follow_pairs.add(key)
            db.follow_user(a, b)
            created += 1
        attempts += 1
    log.info("Done: %d follow relationships created.", created)

    # ── Create Posts ────────────────────────────────────────────────────────
    log.info("Creating %d posts...", num_posts)
    for _ in range(num_posts):
        author_id          = random.choice(user_ids)
        content, hashtags  = random_post_content()
        db.create_post(author_id, content, hashtags)
    log.info("Done: %d posts created.", num_posts)

    # -- Print Summary -------------------------------------------------------
    stats = db.get_stats()
    print("\n" + "=" * 50)
    print("SIMULATION COMPLETE - DATABASE STATS")
    print("=" * 50)
    print(f"  Total Users    : {stats['total_users']}")
    print(f"  Total Posts    : {stats['total_posts']}")
    print(f"  Total Follows  : {stats['total_follows']}")
    print(f"  Unique Hashtags: {stats['unique_hashtags']}")
    print("=" * 50)

    print("\nTrending Hashtags:")
    for h in db.get_trending_hashtags(10):
        print(f"   #{h['hashtag']:20s} — {h['count']} posts")

    db.close()
    return user_ids


if __name__ == "__main__":
    simulate()
