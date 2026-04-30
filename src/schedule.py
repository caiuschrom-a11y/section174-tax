"""Aggregate per-commit classifications into a Section 174 schedule.

The CPA-facing deliverable:
  - List of contributors with hours allocated
  - QRE-categorized commits per contributor
  - Estimated qualified wages per contributor
  - Summary by QRE category
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .classify import CommitClassification


@dataclass
class ContributorSchedule:
    name: str
    email: str
    total_commits: int
    qre_commits: int
    qre_pct: float
    annual_salary_usd: float = 0.0
    qualified_wages_usd: float = 0.0
    by_category: dict[str, int] = field(default_factory=dict)


@dataclass
class Section174Schedule:
    fiscal_year: int
    contributors: list[ContributorSchedule]
    total_commits: int
    total_qre_commits: int
    total_qualified_wages: float
    by_category: dict[str, int]


def build_schedule(*, fiscal_year: int,
                   commits: list[tuple[CommitClassification, str, str]],   # (cls, author_name, author_email)
                   salaries: dict[str, float] | None = None) -> Section174Schedule:
    """Roll commit classifications up by author, applying salary mapping.

    salaries: dict of email -> annual salary USD. If missing, qualified_wages
    will be 0 and the CPA fills in.
    """
    salaries = salaries or {}
    by_author: dict[tuple[str, str], list[CommitClassification]] = defaultdict(list)
    for cls, name, email in commits:
        by_author[(name, email)].append(cls)

    contributors = []
    total_qre_commits = 0
    total_commits = 0
    total_qualified_wages = 0.0
    cat_counter: dict[str, int] = defaultdict(int)

    for (name, email), classes in by_author.items():
        n_total = len(classes)
        n_qre = sum(1 for c in classes if c.is_qre)
        qre_pct = (n_qre / n_total) if n_total else 0.0
        annual = salaries.get(email, 0.0)
        wages = round(annual * qre_pct, 2)

        by_cat: dict[str, int] = defaultdict(int)
        for c in classes:
            if c.is_qre and c.qre_category:
                by_cat[c.qre_category] += 1
                cat_counter[c.qre_category] += 1

        contributors.append(ContributorSchedule(
            name=name, email=email,
            total_commits=n_total, qre_commits=n_qre,
            qre_pct=round(qre_pct * 100, 1),
            annual_salary_usd=annual,
            qualified_wages_usd=wages,
            by_category=dict(by_cat),
        ))
        total_commits += n_total
        total_qre_commits += n_qre
        total_qualified_wages += wages

    return Section174Schedule(
        fiscal_year=fiscal_year,
        contributors=sorted(contributors, key=lambda c: c.qualified_wages_usd, reverse=True),
        total_commits=total_commits,
        total_qre_commits=total_qre_commits,
        total_qualified_wages=round(total_qualified_wages, 2),
        by_category=dict(cat_counter),
    )
