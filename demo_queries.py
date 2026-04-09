"""
demo_queries.py — Demonstrate Key Cassandra Queries

Shows the power of Cassandra's query-first design with educational output.
Run AFTER simulate_data.py has been executed.
"""

from models import SocialNetworkDB
import uuid

def separator(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)

def demo():
    db = SocialNetworkDB()

    # ── 1. Get all users ────────────────────────────────────────────────
    separator("QUERY 1: Get All Users (SELECT * FROM users LIMIT 5)")
    users = db.get_all_users(limit=5)
    for u in users:
        print(f"  @{u['username']:25s} | {u['followers_count']:3d} followers | {u['posts_count']:3d} posts | loc: {u['location']}")

    if not users:
        print("  No users found. Run simulate_data.py first!")
        db.close(); return

    # Pick first user for subsequent queries
    sample_user = users[0]
    uid = sample_user['user_id']
    print(f"\n  -> Using @{sample_user['username']} (id: {uid}) for further queries")

    # ── 2. User's posts ─────────────────────────────────────────────────
    separator(f"QUERY 2: Posts by User (partitioned by user_id)")
    print(f"  CQL: SELECT * FROM posts WHERE user_id = {uid} LIMIT 3")
    posts = db.get_posts_by_user(uid, limit=3)
    for p in posts:
        tags = ', '.join(f"#{t}" for t in (p.get('hashtags') or [])[:3])
        print(f"  Post: {p['content'][:70]}...")
        print(f"        tags: {tags} | likes: {p['likes']}")

    # ── 3. User's home timeline ─────────────────────────────────────────
    separator("QUERY 3: Home Timeline (fan-out on write)")
    print(f"  CQL: SELECT * FROM user_timeline WHERE user_id = {uid} LIMIT 5")
    timeline = db.get_timeline(uid, limit=5)
    print(f"  {len(timeline)} timeline entries for @{sample_user['username']}")
    for t in timeline[:3]:
        print(f"  Feed: @{t.get('author','?'):20s} -> {t['content'][:55]}...")

    # ── 4. Followers ─────────────────────────────────────────────────────
    separator("QUERY 4: Followers Graph")
    print(f"  CQL: SELECT * FROM followers WHERE user_id = {uid}")
    followers = db.get_followers(uid, limit=5)
    print(f"  {sample_user['username']} is followed by {len(followers)} users (showing <=5):")
    for f in followers:
        print(f"    - @{f['username']} (followed {f['followed_at'].strftime('%Y-%m-%d') if f.get('followed_at') else '?'})")

    # ── 5. Hashtag query ─────────────────────────────────────────────────
    separator("QUERY 5: Posts by Hashtag (inverted index table)")
    trending = db.get_trending_hashtags(3)
    if trending:
        tag = trending[0]['hashtag']
        print(f"  CQL: SELECT * FROM hashtag_posts WHERE hashtag = '{tag}' LIMIT 3")
        posts = db.get_posts_by_hashtag(tag, limit=3)
        print(f"  Posts tagged #{tag} ({len(posts)} results):")
        for p in posts:
            print(f"    * @{p.get('username','?'):20s} -> {p['content'][:55]}...")

    # ── 6. Activity feed ─────────────────────────────────────────────────
    separator("QUERY 6: Activity / Notification Feed")
    print(f"  CQL: SELECT * FROM user_activity WHERE user_id = {uid} LIMIT 5")
    activity = db.get_activity(uid, limit=5)
    print(f"  {len(activity)} notifications for @{sample_user['username']}:")
    for a in activity[:3]:
        print(f"    Info: [{a.get('activity_type','?')}] {a.get('message','')}")

    # ── 7. Trending hashtags ─────────────────────────────────────────────
    separator("QUERY 7: Trending Hashtags (aggregation)")
    print("  CQL: SELECT hashtag, COUNT(*) FROM hashtag_posts GROUP BY hashtag\n")
    trending = db.get_trending_hashtags(10)
    for i, h in enumerate(trending, 1):
        bar = '#' * min(20, h['count'])
        print(f"  {i:2}. #{h['hashtag']:20s} {bar} {h['count']} posts")

    # -- 8. Overall stats -------------------------------------------------
    separator("QUERY 8: Database Statistics")
    stats = db.get_stats()
    print(f"  |-- Total Users    : {stats['total_users']}")
    print(f"  |-- Total Posts    : {stats['total_posts']}")
    print(f"  |-- Total Follows  : {stats['total_follows']}")
    print(f"  +-- Unique Hashtags: {stats['unique_hashtags']}")

    print("\n[SUCCESS] All queries executed successfully!")
    print("   Open index.html in a browser (with app.py running) to see the dashboard.\n")

    db.close()


if __name__ == "__main__":
    demo()
