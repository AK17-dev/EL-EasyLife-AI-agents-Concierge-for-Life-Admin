import os
from mcp.server.fastmcp import FastMCP
from el.mcp_servers.calendar_server import database

mcp = FastMCP("CalendarServer")

USER_ID = os.environ.get("USER_ID", "default_user")

@mcp.tool()
def list_events() -> str:
    """Lists all upcoming events in the calendar."""
    events = database.list_events(USER_ID)
    if not events:
        return "No upcoming events found on your calendar."
    
    lines = []
    for e in events:
        lines.append(f"[{e.get('id')}] '{e.get('title')}' from {e.get('start_time')} to {e.get('end_time')}")
    return "\n".join(lines)

@mcp.tool()
def create_event(title: str, start_time: str, end_time: str) -> str:
    """Creates a new calendar event.

    Args:
        title: The title/name of the calendar event.
        start_time: Start time of the event (e.g. YYYY-MM-DD HH:MM).
        end_time: End time of the event (e.g. YYYY-MM-DD HH:MM).
    """
    res = database.add_event(USER_ID, title, start_time, end_time)
    return f"Success: Event created with ID {res.get('id')}: '{title}' ({start_time} - {end_time})"

@mcp.tool()
def delete_event(event_id: int) -> str:
    """Deletes a calendar event.

    Args:
        event_id: The ID of the event to delete.
    """
    database.delete_event(USER_ID, event_id)
    return f"Success: Event {event_id} deleted from calendar."

if __name__ == "__main__":
    mcp.run()
