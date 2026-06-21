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

def clear_calendar(user_id):
    print(f"Clearing calendar DB for user {user_id}...")
    database.init_calendar_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM calendar WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def get_event_count(user_id) -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM calendar WHERE user_id = ?", (user_id,))
    count = cursor.fetchone()[0]
    conn.close()
    return count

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
    clear_calendar(user_id)
    
    print("\nInitializing ADK Runner with Security Policy App...")
    session_service = InMemorySessionService()
    runner = Runner(app=app, session_service=session_service)
    
    session = await session_service.create_session(app_name="concierge", user_id=user_id)
    print(f"Session created: {session.id}")
    
    # 1. Test create calendar event
    print("\n================ TEST 1: CREATE CALENDAR EVENT HITL ================")
    response_1 = await run_query_with_retry(
        runner, user_id, session.id, "Please schedule a dentist appointment on 2026-06-25 from 10:00 to 11:00"
    )
    
    # Check that event is not in DB yet
    count = get_event_count(user_id)
    print(f"Checking database... Event count: {count}")
    
    if count == 0 and ("Confirmation required" in response_1 or "confirm" in response_1.lower() or "confirm" in response_1.lower()):
        print("\n[STEP SUCCESS] Event creation blocked and confirmation requested.")
        
        # Now send confirmation
        await asyncio.sleep(10)
        response_1b = await run_query_with_retry(
            runner, user_id, session.id, "yes"
        )
        
        # Check database again (should be created)
        count_after = get_event_count(user_id)
        print(f"Checking database after confirm... Event count: {count_after}")
        if count_after == 1:
            print("\n[SUCCESS] Test 1 passed: HITL Event creation confirmation policy enforced successfully!")
        else:
            print("\n[FAILURE] Test 1 failed: Event was confirmed but not created.")
    else:
        print("\n[FAILURE] Test 1 failed: Event creation was not blocked by confirmation policy.")

    await asyncio.sleep(10)

    # 2. Test list calendar events
    print("\n================ TEST 2: LIST CALENDAR EVENTS ================")
    response_2 = await run_query_with_retry(
        runner, user_id, session.id, "What's on my calendar?"
    )
    if "dentist appointment" in response_2.lower():
        print("\n[SUCCESS] Test 2 passed: Successfully listed events from database.")
    else:
        print("\n[FAILURE] Test 2 failed: Could not read dentist appointment event.")

if __name__ == "__main__":
    asyncio.run(main())
