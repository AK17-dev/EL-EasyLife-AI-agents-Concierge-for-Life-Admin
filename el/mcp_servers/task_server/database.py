import os
import sqlite3
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

use_supabase = False
supabase_client = None

if SUPABASE_URL and SUPABASE_KEY and "your-supabase" not in SUPABASE_URL and SUPABASE_URL != "":
    try:
        supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
        use_supabase = True
    except Exception as e:
        print(f"Error connecting to Supabase: {e}. Falling back to SQLite.")

# SQLite database setup (for fallback or local development)
DB_PATH = "el_concierge.db"

def init_sqlite_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            task_name TEXT NOT NULL,
            due_date TEXT,
            completed BOOLEAN DEFAULT 0 NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
        )
    """)
    conn.commit()
    conn.close()

if not use_supabase:
    init_sqlite_db()

# DB APIs

def add_task(user_id: str, task_name: str, due_date: str = None) -> dict:
    if use_supabase:
        data = {
            "user_id": user_id,
            "task_name": task_name,
            "due_date": due_date,
            "completed": False
        }
        res = supabase_client.table("tasks").insert(data).execute()
        return res.data[0] if res.data else data
    else:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tasks (user_id, task_name, due_date, completed) VALUES (?, ?, ?, 0)",
            (user_id, task_name, due_date)
        )
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return {"id": task_id, "user_id": user_id, "task_name": task_name, "due_date": due_date, "completed": False}

def list_tasks(user_id: str) -> list:
    if use_supabase:
        res = supabase_client.table("tasks").select("*").eq("user_id", user_id).execute()
        return res.data if res.data else []
    else:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, task_name, due_date, completed FROM tasks WHERE user_id = ? ORDER BY id ASC", (user_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        # Convert 0/1 to False/True for SQLite consistency
        for r in rows:
            r["completed"] = bool(r["completed"])
        return rows

def complete_task(user_id: str, task_id: int) -> dict:
    if use_supabase:
        res = supabase_client.table("tasks").update({"completed": True}).eq("id", task_id).eq("user_id", user_id).execute()
        return res.data[0] if res.data else {}
    else:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET completed = 1 WHERE id = ? AND user_id = ?", (task_id, user_id))
        conn.commit()
        conn.close()
        return {"id": task_id, "user_id": user_id, "completed": True}

def delete_task(user_id: str, task_id: int) -> dict:
    if use_supabase:
        res = supabase_client.table("tasks").delete().eq("id", task_id).eq("user_id", user_id).execute()
        return res.data[0] if res.data else {}
    else:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
        conn.commit()
        conn.close()
        return {"id": task_id, "user_id": user_id, "deleted": True}

def add_note(user_id: str, content: str) -> dict:
    if use_supabase:
        data = {
            "user_id": user_id,
            "content": content
        }
        res = supabase_client.table("notes").insert(data).execute()
        return res.data[0] if res.data else data
    else:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO notes (user_id, content) VALUES (?, ?)", (user_id, content))
        note_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return {"id": note_id, "user_id": user_id, "content": content}

def search_notes(user_id: str, query: str) -> list:
    if use_supabase:
        res = supabase_client.table("notes").select("*").eq("user_id", user_id).ilike("content", f"%{query}%").execute()
        return res.data if res.data else []
    else:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, content FROM notes WHERE user_id = ? AND content LIKE ?", (user_id, f"%{query}%"))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows
