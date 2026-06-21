import os
import sys
from dotenv import load_dotenv
from google.adk import Agent
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset, StdioServerParameters
from el.tools.models import RobustGemini

# Load environment variables
load_dotenv(override=True)

# Configure the Calendar MCP Server Toolset via stdio
calendar_server_toolset = McpToolset(
    connection_params=StdioServerParameters(
        command=sys.executable,
        args=["-m", "el.mcp_servers.calendar_server.server"],
        env={
            "USER_ID": os.environ.get("USER_ID", "default_user"),
            "PYTHONPATH": os.environ.get("PYTHONPATH", "") or os.getcwd(),
        }
    )
)

# CalendarAgent setup (uses gemini-3.1-flash-lite wrapped in RobustGemini)
root_agent = Agent(
    name="CalendarAgent",
    model=RobustGemini(model="gemini-3.1-flash-lite"),
    description="A specialist agent for managing the user's calendar and scheduling events.",
    instruction=(
        "You are a helpful calendar assistant. "
        "Use the tools provided by the CalendarServer to check availability, list events, "
        "and propose/create new calendar events. "
        "Always summarize the action output clearly for the user."
    ),
    tools=[calendar_server_toolset],
)

calendar_agent = root_agent
