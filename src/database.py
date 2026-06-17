import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database.sqlite")

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            niche TEXT NOT NULL,
            title TEXT NOT NULL UNIQUE,
            used BOOLEAN NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER,
            title TEXT,
            description TEXT,
            tags TEXT,
            video_path TEXT,
            thumbnail_path TEXT,
            status TEXT DEFAULT 'generated',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(topic_id) REFERENCES topics(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS media_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            niche TEXT,
            keyword TEXT,
            pexels_id INTEGER UNIQUE,
            media_path TEXT,
            used_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

def add_topics(niche: str, topics: list[str]):
    conn = get_connection()
    cursor = conn.cursor()
    added_count = 0
    for title in topics:
        try:
            cursor.execute("INSERT INTO topics (niche, title) VALUES (?, ?)", (niche, title))
            added_count += 1
        except sqlite3.IntegrityError:
            pass # Ignore duplicate topics
    conn.commit()
    conn.close()
    return added_count

def get_unused_topic(niche: str = None):
    conn = get_connection()
    cursor = conn.cursor()
    if niche:
        cursor.execute("SELECT id, title FROM topics WHERE used = 0 AND niche = ? LIMIT 1", (niche,))
    else:
        cursor.execute("SELECT id, title FROM topics WHERE used = 0 LIMIT 1")
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return {"id": result[0], "title": result[1]}
    return None

def mark_topic_used(topic_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE topics SET used = 1 WHERE id = ?", (topic_id,))
    conn.commit()
    conn.close()

def save_video_metadata(topic_id: int, title: str, description: str, tags: list, video_path: str, thumbnail_path: str):
    conn = get_connection()
    cursor = conn.cursor()
    tags_str = ",".join(tags)
    cursor.execute('''
        INSERT INTO videos (topic_id, title, description, tags, video_path, thumbnail_path)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (topic_id, title, description, tags_str, video_path, thumbnail_path))
    conn.commit()
    video_id = cursor.lastrowid
    conn.close()
    return video_id

def update_video_status(video_id: int, status: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE videos SET status = ? WHERE id = ?", (status, video_id))
    conn.commit()
    conn.close()

# Initialize on import
init_db()
