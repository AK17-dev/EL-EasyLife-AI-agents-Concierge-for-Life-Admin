import os
import sys
import sqlite3
import asyncio
from dotenv import load_dotenv

sys.path.append(os.getcwd())

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from el.agents.concierge.agent import app
from el.mcp_servers.calendar_server import database as calendar_db
from el.mcp_servers.task_server import database as task_db

load_dotenv(override=True)

DB_PATH = "el_concierge.db"

def seed_db(user_id):
    print("Seeding database for deconfliction test...")
    calendar_db.init_calendar_db()
    task_db.init_sqlite_db()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Clear existing
    cursor.execute("DELETE FROM tasks WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM calendar WHERE user_id = ?", (user_id,))
    
    # Seed dentist appointment
    cursor.execute(
        "INSERT INTO calendar (user_id, title, start_time, end_time) VALUES (?, 'Dentist Appointment', '2026-06-21 10:00', '2026-06-21 11:00')",
        (user_id,)
    )
    
    # Seed capstone task
    cursor.execute(
        "INSERT INTO tasks (user_id, task_name, due_date, completed) VALUES (?, 'Complete Capstone Project', 'Today', 0)",
        (user_id,)
    )
    
    conn.commit()
    conn.close()

async def main():
    user_id = os.environ.get("USER_ID", "default-user-id")
    seed_db(user_id)
    
    session_service = InMemorySessionService()
    runner = Runner(app=app, session_service=session_service)
    
    session = await session_service.create_session(app_name="concierge", user_id=user_id)
    print(f"Session created: {session.id}")
    
    query = "I want to work on my capstone from 10:00-12:00, but I also have a dentist appointment 10:00-11:00, deconflict this"
    print(f"\n---> Sending: '{query}'")
    user_message = types.Content(role="user", parts=[types.Part(text=query)])
    
    try:
        output_received = ""
        # Set a verbose mode so we can print the events as they occur
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=user_message
        ):
            # Print trace information
            if event.output:
                output_received += str(event.output) + "\n"
            elif event.content and event.content.parts:
                text = "".join(part.text or "" for part in event.content.parts if part.text)
                if text:
                    output_received += text + "\n"
                    
        print("\n================ FINAL AGENT RESPONSE ================")
        print(output_received.strip())
        
    except Exception as e:
        print(f"Error during execution: {e}")

if __name__ == "__main__":
    asyncio.run(main())
