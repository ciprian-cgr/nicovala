"""
Basic agent example.

This demonstrates the simplest possible agent setup with:
- One custom tool
- Short-term memory
- ReAct reasoning
- Post-action reflection
"""

import asyncio
from pydantic import BaseModel

from textagent.types import Mission, MissionOrigin, AgentConfig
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
# 1. Define a simple tool
# ============================================================================


class SearchInput(BaseModel):
    """Input for search tool."""

    query: str


class SearchOutput(BaseModel):
    """Output from search tool."""

    answer: str
    sources: list[str] = []


@tool(
    name="search_docs",
    description="Search internal documentation for answers to questions.",
)
async def search_docs(args: SearchInput, state) -> SearchOutput:
    """
    Search documentation (mock implementation).

    In a real system, this would:
    - Query a vector database
    - Rank results by relevance
    - Extract answer from top chunks
    """
    # Mock implementation - just echo the query
    return SearchOutput(
        answer=f"Mock answer for: {args.query}",
        sources=["doc1.md", "doc2.md"],
    )


# ============================================================================
# 2. Create a mock model (replace with real pydantic-ai integration)
# ============================================================================


class MockModel(Model):
    """
    Mock model for demonstration.

    In production, use a real implementation with pydantic-ai:
    - OpenAIModel
    - AnthropicModel
    - GeminiModel
    etc.
    """

    async def complete(
        self,
        messages: list[Message],
        tools_schema=None,
        extra=None,
    ) -> ModelResponse:
        """
        Mock completion.

        A real implementation would:
        1. Convert messages to provider format
        2. Include tools_schema for function calling
        3. Call the LLM API
        4. Parse response into ModelResponse
        """
        # For now, just return a simple answer
        return ModelResponse(
            content="This is a mock response. Integrate a real LLM via pydantic-ai.",
        )


# ============================================================================
# 3. Set up the agent
# ============================================================================


async def main():
    """Run a basic agent example."""

    # Create model and router
    model = MockModel(name="gpt-4")
    router = SimpleRouter(default_model=model)

    # Register tools
    tools = ToolRegistry()
    tools.register(search_docs)

    # Set up memory
    memory = MemoryManager([ShortTermMemory()])

    # Create planner and reflection engine
    planner = ReActPlanner(router=router)
    reflection = PostActionReflectionEngine(router=router)

    # Create policy engine (no policies for now)
    policies = PolicyEngine([])

    # Create agent configuration
    config = AgentConfig(
        name="doc_support_agent",
        model_route="default",
        reasoning_strategy=ReasoningStrategy.REACT,
        reflection_mode=ReflectionMode.POST_ACTION,
        tools=["search_docs"],
        memories=["short_term"],
        max_iterations=8,
    )

    # Create agent loop
    agent = AgentLoop(
        config=config,
        router=router,
        tools=tools,
        memory=memory,
        planner=planner,
        reflection=reflection,
        policies=policies,
    )

    # Create a mission
    mission = Mission(
        id="mission-001",
        goal="Explain our refund policy in 3 bullet points.",
        origin=MissionOrigin.USER,
        metadata={"user_id": "user-123"},
    )

    # Run the agent
    print(f"Mission: {mission.goal}\n")
    result = await agent.run(mission, session_id="session-001")

    # Display results
    if result.final_answer:
        print(f"✓ Success!")
        print(f"Answer: {result.final_answer}\n")
    else:
        print(f"✗ Failed: {result.error}\n")

    print(f"Iterations: {result.state.iterations}")
    print(f"Actions taken: {len(result.state.actions)}")
    print(f"Tools used: {[a.tool_name for a in result.state.actions if a.tool_name]}")


if __name__ == "__main__":
    asyncio.run(main())
