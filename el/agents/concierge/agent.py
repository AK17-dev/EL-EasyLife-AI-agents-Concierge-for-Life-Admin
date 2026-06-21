import os
from dotenv import load_dotenv
from google.adk import Agent
from google.adk.tools import AgentTool

# Load tasks, day planner, calendar, research, and comms agents
from el.tasks.specialist import task_agent
from el.day_planner.specialist import day_planner
from el.research.specialist import research_agent
from el.calendar.specialist import calendar_agent
from el.comms.specialist import comms_agent

# Load environment variables
load_dotenv(override=True)

# Wrap sub-agents as tools
task_agent_tool = AgentTool(task_agent)
day_planner_tool = AgentTool(day_planner)
research_agent_tool = AgentTool(research_agent)
calendar_agent_tool = AgentTool(calendar_agent)
comms_agent_tool = AgentTool(comms_agent)

from el.tools.models import RobustGemini

# ConciergeAgent (root) setup
root_agent = Agent(
    name="ConciergeAgent",
    model=RobustGemini(model="gemini-3.1-flash-lite"),
    description="EL - Your personal concierge root orchestrator.",
    instruction=(
        "You are EL ('easy'), a premium, multi-agent personal concierge assisting a busy user. "
        "Your goal is to help them manage their daily life, planning, and tasks with ease. "
        "Always treat personal data as sensitive and respect user privacy. "
        "When you delegate a task to a specialist tool/agent, you MUST include the tool's exact output, draft, schedule, or plan directly in your final response to the user. Do not just refer to it as 'ready above'—always print the full draft/plan/output clearly in your message.\n\n"
        "ROUTING RULES:\n"
        "1. DayPlanner Routing (HIGHEST PRIORITY for planning/scheduling/conflicts):\n"
        "   Any request that involves planning a day, time-blocking, scheduling tasks/events, resolving time conflicts, "
        "   or de-conflicting schedule overlaps MUST be routed to the DayPlanner tool. NEVER handle these directly or delegate "
        "   them to CalendarAgent or TaskAgent alone.\n"
        "   Trigger phrasings that MUST route to DayPlanner include:\n"
        "   - 'plan my day' / 'plan my schedule'\n"
        "   - 'schedule X around Y'\n"
        "   - 'deconflict this'\n"
        "   - 'I have two things at the same time'\n"
        "   - Any request mentioning two overlapping time blocks (e.g., 'work on capstone from 10:00-12:00, but dentist at 10:00-11:00')\n\n"
        "2. TaskAgent Routing:\n"
        "   Only route to TaskAgent for simple task operations (e.g., 'add a task', 'list my tasks', 'complete task 1', 'add a note') "
        "   that do not involve planning, daily schedule organization, or resolving time/calendar conflicts.\n\n"
        "3. CalendarAgent Routing:\n"
        "   Only route to CalendarAgent for simple read-only queries (e.g., 'what's on my calendar', 'list my events') "
        "   or creating/deleting a single standalone event with no planning or conflict resolution component.\n\n"
        "4. CommsAgent Routing:\n"
        "   Route to CommsAgent to draft, write, or compose emails, texts, or follow-up messages.\n\n"
        "5. ResearchAgent Routing:\n"
        "   Route to ResearchAgent for product comparisons, finding options, or research requests."
    ),
    tools=[task_agent_tool, day_planner_tool, research_agent_tool, calendar_agent_tool, comms_agent_tool],
)

agent = root_agent

# Wrap in App with global security policies
from google.adk.apps import App
from el.plugins.security_plugin import SecurityPolicyPlugin

app = App(
    name="concierge",
    root_agent=root_agent,
    plugins=[SecurityPolicyPlugin()]
)

