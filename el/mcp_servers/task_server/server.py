import os
from mcp.server.fastmcp import FastMCP
from el.mcp_servers.task_server import database

mcp = FastMCP("TaskServer")

# Get user_id from execution environment (server-side context)
USER_ID = os.environ.get("USER_ID", "default_user")

@mcp.tool()
def add_task(task_name: str, due_date: str = None) -> str:
    """Adds a new task to the task list.

    Args:
        task_name: The name or title of the task.
        due_date: Optional due date in YYYY-MM-DD format.
    """
    res = database.add_task(USER_ID, task_name, due_date)
    return f"Success: Task added with ID {res.get('id')}: '{task_name}'" + (f" due on {due_date}" if due_date else "")

@mcp.tool()
def list_tasks() -> str:
    """Lists all tasks in the task list."""
    tasks = database.list_tasks(USER_ID)
    if not tasks:
        return "No tasks found."
    lines = []
    for t in tasks:
        status = "Completed" if t.get("completed") else "Pending"
        due = f" (Due: {t.get('due_date')})" if t.get("due_date") else ""
        lines.append(f"[{t.get('id')}] {t.get('task_name')} - {status}{due}")
    return "\n".join(lines)

@mcp.tool()
def complete_task(task_id: int) -> str:
    """Marks a task as completed.

    Args:
        task_id: The ID of the task to complete.
    """
    database.complete_task(USER_ID, task_id)
    return f"Success: Task {task_id} marked as completed."

@mcp.tool()
def delete_task(task_id: int) -> str:
    """Deletes a task from the list.

    Args:
        task_id: The ID of the task to delete.
    """
    database.delete_task(USER_ID, task_id)
    return f"Success: Task {task_id} deleted."

@mcp.tool()
def add_note(content: str) -> str:
    """Adds a new note.

    Args:
        content: The text content of the note.
    """
    res = database.add_note(USER_ID, content)
    return f"Success: Note added with ID {res.get('id')}."

@mcp.tool()
def search_notes(query: str) -> str:
    """Searches the notes for a query term.

    Args:
        query: The search term.
    """
    notes = database.search_notes(USER_ID, query)
    if not notes:
        return f"No notes found matching '{query}'."
    lines = [f"[{n.get('id')}] {n.get('content')}" for n in notes]
    return "\n".join(lines)

if __name__ == "__main__":
    mcp.run()
