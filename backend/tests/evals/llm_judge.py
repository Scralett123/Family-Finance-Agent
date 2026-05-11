# tests/evals/llm_judge.py
"""LLM-as-judge evaluator for NL2SQL accuracy assessment.

S4 spike output: evaluates whether a generated SQL query produces results that
correctly answer the user's natural-language question.
TODO(task-4.1): wire up to actual LLM call once NL2SQL use case is implemented.
"""

from dataclasses import dataclass
from enum import StrEnum


class JudgeVerdict(StrEnum):
    CORRECT = "correct"
    PARTIALLY_CORRECT = "partially_correct"
    INCORRECT = "incorrect"
    CANNOT_JUDGE = "cannot_judge"


@dataclass(frozen=True)
class JudgeResult:
    verdict: JudgeVerdict
    score: float  # 0.0 – 1.0
    reasoning: str
    question: str
    generated_sql: str


LLM_JUDGE_SYSTEM_PROMPT = """\
You are an expert SQL evaluator for a family finance application.

You will be given:
1. A natural-language question the user asked
2. The SQL query that was generated to answer it
3. The query result (as JSON rows)

Your job: decide whether the SQL query correctly answers the question.

Scoring rubric:
- 1.0 (correct): SQL fully answers the question with accurate results
- 0.5 (partially_correct): SQL captures intent but has minor issues (wrong aggregation, missing filter, etc.)
- 0.0 (incorrect): SQL does not answer the question or produces wrong results
- cannot_judge: insufficient context to evaluate

Return JSON:
{
  "verdict": "correct" | "partially_correct" | "incorrect" | "cannot_judge",
  "score": <float 0.0-1.0>,
  "reasoning": "<one sentence explanation>"
}
"""

LLM_JUDGE_USER_PROMPT_TEMPLATE = """\
Question: {question}

Generated SQL:
{sql}

Query result (first 5 rows):
{result_sample}

Evaluate whether this SQL correctly answers the question.
"""


def build_judge_prompt(question: str, sql: str, result_sample: str) -> str:
    """Return the formatted judge evaluation prompt."""
    return LLM_JUDGE_USER_PROMPT_TEMPLATE.format(
        question=question,
        sql=sql,
        result_sample=result_sample,
    )


def parse_judge_response(response_json: str, question: str, sql: str) -> JudgeResult:
    """Parse LLM judge response JSON into a JudgeResult.

    Raises ValueError if the response cannot be parsed.
    TODO(task-4.1): implement after wiring up actual LLM call.
    """
    raise NotImplementedError(
        "parse_judge_response: full implementation in Sprint 4 Task 4.1"
    )
