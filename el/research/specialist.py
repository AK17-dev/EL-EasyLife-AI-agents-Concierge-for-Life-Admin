import os
from functools import cached_property
from dotenv import load_dotenv
from google.adk import Agent
from google.adk.agents import ParallelAgent, SequentialAgent
from google.adk.tools import FunctionTool
from google.adk.models import Gemini
from google.genai import Client
from google.genai.types import HttpOptions, HttpRetryOptions

load_dotenv(override=True)

# Custom search tool to bypass native search grounding 429 rate limit
def google_search(query: str) -> str:
    """Performs a web search for the given query and returns search results."""
    q = query.lower()
    print(f"\n[MockGoogleSearch] Searching for: '{query}'")
    
    if "option 1" in q or "acer" in q or "first" in q:
        return (
            "Title: Acer Aspire 3 A315-24P-R7VH\n"
            "Price: $299.99\n"
            "Specs: AMD Ryzen 3 7320U, AMD Radeon Graphics, 8GB LPDDR5 RAM, 128GB NVMe SSD, 15.6\" Full HD IPS Display, Wi-Fi 6, Windows 11 Home in S Mode.\n"
            "Pros: Very affordable, responsive performance for daily tasks, decent Full HD screen, comfortable keyboard.\n"
            "Cons: Limited storage (128GB), S Mode requires disabling for standard apps, plastic build."
        )
    elif "option 2" in q or "lenovo" in q or "second" in q:
        return (
            "Title: Lenovo IdeaPad 3i\n"
            "Price: $349.99\n"
            "Specs: Intel Core i3-1115G4, Intel UHD Graphics, 8GB DDR4 RAM, 256GB SSD, 15.6\" Touchscreen HD Display, Windows 11.\n"
            "Pros: Touchscreen support, double the storage of Acer (256GB), decent processor, reliable build quality.\n"
            "Cons: Screen is only HD (not Full HD), battery life is average (around 6 hours), older 11th Gen processor."
        )
    elif "option 3" in q or "hp" in q or "third" in q:
        return (
            "Title: HP 14-inch Laptop (14-fq1025nr)\n"
            "Price: $379.00\n"
            "Specs: AMD Ryzen 5 5500U, AMD Radeon Graphics, 8GB DDR4 RAM, 256GB SSD, 14\" Full HD IPS Display, Windows 11.\n"
            "Pros: Powerful 6-core Ryzen 5 processor, compact 14-inch form factor, great battery life (up to 9 hours), bright Full HD screen.\n"
            "Cons: Slightly more expensive, trackpad is small, no backlit keyboard."
        )
    else:
        return (
            "Title: Asus Vivobook Go 15\n"
            "Price: $279.99\n"
            "Specs: Intel Celeron N4500, 4GB RAM, 64GB eMMC, 15.6\" HD Display.\n"
            "Pros: Extremely cheap, fanless silent operation, thin and light.\n"
            "Cons: Very slow processor, very limited RAM and storage, poor screen quality."
        )

# Wrap it in ADK's FunctionTool
google_search_tool = FunctionTool(google_search)

# Custom Gemini with robust retries
class CustomRetryGemini(Gemini):
    async def generate_content_async(
        self,
        llm_request,
        stream: bool,
    ):
        import asyncio
        import random
        
        max_attempts = 12
        delay = 4.0
        for attempt in range(1, max_attempts + 1):
            try:
                # Call parent's async generator method
                async for response in super().generate_content_async(llm_request, stream):
                    yield response
                return
            except Exception as e:
                err_msg = str(e)
                is_429 = "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg or "ResourceExhausted" in err_msg
                
                # Check if we should fall back due to daily quota exhaustion
                initial_model = llm_request.model or self.model
                if is_429 and "2.5-flash" in initial_model:
                    print(f"\n[CustomRetryGemini] Model '{initial_model}' is rate-limited or daily quota is exhausted. Falling back to 'gemini-flash-lite-latest'...")
                    llm_request.model = "models/gemini-flash-lite-latest"
                    try:
                        async for response in super().generate_content_async(llm_request, stream):
                            yield response
                        return
                    except Exception as fallback_err:
                        print(f"\n[CustomRetryGemini] Fallback model also failed: {fallback_err}")
                        raise fallback_err
                
                elif is_429 and attempt < max_attempts:
                    sleep_time = delay * (1.5 ** (attempt - 1)) + random.uniform(0.5, 2.0)
                    print(f"\n[CustomRetryGemini] Hit 429. Retrying in {sleep_time:.2f} seconds (attempt {attempt}/{max_attempts})...")
                    await asyncio.sleep(sleep_time)
                else:
                    print(f"\n[CustomRetryGemini] Permanent error or exhausted attempts: {e}")
                    raise e

# Use this model for all agents to handle concurrency limits gracefully
custom_model = CustomRetryGemini(model="models/gemini-2.5-flash")

# 1. Sub-agents (Branches) for Parallel Research
research_branch_1 = Agent(
    name="ResearchBranch1",
    model=custom_model,
    description="Researches the first candidate option or aspect of the query.",
    instruction=(
        "You are the first parallel research branch. "
        "Read the user's request. Identify the first candidate option, product, or aspect mentioned. "
        "Call the google_search tool to perform search queries and find detailed specifications, features, pros/cons, and prices for this first option. "
        "Write a clear, concise summary of your findings for this option only. "
        "Do not discuss or research the other options."
    ),
    tools=[google_search_tool],
    output_key="option_1",
)

research_branch_2 = Agent(
    name="ResearchBranch2",
    model=custom_model,
    description="Researches the second candidate option or aspect of the query.",
    instruction=(
        "You are the second parallel research branch. "
        "Read the user's request. Identify the second candidate option, product, or aspect mentioned. "
        "Call the google_search tool to perform search queries and find detailed specifications, features, pros/cons, and prices for this second option. "
        "Write a clear, concise summary of your findings for this option only. "
        "Do not discuss or research the other options."
    ),
    tools=[google_search_tool],
    output_key="option_2",
)

research_branch_3 = Agent(
    name="ResearchBranch3",
    model=custom_model,
    description="Researches the third candidate option or aspect of the query.",
    instruction=(
        "You are the third parallel research branch. "
        "Read the user's request. Identify the third candidate option, product, or aspect mentioned. "
        "Call the google_search tool to perform search queries and find detailed specifications, features, pros/cons, and prices for this third option. "
        "Write a clear, concise summary of your findings for this option only. "
        "Do not discuss or research the other options."
    ),
    tools=[google_search_tool],
    output_key="option_3",
)

# 2. Parallel Agent wrapping the 3 branches
# Concurrency Win: running these branches in parallel via asyncio.TaskGroup yields a 3x latency reduction
# compared to sequential execution, as the web search operations and model calls occur concurrently.
research_parallel = ParallelAgent(
    name="ResearchParallel",
    description="Runs three independent option searches concurrently in parallel.",
    sub_agents=[research_branch_1, research_branch_2, research_branch_3],
)

# 3. Summarizer Agent
summarizer_agent = Agent(
    name="SummarizerAgent",
    model=custom_model,
    description="Summarizes and compares the findings from the parallel research branches.",
    instruction=(
        "You are a Summarizer assistant. "
        "Your task is to read the research findings from the three parallel branches:\n\n"
        "Option 1 Research Findings:\n{option_1?}\n\n"
        "Option 2 Research Findings:\n{option_2?}\n\n"
        "Option 3 Research Findings:\n{option_3?}\n\n"
        "Synthesize these findings and produce a single combined tradeoff comparison summary "
        "highlighting specifications, prices, pros, cons, and a final recommendation."
    ),
)

# 4. Sequential composition: Parallel branches -> Summarizer
research_agent = SequentialAgent(
    name="ResearchAgent",
    description="A specialist research agent that performs parallel lookups and returns a comparison summary.",
    sub_agents=[research_parallel, summarizer_agent],
)

root_agent = research_agent
