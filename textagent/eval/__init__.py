"""
Evaluation framework for agent systems.

This module provides:
- Evaluation datasets and cases
- LM-as-Judge interface
- Metrics calculation
- Evaluation runner
"""

from textagent.eval.judge import EvalCase, EvalDataset, EvalMetrics, EvalRunner, JudgeResult, LMJudge

__all__ = [
    "EvalCase",
    "EvalDataset",
    "EvalMetrics",
    "EvalRunner",
    "JudgeResult",
    "LMJudge",
]
