# Social Network Data Storage using Cassandra Database
**Big Data Analytics (BDA) Project**

A complete implementation of a Twitter/Instagram-style social network backend using **Apache Cassandra** — demonstrating NoSQL, query-first schema design, distributed data storage, and a live web dashboard.

---

## 📋 Project Overview

This project models a real social network where:
- Users can follow each other
- Users create posts with hashtags
- Each user has a personalized home timeline (fan-out on write)
- Hashtag indexing enables trending topic discovery
- Activity/notification feeds track social interactions

All data is stored in **Apache Cassandra** using its core strengths:
- Wide-row partitioning for fast reads
- No JOINs — data is denormalized across multiple tables
- Time-ordered clustering columns for feed ordering

---

## 🗄️ Cassandra Schema Design

| Table | Partition Key | Clustering Key | Purpose |
|-------|--------------|----------------|---------|
| `users` | `user_id` | — | User profiles |
| `posts` | `user_id` | `post_id` DESC | Posts by author |
| `followers` | `user_id` | `follower_id` | "Who follows me?" |
| `following` | `user_id` | `followee_id` | "Who do I follow?" |
| `user_timeline` | `user_id` | `post_id` DESC | Home feed (fan-out) |
| `hashtag_posts` | `hashtag` | `post_id` DESC | Posts by hashtag |
| `user_activity` | `user_id` | `activity_id` DESC | Notifications |

> **Key Design Principle**: In Cassandra, schema is designed around **queries**, not entities. Each table above answers a specific access pattern.

---

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌───────────────────┐
│  simulate_data  │───▶│  Apache Cassandra │◀───│   Python Models   │
│  (Faker data)   │    │   (social_network │    │   (cassandra-     │
└─────────────────┘    │     keyspace)     │    │    driver)        │
                       └──────────────────┘    └───────────────────┘
                                ▲                       ▲
                                │                       │
                       ┌──────────────────┐    ┌───────────────────┐
                       │  demo_queries.py │    │   Flask REST API  │
                       │ (CQL showcase)   │    │   (app.py :5000)  │
                       └──────────────────┘    └───────────────────┘
                                                        ▲
                                                        │
                                               ┌───────────────────┐
                                               │  Web Dashboard    │
                                               │  (index.html)     │
                                               └───────────────────┘
```

---

## 📁 Project Files

```
BDA Project/
├── schema.py          # Keyspace & table DDL — run first
├── models.py          # CRUD operations (prepared statements, batches)
├── simulate_data.py   # Generate 50 users, 200 posts, 150 follows
├── app.py             # Flask REST API (12 endpoints)
├── demo_queries.py    # Educational CQL query showcase
├── index.html         # Web Dashboard (standalone, no build needed)
└── requirements.txt   # Python dependencies
```

---

## 🚀 Getting Started

### Prerequisites
1. **Apache Cassandra** running on `localhost:9042`
   - Download: https://cassandra.apache.org/download/
   - Or Docker: `docker run -d -p 9042:9042 cassandra:4.1`
2. **Python 3.9+**

### Installation

```powershell
# Navigate to project folder
cd "c:\Users\bhave\OneDrive\Desktop\BDA Project"

# Install Python dependencies
pip install -r requirements.txt
```

### Step-by-Step Execution

```powershell
# Step 1: Create the Cassandra schema
python schema.py

# Step 2: Generate simulated social network data
python simulate_data.py

# Step 3: (Optional) Run query demonstrations
python demo_queries.py

# Step 4: Start the Flask API server
python app.py

# Step 5: Open the dashboard
# Open index.html in your browser
```

---

## 🌐 REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stats` | Database-wide statistics |
| GET | `/api/users` | List all users |
| GET | `/api/users/<id>` | Get user profile |
| GET | `/api/users/<id>/posts` | Posts by user |
| GET | `/api/users/<id>/timeline` | Home timeline |
| GET | `/api/users/<id>/followers` | Followers list |
| GET | `/api/users/<id>/following` | Following list |
| GET | `/api/users/<id>/activity` | Activity feed |
| POST | `/api/users` | Create user |
| POST | `/api/posts` | Create post |
| POST | `/api/follow` | Follow a user |
| GET | `/api/hashtags/trending` | Trending hashtags |
| GET | `/api/hashtags/<tag>/posts` | Posts by hashtag |

---

## 📊 Key Cassandra Concepts Demonstrated

### 1. Query-First Schema Design
Every table is built around a specific query pattern — unlike relational databases where you normalize first and query later.

### 2. Fan-Out on Write
When a user creates a post, it's written to **every follower's `user_timeline`** immediately. This makes reads O(1) but writes O(n_followers). Cassandra's write throughput makes this feasible.

### 3. Denormalization
The same post content appears in `posts`, `user_timeline`, and `hashtag_posts`. This intentional duplication avoids expensive JOINs.

### 4. Time-Series Ordering
`TIMEUUID` clustering columns provide automatic time-based ordering without secondary indexes.

### 5. Partition Key Strategy
- `posts` partitioned by `user_id` → all of a user's posts on one node
- `hashtag_posts` partitioned by `hashtag` → all posts with a hashtag on one node
- `user_timeline` partitioned by `user_id` → O(1) personalized feed lookup

---

## 🎓 Sample CQL Queries

```sql
-- Create keyspace with replication
CREATE KEYSPACE social_network
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

-- Get user's 20 most recent posts (efficient — uses partition key)
SELECT * FROM posts WHERE user_id = <uuid> LIMIT 20;

-- Get home timeline (constant-time lookup)
SELECT * FROM user_timeline WHERE user_id = <uuid> LIMIT 30;

-- Trending: posts per hashtag
SELECT hashtag, COUNT(*) as cnt FROM hashtag_posts GROUP BY hashtag;

-- Posts for a specific hashtag
SELECT * FROM hashtag_posts WHERE hashtag = 'cassandra' LIMIT 20;
```

---

## 👥 Team / Credits

Big Data Analytics — BDA Project
Apache Cassandra v4.x | Python 3.x | Flask | Vanilla JS
