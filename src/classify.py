"""Classify a commit / PR as QRE-eligible R&D activity (or not).

The IRS Section 174 / R&D credit definition:
  - Process of experimentation
  - Discovering technological information
  - Eliminating uncertainty
  - Developing a new or improved business component

NOT QRE: routine bug fixes, UI tweaks, content changes, dependency
bumps, refactoring without new functionality.

We use Qwen for volume — a typical engagement classifies 500-5000
commits and that has to cost ~$0.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "qwen3-30b"


@dataclass
class CommitClassification:
    sha: str
    is_qre: bool
    confidence: float
    rationale: str           # 1-2 sentences for the work-paper
    qre_category: str | None  # "experimentation"|"new-component"|"performance"|"integration"|null


PROMPT = """You classify software commits for IRS Section 174 R&D tax credit.

Output STRICT JSON:
{
  "is_qre": true|false,
  "confidence": 0.0-1.0,
  "rationale": "1-2 sentences on why",
  "qre_category": "experimentation|new-component|performance|integration|null"
}

QRE-eligible:
- New feature with technical uncertainty (will this approach work? what are
  the perf characteristics? do these libraries integrate?)
- Performance optimization where outcome is uncertain
- New integration with another system
- Original ML/AI development
- Algorithmic work

NOT QRE:
- Bug fixes
- Content / copy / UI tweaks
- Dependency bumps
- Refactoring with no behavior change
- Test-only changes
- Documentation
- Cosmetic CSS/styling
- Adding existing well-known libraries (the use is routine if the integration is trivial)

Be conservative — false-positive QRE flags expose the client to audit risk.
"""


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def classify_commit(*, sha: str, message: str, files_changed: list[str], diff_summary: str = "",
                    client: OpenAI | None = None) -> CommitClassification:
    c = client or OpenAI(base_url=DEFAULT_BASE_URL, api_key="lm-studio")

    user = f"""## Commit {sha}
Message: {message}

Files changed ({len(files_changed)}):
{chr(10).join('  - ' + f for f in files_changed[:30])}

Diff summary:
{diff_summary[:3000]}"""

    resp = c.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": user},
        ],
        max_tokens=400, temperature=0.0,
        response_format={"type": "json_object"},
    )
    text = (resp.choices[0].message.content or "").strip()
    if text.startswith("```"):
        text = text.strip("`").lstrip("json").strip()
    data = json.loads(text)
    return CommitClassification(
        sha=sha,
        is_qre=bool(data.get("is_qre", False)),
        confidence=float(data.get("confidence", 0.0)),
        rationale=str(data.get("rationale", ""))[:400],
        qre_category=data.get("qre_category"),
    )
