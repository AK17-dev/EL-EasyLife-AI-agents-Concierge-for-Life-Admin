import os
import sys
from dotenv import load_dotenv
from google.adk import Agent
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset, StdioServerParameters

# Load environment variables
load_dotenv(override=True)

# Configure the Task MCP Server Toolset via stdio
task_server_toolset = McpToolset(
    connection_params=StdioServerParameters(
        command=sys.executable,
        args=["-m", "el.mcp_servers.task_server.server"],
        env={
            "SUPABASE_URL": os.environ.get("SUPABASE_URL", ""),
            "SUPABASE_KEY": os.environ.get("SUPABASE_KEY", ""),
            "USER_ID": os.environ.get("USER_ID", "default_user"),
            "PYTHONPATH": os.environ.get("PYTHONPATH", "") or os.getcwd(),
        }
    )
)

from el.tools.models import RobustGemini

# TaskAgent setup
root_agent = Agent(
    name="TaskAgent",
    model=RobustGemini(model="gemini-2.5-flash"),
    description="A specialist agent for managing tasks, to-dos, and lists.",
    instruction=(
        "You are a helpful task manager assistant. "
        "Use the tools provided by the TaskServer to manage tasks (adding, listing, completing, deleting) "
        "and notes (adding, searching). "
        "Always summarize the action output clearly for the user."
    ),
    tools=[task_server_toolset],
)

task_agent = root_agent
