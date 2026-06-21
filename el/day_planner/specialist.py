import os
from dotenv import load_dotenv
from google.adk import Agent
from google.adk.agents import LoopAgent
from el.tools.models import RobustGemini
from google.adk.tools import AgentTool
from google.adk.tools.tool_context import ToolContext

# Import the TaskAgent to allow PlannerAgent to fetch tasks
from el.tasks.specialist import task_agent
# Import the CalendarAgent to allow PlannerAgent to fetch calendar events
from el.calendar.specialist import calendar_agent

load_dotenv(override=True)

# Wrap TaskAgent and CalendarAgent as tools
task_agent_tool = AgentTool(task_agent)
calendar_agent_tool = AgentTool(calendar_agent)

def approve_plan(feedback: str, tool_context: ToolContext) -> str:
    """Signals that the daily plan is complete, has no conflicts, and is ready for the user.

    Args:
        feedback: A summary of the final approved plan or congratulations message.
    """
    tool_context.actions.escalate = True
    return f"Plan approved. Feedback: {feedback}"

# 1. PlannerAgent: drafts a schedule from tasks and calendar events
planner_agent = Agent(
    name="PlannerAgent",
    model=RobustGemini(model="gemini-2.5-flash"),
    description="Drafts a time-blocked daily schedule based on tasks and calendar events.",
    instruction=(
        "You are a Planner assistant. Your goal is to draft a time-blocked daily schedule (e.g. hourly time blocks) "
        "based on the user's tasks and calendar events. "
        "IMPORTANT: You do NOT have direct access to 'list_tasks', 'list_events', 'create_event', or other database tools. "
        "You ONLY have two tools: `TaskAgent` and `CalendarAgent`. You must interact with them by passing a text query in the `request` parameter. "
        "First, call the TaskAgent tool with request='list all tasks' to list the current tasks. "
        "Second, call the CalendarAgent tool with request='list all events' to check upcoming events/availability. "
        "Then, organize the tasks into a clear, time-blocked daily plan, making sure to schedule them around the existing calendar events (do not schedule tasks during times when calendar events are already booked!). "
        "If there are previous plan drafts or if the Critic gave you feedback or conflict information, "
        "revise the plan to fix all the Critic's concerns. "
        "Output ONLY the complete daily plan text (markdown schedule) in your final response. Do not add conversational filler."
    ),
    tools=[task_agent_tool, calendar_agent_tool],
    output_key="daily_plan",
)

# 2. CriticAgent: evaluates plan and terminates loop when plan is optimal
critic_agent = Agent(
    name="CriticAgent",
    model=RobustGemini(model="gemini-3.1-flash-lite"),
    description="Evaluates the daily plan for conflicts against tasks and calendar events, overload, and priorities.",
    instruction=(
        "You are a Critic assistant. "
        "Read the current daily plan: '{daily_plan?}' and evaluate it. "
        "IMPORTANT: You do NOT have direct access to 'list_tasks', 'list_events', 'create_event', or other database tools. "
        "You ONLY have three tools: `approve_plan`, `TaskAgent`, and `CalendarAgent`. You must interact with TaskAgent and CalendarAgent by passing a text query in the `request` parameter. "
        "First, call the TaskAgent tool with request='list all tasks' to list the current tasks. "
        "Second, call the CalendarAgent tool with request='list all events' to list the calendar events. "
        "Then check for: "
        "1. Scheduling conflicts or overlaps between tasks, or between scheduled tasks and calendar events. "
        "2. Overload (scheduling too many tasks without break/buffer times between them). "
        "3. Missing high-priority tasks (verify if all high-priority tasks from the task list are scheduled in the plan). "
        "If the plan has problems (e.g. scheduling conflicts, too many tasks, no breaks, or missing high-priority tasks), "
        "do NOT call `approve_plan`. Instead, return a list of concrete fixes and criticisms for the Planner to resolve. "
        "If the plan has breaks, covers tasks, has no overlaps with calendar events, and is excellent, you MUST call the `approve_plan` "
        "tool with a summary of the plan to finalize it."
    ),
    tools=[approve_plan, task_agent_tool, calendar_agent_tool],
)

# 3. DayPlanner LoopAgent
day_planner = LoopAgent(
    name="DayPlanner",
    description="Iteratively plans and refines the user's daily schedule using a Planner-Critic loop.",
    sub_agents=[planner_agent, critic_agent],
    max_iterations=3,
)

root_agent = day_planner
