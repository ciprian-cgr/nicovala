"""
Multi-tool agent example.

This demonstrates an agent with multiple tools:
- Information retrieval
- Actions
- Human-in-the-loop
"""

import asyncio
from pydantic import BaseModel

from textagent.types import Mission, MissionOrigin, AgentConfig, AgentState
from textagent.agent.loop import AgentLoop
from textagent.tools.decorators import tool
from textagent.tools.base import ToolRegistry
from textagent.memory.short_term import ShortTermMemory
from textagent.memory.manager import MemoryManager
from textagent.model.base import Model, ModelResponse
from textagent.model.router import SimpleRouter
from textagent.reasoning.strategies import ReasoningStrategy, ReflectionMode
from textagent.reasoning.planner import ReActPlanner
from textagent.reasoning.reflection import PostActionReflectionEngine
from textagent.security.policies import PolicyEngine
from textagent.types import Message


# ============================================================================
# Tool 1: Search (Information Retrieval)
# ============================================================================


class SearchInput(BaseModel):
    query: str


class SearchOutput(BaseModel):
    results: list[str]


@tool(name="search", description="Search for information")
async def search(args: SearchInput, state: AgentState) -> SearchOutput:
    return SearchOutput(results=[f"Result for: {args.query}"])


# ============================================================================
# Tool 2: Send Email (Action)
# ============================================================================


class EmailInput(BaseModel):
    to: str
    subject: str
    body: str


class EmailOutput(BaseModel):
    sent: bool
    message_id: str


@tool(
    name="send_email",
    description="Send an email",
    safety_policies=["require_confirmation"],
)
async def send_email(args: EmailInput, state: AgentState) -> EmailOutput:
    # Mock sending email
    return EmailOutput(sent=True, message_id="msg-123")


# ============================================================================
# Tool 3: Ask Human (HITL)
# ============================================================================


class AskHumanInput(BaseModel):
    question: str


class AskHumanOutput(BaseModel):
    answer: str


@tool(name="ask_human", description="Ask a human for input")
async def ask_human(args: AskHumanInput, state: AgentState) -> AskHumanOutput:
    # In a real system, this would pause execution and wait for human input
    # For demo, just return a mock answer
    return AskHumanOutput(answer=f"Human response to: {args.question}")


# ============================================================================
# Mock Model
# ============================================================================


class MockModel(Model):
    async def complete(self, messages: list[Message], tools_schema=None, extra=None) -> ModelResponse:
        return ModelResponse(content="Mock response")


# ============================================================================
# Main Example
# ============================================================================


async def main():
    """Run multi-tool agent example."""

    # Set up components
    model = MockModel(name="gpt-4")
    router = SimpleRouter(default_model=model)

    tools = ToolRegistry()
    tools.register(search)
    tools.register(send_email)
    tools.register(ask_human)

    memory = MemoryManager([ShortTermMemory()])
    planner = ReActPlanner(router=router)
    reflection = PostActionReflectionEngine(router=router)
    policies = PolicyEngine([])

    config = AgentConfig(
        name="multi_tool_agent",
        model_route="default",
        reasoning_strategy=ReasoningStrategy.REACT,
        reflection_mode=ReflectionMode.POST_ACTION,
        tools=["search", "send_email", "ask_human"],
        memories=["short_term"],
        max_iterations=10,
    )

    agent = AgentLoop(
        config=config,
        router=router,
        tools=tools,
        memory=memory,
        planner=planner,
        reflection=reflection,
        policies=policies,
    )

    # Create mission
    mission = Mission(
        id="mission-002",
        goal="Research our product pricing and email it to the sales team",
        origin=MissionOrigin.USER,
    )

    print(f"Mission: {mission.goal}\n")

    result = await agent.run(mission, session_id="session-002")

    if result.final_answer:
        print(f"✓ Completed: {result.final_answer}")
    else:
        print(f"✗ Failed: {result.error}")


if __name__ == "__main__":
    asyncio.run(main())
