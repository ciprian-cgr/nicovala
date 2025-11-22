"""
Reasoning strategy and reflection mode enums.

These define the high-level approaches for how agents think and reflect.
"""

from enum import Enum


class ReasoningStrategy(str, Enum):
    """
    High-level reasoning approach for the agent.

    Each strategy defines how the agent approaches problem-solving:

    - CoT (Chain-of-Thought): Single linear reasoning path, step-by-step
    - ReAct: Interleaved reasoning and acting with tools
    - DPPM: Decompose → Plan in Parallel → Merge
    - SCOT: Self-consistent CoT (sample multiple paths, vote)
    - ToT: Tree-of-Thought (search tree with backtracking)
    """

    COT = "cot"  # Chain-of-Thought
    REACT = "react"  # Reason + Act interleaving
    DPPM = "dppm"  # Decompose, Plan in Parallel, Merge
    SCOT = "scot"  # Self-consistent CoT
    TOT = "tot"  # Tree-of-Thought search


class ReflectionMode(str, Enum):
    """
    When and how the agent reflects on its actions.

    Reflection modes control metacognitive behavior:

    - NONE: No reflection, just execute
    - POST_ACTION: Reflect after each tool call
    - ANTICIPATORY: Reflect on plans before executing
    - CONTINUOUS: Both pre and post reflection + periodic checks
    """

    NONE = "none"
    POST_ACTION = "post_action"
    ANTICIPATORY = "anticipatory"
    CONTINUOUS = "continuous"
