import os
import sqlite3
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "el_concierge.db"

def init_calendar_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS calendar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# Initialize on import
init_calendar_db()

# DB APIs for Calendar Server

def add_event(user_id: str, title: str, start_time: str, end_time: str) -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO calendar (user_id, title, start_time, end_time) VALUES (?, ?, ?, ?)",
        (user_id, title, start_time, end_time)
    )
    event_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {
        "id": event_id,
        "user_id": user_id,
        "title": title,
        "start_time": start_time,
        "end_time": end_time
    }

def list_events(user_id: str) -> list:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, title, start_time, end_time FROM calendar WHERE user_id = ? ORDER BY start_time ASC",
        (user_id,)
    )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def delete_event(user_id: str, event_id: int) -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM calendar WHERE id = ? AND user_id = ?", (event_id, user_id))
    conn.commit()
    conn.close()
    return {"id": event_id, "user_id": user_id, "deleted": True}
