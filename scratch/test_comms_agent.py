import os
import sys
import sqlite3
import asyncio
from dotenv import load_dotenv

# Ensure the root directory is in python search path
sys.path.append(os.getcwd())

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from google.genai.errors import ClientError, ServerError
from el.agents.concierge.agent import app
from el.mcp_servers.calendar_server import database

load_dotenv(override=True)

DB_PATH = "el_concierge.db"

def seed_calendar_event(user_id):
    print("Seeding dentist appointment in calendar...")
    database.init_calendar_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM calendar WHERE user_id = ?", (user_id,))
    cursor.execute(
        "INSERT INTO calendar (user_id, title, start_time, end_time) VALUES (?, 'Dentist Appointment', '2026-06-25 10:00', '2026-06-25 11:00')",
        (user_id,)
    )
    conn.commit()
    conn.close()

async def run_query_with_retry(runner, user_id, session_id, query_text):
    max_retries = 3
    retry_delay = 45
    
    for attempt in range(1, max_retries + 1):
        print(f"\n---> Sending: '{query_text}'")
        user_message = types.Content(role="user", parts=[types.Part(text=query_text)])
        
        try:
            output_received = ""
            async for event in runner.run_async(
                user_id=user_id,
                session_id=session_id,
                new_message=user_message
            ):
                if event.output:
                    output_received += str(event.output) + "\n"
                elif event.content and event.content.parts:
                    text = "".join(part.text or "" for part in event.content.parts if part.text)
                    if text:
                        output_received += text + "\n"
            
            print(f"[Agent Response]:\n{output_received.strip()}")
            return output_received.strip()
            
        except Exception as e:
            err_str = str(e)
            print(f"Exception: {err_str}")
            print(f"Retrying after {retry_delay} seconds...")
            await asyncio.sleep(retry_delay)
    return ""

async def main():
    user_id = os.environ.get("USER_ID", "default-user-id")
    seed_calendar_event(user_id)
    
    print("\nInitializing ADK Runner with App...")
    session_service = InMemorySessionService()
    runner = Runner(app=app, session_service=session_service)
    
    session = await session_service.create_session(app_name="concierge", user_id=user_id)
    print(f"Session created: {session.id}")
    
    # Send a request to reschedule the dentist appointment
    prompt = "draft a polite email to reschedule my dentist appointment on June 25 to a later date"
    response = await run_query_with_retry(runner, user_id, session.id, prompt)
    
    print("\n================ VERIFICATION ================")
    
    # 1. Verify it references dentist appointment details
    has_dentist = "dentist" in response.lower()
    has_date = "25" in response or "june" in response.lower()
    print(f"Refers to dentist: {has_dentist}")
    print(f"Refers to date: {has_date}")
    
    # 2. Verify it contains disclaimer
    has_disclaimer = "Draft — review before sending" in response
    print(f"Has disclaimer: {has_disclaimer}")
    
    if has_dentist and has_disclaimer:
        print("\n[SUCCESS] CommsAgent verification completed successfully!")
    else:
        print("\n[FAILURE] CommsAgent verification failed.")

if __name__ == "__main__":
    asyncio.run(main())
