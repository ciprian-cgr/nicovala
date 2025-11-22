# TextAgent

A headless Python SDK for building serious text-based LLM agents.

## Overview

TextAgent is a production-ready framework for building agentic systems with:

- **Strong typing** via Pydantic models
- **Flexible model routing** (use cheap models for easy tasks, frontier models for hard ones)
- **Powerful tools system** with decorators and automatic schema generation
- **Multi-modal memory** (short-term, RAG, SQL, experience replay)
- **Advanced reasoning strategies** (CoT, ReAct, DPPM, Self-Consistency, Tree-of-Thought)
- **Reflection capabilities** (post-action, anticipatory, continuous)
- **Security & guardrails** (policies, audit logging, guard models)
- **Observability** (tracing, evaluation, LM-as-judge)

## Architecture

The SDK implements a Think → Act → Observe → Reflect cycle through these core components:

```
┌─────────────┐
│   Mission   │  ← What the agent needs to accomplish
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────────┐
│           AgentLoop Runtime                 │
│                                             │
│  ┌──────────┐  ┌────────┐  ┌────────────┐ │
│  │  Model   │  │ Tools  │  │   Memory   │ │
│  │  Router  │  │Registry│  │  Manager   │ │
│  └──────────┘  └────────┘  └────────────┘ │
│                                             │
│  ┌──────────┐  ┌────────────────────────┐ │
│  │ Planner  │  │ Reflection Engine      │ │
│  └──────────┘  └────────────────────────┘ │
│                                             │
│  ┌─────────────────────────────────────┐  │
│  │      Policy Engine & Guards         │  │
│  └─────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
       │
       ▼
┌─────────────┐
│   Result    │  ← Final answer or error
└─────────────┘
```

## Installation

```bash
pip install textagent
```

For development:

```bash
pip install textagent[dev]
```

With tracing support:

```bash
pip install textagent[tracing]
```

## Quick Start

```python
from pydantic import BaseModel
from textagent.types import Mission, MissionOrigin, AgentConfig
from textagent.agent.loop import AgentLoop
from textagent.tools.decorators import tool
from textagent.tools.base import ToolRegistry
from textagent.memory.short_term import ShortTermMemory
from textagent.memory.manager import MemoryManager
from textagent.model.router import SimpleRouter
from textagent.reasoning.strategies import ReasoningStrategy, ReflectionMode
from textagent.reasoning.planner import ReActPlanner
from textagent.reasoning.reflection import PostActionReflectionEngine
from textagent.security.policies import PolicyEngine

# 1. Define a tool
class SearchInput(BaseModel):
    query: str

class SearchOutput(BaseModel):
    answer: str

@tool(name="search_docs", description="Search internal documentation.")
async def search_docs(args: SearchInput, state):
    # Your search implementation
    return SearchOutput(answer=f"Found information about: {args.query}")

# 2. Wire components
router = SimpleRouter(default_model="gpt-4")
tools = ToolRegistry().register(search_docs)
memory = MemoryManager([ShortTermMemory()])
planner = ReActPlanner(router=router)
reflection = PostActionReflectionEngine(router=router)
policies = PolicyEngine([])

config = AgentConfig(
    name="doc_agent",
    model_route="default",
    reasoning_strategy=ReasoningStrategy.REACT,
    reflection_mode=ReflectionMode.POST_ACTION,
    tools=["search_docs"],
    memories=["short_term"],
    max_iterations=8,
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

# 3. Run the agent
mission = Mission(
    id="m1",
    goal="Explain our refund policy in 3 bullet points.",
    origin=MissionOrigin.USER,
)

result = await agent.run(mission, session_id="user-123")
print(result.final_answer)
```

## Core Concepts

### Reasoning Strategies

- **CoT (Chain-of-Thought)**: Linear step-by-step reasoning
- **ReAct**: Interleaved reasoning and acting with tools
- **DPPM**: Decompose → Plan in Parallel → Merge for complex tasks
- **Self-Consistent CoT**: Sample multiple reasoning paths and vote
- **Tree-of-Thought**: Explore reasoning as a search tree

### Reflection Modes

- **Post-Action**: Reflect after each tool call to validate results
- **Anticipatory**: Evaluate plans before execution
- **Continuous**: Combined pre/post reflection with periodic checks

### Memory Types

- **Short-Term**: Recent conversation context
- **RAG**: Semantic search over documents
- **SQL**: Structured data access via NL2SQL
- **Experience**: Learn from past mission outcomes

### Tools

Define tools with simple decorators:

```python
@tool(
    name="send_email",
    description="Send an email to a recipient",
    safety_policies=["require_user_confirmation"]
)
async def send_email(args: EmailInput, state: AgentState) -> EmailOutput:
    # Implementation
    pass
```

## Advanced Usage

### Multi-Agent Orchestration

```python
from textagent.agent.multi import CoordinatorAgent

coordinator = CoordinatorAgent(
    planning_agent=PlanningAgent(...),
    execution_agent=ExecutionAgent(...),
    reflection_agent=ReflectionAgent(...),
    memory_agent=MemoryAgent(...),
    constraint_agent=ConstraintAgent(...),
)

result = await coordinator.run(mission, session_id="session-123")
```

### Custom Policies

```python
from textagent.security.policies import Policy, PolicyContext, PolicyResult

class HighValueTransactionPolicy(Policy):
    id = "high_value_check"

    async def check(self, ctx: PolicyContext) -> PolicyResult:
        if ctx.action.tool_name == "purchase" and ctx.action.arguments.get("amount", 0) > 1000:
            return PolicyResult(
                allowed=True,
                require_confirmation=True,
                reason="High-value transaction requires human approval"
            )
        return PolicyResult(allowed=True)
```

### Evaluation

```python
from textagent.eval import EvalRunner, EvalDataset, LMJudge

dataset = EvalDataset(
    name="customer_support_v1",
    cases=[...]
)

runner = EvalRunner(
    agent_factory=lambda: create_agent(),
    judge=GPT4Judge()
)

metrics = await runner.run(dataset)
print(f"Accuracy: {metrics.accuracy}")
print(f"Completion rate: {metrics.completion_rate}")
```

## Project Structure

```
textagent/
├── types.py              # Core types (Message, Mission, Action, etc.)
├── model/                # Model abstraction & routing
│   ├── base.py
│   └── router.py
├── tools/                # Tools system
│   ├── base.py
│   ├── registry.py
│   └── decorators.py
├── memory/               # Memory stores
│   ├── base.py
│   ├── short_term.py
│   ├── rag.py
│   ├── sql.py
│   ├── experience.py
│   └── manager.py
├── reasoning/            # Strategies & planning
│   ├── strategies.py
│   ├── planner.py
│   └── reflection.py
├── agent/                # Core runtime
│   ├── loop.py
│   └── multi.py
├── security/             # Policies & guardrails
│   ├── policies.py
│   ├── guards.py
│   └── audit.py
├── tracing/              # Observability
│   └── types.py
├── eval/                 # Evaluation framework
│   └── judge.py
└── runtime/              # Session management
    └── session.py
```

## Design Philosophy

1. **No Magic**: Explicit configuration over conventions
2. **Type Safety**: Pydantic models everywhere for validation
3. **Composability**: Mix and match components as needed
4. **Production-Ready**: Security, observability, and error handling built-in
5. **Framework-Agnostic**: Pure Python, works with FastAPI, Django, workers, etc.

## License

MIT

## Contributing

Contributions welcome! Please see CONTRIBUTING.md for guidelines.
