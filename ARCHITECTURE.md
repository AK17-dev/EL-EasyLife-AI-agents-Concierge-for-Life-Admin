# EL Concierge - Architecture & Data Flow (ARCHITECTURE.md)

This document provides a detailed overview of the system architecture, agent tree hierarchy, and session data flows for the EL ("easy") personal concierge.

---

## 1. Agent Tree Hierarchy

EL is designed hierarchically using Google's Agent Development Kit (ADK). A single root orchestrator parses user intents and delegates specialist work to sub-agents.

```mermaid
graph TD
    User([User Chat Interface]) --> ConciergeAgent[ConciergeAgent <br> Root Router]
    
    ConciergeAgent -->|AgentTool| TaskAgent[TaskAgent <br> CRUD Tasks & Notes]
    ConciergeAgent -->|AgentTool| CalendarAgent[CalendarAgent <br> CRUD Calendar Events]
    ConciergeAgent -->|AgentTool| CommsAgent[CommsAgent <br> Message & Email Drafting]
    ConciergeAgent -->|AgentTool| DayPlanner[DayPlanner <br> Planner-Critic Loop]
    ConciergeAgent -->|AgentTool| ResearchAgent[ResearchAgent <br> Parallel Web Lookups]
    
    DayPlanner --> Planner[PlannerAgent <br> Drafts schedule around calendar]
    DayPlanner --> Critic[CriticAgent <br> Reviews overlaps & approves plan]
    
    ResearchAgent --> ParallelAgent[ParallelAgent <br> Fan-out Concurrency]
    ParallelAgent --> ResearchBranch1[ResearchBranch1]
    ParallelAgent --> ResearchBranch2[ResearchBranch2]
    ParallelAgent --> ResearchBranch3[ResearchBranch3]
    ParallelAgent --> Summarizer[SummarizerAgent <br> Tradeoff Synthesis]
```

### Agent Roles and Configurations

| Agent | Module Path | Model | Core Responsibility |
| :--- | :--- | :--- | :--- |
| **ConciergeAgent** (Root) | [concierge/agent.py](file:///c:/Users/HP/OneDrive/Documents/EL%20(EasyLife)_AiAgent/el/agents/concierge/agent.py) | `gemini-3.1-flash-lite` | User interface, intent classification, security plugin screening, and sub-agent routing. |
| **TaskAgent** | [tasks/specialist.py](file:///c:/Users/HP/OneDrive/Documents/EL%20(EasyLife)_AiAgent/el/tasks/specialist.py) | `gemini-2.5-flash` | Manages tasks and personal notes via custom Task MCP Server. |
| **CalendarAgent** | [calendar/specialist.py](file:///c:/Users/HP/OneDrive/Documents/EL%20(EasyLife)_AiAgent/el/calendar/specialist.py) | `gemini-3.1-flash-lite` | Evaluates schedule availability and creates/deletes events via custom Calendar MCP Server. |
| **CommsAgent** | [comms/specialist.py](file:///c:/Users/HP%20(EasyLife)_AiAgent/el/comms/specialist.py) | `gemini-2.5-flash` | Drafts emails and follow-ups with review disclaimers. |
| **PlannerAgent** | [day_planner/specialist.py](file:///c:/Users/HP/OneDrive/Documents/EL%20(EasyLife)_AiAgent/el/day_planner/specialist.py) | `gemini-2.5-flash` | Drafts a time-blocked day schedule by querying calendar and tasks. |
| **CriticAgent** | [day_planner/specialist.py](file:///c:/Users/HP/OneDrive/Documents/EL%20(EasyLife)_AiAgent/el/day_planner/specialist.py) | `gemini-3.1-flash-lite` | Evaluates drafted plans for overlaps, missing items, and approves them. |
| **ResearchAgent** | [research/specialist.py](file:///c:/Users/HP/OneDrive/Documents/EL%20(EasyLife)_AiAgent/el/research/specialist.py) | `gemini-2.5-flash` | Orchestrates parallel search branches and summarizes comparisons. |

---

## 2. Session State & Data Flow

Sub-agents share data and state dynamically during execution using the ADK session state dictionary.

### A. DayPlanner Planner-Critic Loop Flow
The `DayPlanner` is a `LoopAgent` that runs Planner and Critic sequentially. They share state using the `daily_plan` key.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant C as ConciergeAgent
    participant DP as DayPlanner (Loop)
    participant P as PlannerAgent
    participant Cr as CriticAgent
    
    User->>C: "Plan my day around my tasks"
    C->>DP: Delegate planning request
    loop Max 3 Iterations
        DP->>P: Run PlannerAgent
        P->>P: Fetch tasks (via TaskAgent) & calendar (via CalendarAgent)
        P->>DP: Write markdown schedule to session state: daily_plan
        DP->>Cr: Run CriticAgent
        Cr->>Cr: Read daily_plan state & evaluate conflicts
        alt Has Conflicts (Iter 1)
            Cr->>DP: Return concrete criticism list (loop continues)
            DP->>P: Pass criticisms for revision
        else Approved (Iter 2)
            Cr->>DP: Call approve_plan() (trigger loop termination)
        end
    end
    DP->>C: Return approved schedule
    C->>User: Display final time-blocked plan
```

### B. Parallel Research Agent Flow
The `ResearchAgent` utilizes `ParallelAgent` to run three lookup branches in parallel using a custom search tool. It fans out execution concurrently using `asyncio.TaskGroup` to reduce latency.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant C as ConciergeAgent
    participant R as ResearchAgent (Sequential)
    participant P as ParallelAgent (Concurrency)
    participant B1 as ResearchBranch1
    participant B2 as ResearchBranch2
    participant B3 as ResearchBranch3
    participant S as SummarizerAgent
    
    User->>C: "Find 3 budget laptops and compare them"
    C->>R: Delegate research request
    R->>P: Execute Parallel branches
    par Branch 1 (Concurrent)
        P->>B1: Research Option 1
        B1->>B1: Write findings to session state: option_1
    and Branch 2 (Concurrent)
        P->>B2: Research Option 2
        B2->>B2: Write findings to session state: option_2
    and Branch 3 (Concurrent)
        P->>B3: Research Option 3
        B3->>B3: Write findings to session state: option_3
    end
    P->>R: Concurrency complete (State populated)
    R->>S: Run SummarizerAgent
    S->>S: Read option_1, option_2, option_3 from session state
    S->>R: Return unified tradeoff comparison table
    R->>C: Pass comparison summary
    C->>User: Display comparison table & recommendations
```

---

## 3. Custom MCP Server Data Isolation

EL uses local-first Model Context Protocol (MCP) servers to interact with database tasks, notes, and calendar events.

To enforce security and data isolation:
* **Server-side User Binding**: MCP server tools (e.g., `add_task`, `list_events`) never accept `user_id` as a parameter from the LLM.
* **Environment-bound Scope**: The `user_id` is strictly retrieved from the execution environment connection context (`os.environ.get("USER_ID")`). This prevents the model from acting outside of its designated sandbox or accessing other user's tables, ensuring deterministic data isolation.
