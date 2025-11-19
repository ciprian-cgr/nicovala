# TextAgent Architecture

This document describes the architecture and design principles of the TextAgent SDK.

## Overview

TextAgent is a headless Python SDK for building production-ready LLM agents. It implements a Think → Act → Observe → Reflect cycle with strong typing, security, and observability.

## Core Principles

1. **Explicit over Implicit**: No magic, all configuration is explicit
2. **Type Safety**: Pydantic models everywhere for validation
3. **Composability**: Mix and match components as needed
4. **Production-Ready**: Security, observability, and error handling built-in
5. **Framework-Agnostic**: Pure Python, works anywhere

## Architecture Layers

```
┌─────────────────────────────────────────────────────┐
│                  Application Layer                   │
│         (FastAPI, Django, Workers, CLI)             │
└─────────────────────┬───────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────┐
│                  AgentLoop Runtime                   │
│  Orchestrates: Think → Act → Observe → Reflect      │
└─────────────────────┬───────────────────────────────┘
                      │
      ┌───────────────┼───────────────┐
      │               │               │
┌─────▼─────┐  ┌─────▼─────┐  ┌─────▼─────┐
│  Planner  │  │   Tools   │  │  Memory   │
│ (Reasoning)│  │ (Actions) │  │ (Context) │
└───────────┘  └───────────┘  └───────────┘
      │               │               │
┌─────▼─────┐  ┌─────▼─────┐  ┌─────▼─────┐
│Reflection │  │ Policies  │  │   Model   │
└───────────┘  └───────────┘  └───────────┘
```

## Component Breakdown

### 1. Core Types (`textagent/types.py`)

Foundation types used throughout:
- **Message**: Conversation unit (role + content)
- **Mission**: Task definition with goal and constraints
- **Action**: What the agent decides to do
- **Observation**: What the agent sees as result
- **AgentState**: Complete runtime state
- **AgentConfig**: How agent should behave

### 2. Model Layer (`textagent/model/`)

LLM abstraction and routing:
- **Model**: Abstract interface for LLM providers
- **ModelRouter**: Intelligent model selection (cost/latency/capability)
- Uses pydantic-ai internally for structured I/O

### 3. Tools System (`textagent/tools/`)

Agent's hands for external actions:
- **ToolSpec**: Schema + metadata
- **Tool**: Execution logic
- **ToolRegistry**: Central tool management
- **@tool decorator**: Easy tool definition

Tool categories:
- Information Retrieval (search, lookup)
- Actions (send_email, create_ticket)
- HITL (ask_human, request_confirmation)

### 4. Memory System (`textagent/memory/`)

Multi-modal context management:
- **ShortTermMemory**: Recent conversation
- **RagMemory**: Semantic document search
- **SqlMemory**: Structured data access
- **ExperienceStore**: Learn from past missions
- **MemoryManager**: Orchestrates all stores

### 5. Reasoning (`textagent/reasoning/`)

How agents think:

**Strategies:**
- **CoT**: Chain-of-thought (linear reasoning)
- **ReAct**: Reason + Act interleaving
- **DPPM**: Decompose → Plan Parallel → Merge
- **SCOT**: Self-consistent CoT (voting)
- **ToT**: Tree-of-thought (search)

**Reflection Modes:**
- **None**: No reflection
- **PostAction**: After tool calls
- **Anticipatory**: Before execution
- **Continuous**: Both + periodic checks

### 6. Agent Loop (`textagent/agent/`)

Core runtime implementing the operational cycle:

```python
while not done and iterations < max:
    1. Scan the Scene (retrieve context from memory)
    2. Think It Through (planner generates plan/action)
    3. Take Action (execute tool or provide answer)
    4. Observe (capture result)
    5. Reflect (evaluate progress, check errors)

    if error or complete:
        break
```

### 7. Security (`textagent/security/`)

Guardrails and safety:
- **Policies**: Deterministic business rules
- **GuardModels**: ML-based safety checks
- **AuditLogger**: Tamper-evident logging

### 8. Observability (`textagent/tracing/`, `textagent/eval/`)

Monitoring and evaluation:
- **Tracer**: Span-based tracing (OpenTelemetry-compatible)
- **LM-as-Judge**: Quality evaluation
- **EvalRunner**: Automated testing

### 9. Runtime (`textagent/runtime/`)

Session management:
- **SessionStore**: Abstract persistence
- Implementations for Redis, DB, etc.

## Data Flow

### Mission Execution

```
1. Mission Created
   ↓
2. AgentLoop.run(mission, session_id)
   ↓
3. Initialize AgentState
   ↓
4. Retrieve Context (Memory)
   ↓
5. LOOP START
   ├─ Select Model (Router)
   ├─ Generate Plan (Planner)
   ├─ [Optional] Anticipatory Reflection
   ├─ Execute Action (Tools)
   ├─ Capture Observation
   ├─ Post-Action Reflection
   ├─ Check Completion
   └─ If not done, continue loop
   ↓
6. Return AgentResult
```

### Tool Execution

```
1. Planner decides to call tool
   ↓
2. Create Action(type=TOOL_CALL, tool_name, arguments)
   ↓
3. PolicyEngine validates action
   ↓
4. ToolRegistry.get(tool_name)
   ↓
5. Validate arguments (Pydantic)
   ↓
6. Execute tool(args, state)
   ↓
7. Validate output (Pydantic)
   ↓
8. Create Observation(source=TOOL, content, raw)
   ↓
9. Append to state.observations
```

## Extension Points

### Custom Tools

```python
@tool(name="my_tool", description="...")
async def my_tool(args: InputModel, state: AgentState) -> OutputModel:
    # Your logic
    return OutputModel(...)
```

### Custom Memory Stores

```python
class MyMemoryStore(MemoryStore):
    async def get(self, query: MemoryQuery) -> list[MemoryRecord]:
        # Your retrieval logic
        pass

    async def put(self, record: MemoryRecord) -> None:
        # Your storage logic
        pass
```

### Custom Policies

```python
class MyPolicy(Policy):
    async def check(self, ctx: PolicyContext) -> PolicyResult:
        # Your validation logic
        return PolicyResult(allowed=True)
```

### Custom Planners

```python
class MyPlanner(Planner):
    async def plan(self, mission: Mission, state: AgentState) -> Plan:
        # Your planning logic
        return Plan(steps=[...])
```

## Multi-Agent Pattern

For complex workflows, use specialized agents:

```
CoordinatorAgent
├─ PlanningAgent (strategy: DPPM)
├─ ConstraintAgent (validates requirements)
├─ MemoryAgent (enriches context)
├─ ExecutionAgent (executes with tools)
└─ ReflectionAgent (evaluates quality)
```

Each agent is a configured `AgentLoop` with specific:
- Tools
- Memory stores
- Reasoning strategy
- Reflection mode

## Performance Considerations

1. **Model Selection**: Use cheap models for simple tasks
2. **Memory Filtering**: Only retrieve relevant context
3. **Tool Caching**: Cache expensive tool results
4. **Iteration Limits**: Prevent runaway loops
5. **Tracing**: Monitor hotspots

## Security Considerations

1. **Input Validation**: All tool arguments validated via Pydantic
2. **Policy Enforcement**: Check before executing risky actions
3. **Guard Models**: Screen for prompt injection, jailbreaks
4. **Audit Logging**: Record all tool executions
5. **HITL Gates**: Require human approval for critical actions

## Testing Strategy

1. **Unit Tests**: Test individual components (tools, policies)
2. **Integration Tests**: Test agent loop with mocks
3. **Evaluation**: Use LM-as-judge on test datasets
4. **Regression Tests**: Track quality metrics over time

## Deployment Patterns

### Synchronous API

```python
@app.post("/chat")
async def chat(request: ChatRequest):
    mission = Mission(id=..., goal=request.message, origin=MissionOrigin.USER)
    result = await agent.run(mission, session_id=request.session_id)
    return {"answer": result.final_answer}
```

### Background Worker

```python
@celery.task
async def process_mission(mission_id: str):
    mission = load_mission(mission_id)
    result = await agent.run(mission, session_id=mission.id)
    save_result(mission_id, result)
```

### Streaming

```python
async def stream_agent(mission: Mission, session_id: str):
    # Modify AgentLoop to yield observations
    async for observation in agent.run_stream(mission, session_id):
        yield observation
```

## Future Enhancements

1. **Streaming Support**: Yield observations in real-time
2. **Tool Parallelization**: Execute independent tools concurrently
3. **Plan Optimization**: Learn which strategies work best
4. **Automatic Recovery**: Retry failed actions intelligently
5. **Multi-Modal**: Support images, audio, video
6. **Federated Learning**: Share experiences across agents
