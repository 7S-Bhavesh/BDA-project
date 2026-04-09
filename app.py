"""
app.py — Flask REST API for Social Network Cassandra Backend

Endpoints:
  GET  /api/stats                       — DB-wide statistics
  GET  /api/users                       — List all users
  GET  /api/users/<user_id>             — Get user profile
  GET  /api/users/<user_id>/posts       — Get posts by user
  GET  /api/users/<user_id>/timeline    — Get home timeline
  GET  /api/users/<user_id>/followers   — Get followers list
  GET  /api/users/<user_id>/following   — Get following list
  GET  /api/users/<user_id>/activity    — Get activity/notifications
  POST /api/users                       — Create new user
  POST /api/posts                       — Create new post
  POST /api/follow                      — Follow a user
  GET  /api/hashtags/trending           — Trending hashtags
  GET  /api/hashtags/<tag>/posts        — Posts by hashtag
"""

import uuid
import json
import logging
from datetime import datetime, timezone
from flask import Flask, request, jsonify
from flask_cors import CORS
from models import SocialNetworkDB

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

app  = Flask(__name__)
CORS(app)

_db = None
def get_db():
    global _db
    if _db is None:
        _db = SocialNetworkDB()
    return _db


def serialize(obj):
    """Custom JSON serializer for Cassandra types."""
    if isinstance(obj, uuid.UUID):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


def to_json(data):
    return json.loads(json.dumps(data, default=serialize))


# ─── Routes ────────────────────────────────────────────────────────────────────

@app.route("/api/stats")
def stats():
    return jsonify(get_db().get_stats())


@app.route("/api/users", methods=["GET"])
def list_users():
    limit = int(request.args.get("limit", 50))
    users = get_db().get_all_users(limit)
    return jsonify(to_json(users))


@app.route("/api/users/<user_id>", methods=["GET"])
def get_user(user_id):
    user = get_db().get_user(uuid.UUID(user_id))
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify(to_json(user))


@app.route("/api/users", methods=["POST"])
def create_user():
    data     = request.get_json()
    user_id  = get_db().create_user(
        username  = data["username"],
        email     = data["email"],
        bio       = data.get("bio", ""),
        location  = data.get("location", ""),
        avatar_url= data.get("avatar_url", "")
    )
    return jsonify({"user_id": str(user_id)}), 201


@app.route("/api/users/<user_id>/posts", methods=["GET"])
def user_posts(user_id):
    limit = int(request.args.get("limit", 20))
    posts = get_db().get_posts_by_user(uuid.UUID(user_id), limit)
    return jsonify(to_json(posts))


@app.route("/api/users/<user_id>/timeline", methods=["GET"])
def user_timeline(user_id):
    limit    = int(request.args.get("limit", 30))
    timeline = get_db().get_timeline(uuid.UUID(user_id), limit)
    return jsonify(to_json(timeline))


@app.route("/api/users/<user_id>/followers", methods=["GET"])
def user_followers(user_id):
    followers = get_db().get_followers(uuid.UUID(user_id))
    return jsonify(to_json(followers))


@app.route("/api/users/<user_id>/following", methods=["GET"])
def user_following(user_id):
    following = get_db().get_following(uuid.UUID(user_id))
    return jsonify(to_json(following))


@app.route("/api/users/<user_id>/activity", methods=["GET"])
def user_activity(user_id):
    limit    = int(request.args.get("limit", 20))
    activity = get_db().get_activity(uuid.UUID(user_id), limit)
    return jsonify(to_json(activity))


@app.route("/api/posts", methods=["POST"])
def create_post():
    data    = request.get_json()
    post_id = get_db().create_post(
        user_id   = uuid.UUID(data["user_id"]),
        content   = data["content"],
        hashtags  = data.get("hashtags", []),
        media_url = data.get("media_url", "")
    )
    return jsonify({"post_id": str(post_id)}), 201


@app.route("/api/follow", methods=["POST"])
def follow():
    data = request.get_json()
    ok   = get_db().follow_user(
        uuid.UUID(data["follower_id"]),
        uuid.UUID(data["followee_id"])
    )
    return jsonify({"success": ok}), 200 if ok else 400


@app.route("/api/hashtags/trending", methods=["GET"])
def trending_hashtags():
    limit = int(request.args.get("limit", 10))
    tags  = get_db().get_trending_hashtags(limit)
    return jsonify(tags)


@app.route("/api/hashtags/<tag>/posts", methods=["GET"])
def hashtag_posts(tag):
    limit = int(request.args.get("limit", 20))
    posts = get_db().get_posts_by_hashtag(tag, limit)
    return jsonify(to_json(posts))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
