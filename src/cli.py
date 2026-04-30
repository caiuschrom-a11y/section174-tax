"""Section 174 CLI."""

from __future__ import annotations

import json
from pathlib import Path

import click


@click.group()
def cli() -> None:
    """Section 174 R&D tax-credit preparation tools."""


@cli.command(name="classify-repo")
@click.option("--repo", required=True, help="GitHub owner/repo")
@click.option("--token", help="GitHub PAT (or set GITHUB_TOKEN env)")
@click.option("--year", type=int, required=True, help="Fiscal year")
@click.option("--out", type=click.Path(path_type=Path), default=Path("classifications.jsonl"))
def classify_repo(repo: str, token: str | None, year: int, out: Path) -> None:
    """Walk every commit in `repo` for the year and classify each via Qwen.

    For very large repos this can take hours. Use --since/--until in v1.
    v0 documents the integration; the operator wires PyGithub themselves
    if they need the live walk. Below is a stub showing the loop.
    """
    click.echo(f"would walk commits in {repo} for fiscal year {year}")
    click.echo("(stub — wire PyGithub commit iteration here)")
    click.echo(f"results would land in {out}")


@cli.command(name="build-schedule")
@click.argument("classifications_jsonl", type=click.Path(exists=True, path_type=Path))
@click.option("--year", type=int, required=True)
@click.option("--salaries", type=click.Path(path_type=Path), help="JSON {email: annual_salary_usd}")
def build_schedule_cmd(classifications_jsonl: Path, year: int, salaries: Path | None) -> None:
    """Aggregate per-commit classifications into a Section 174 schedule."""
    from .classify import CommitClassification
    from .schedule import build_schedule

    salary_map: dict[str, float] = {}
    if salaries:
        salary_map = json.loads(salaries.read_text(encoding="utf-8"))

    rows: list[tuple[CommitClassification, str, str]] = []
    for line in classifications_jsonl.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        cls = CommitClassification(
            sha=d["sha"], is_qre=d["is_qre"], confidence=d["confidence"],
            rationale=d["rationale"], qre_category=d.get("qre_category"),
        )
        rows.append((cls, d.get("author_name", "unknown"), d.get("author_email", "")))

    sched = build_schedule(fiscal_year=year, commits=rows, salaries=salary_map)

    click.echo(f"# Section 174 Schedule — FY{sched.fiscal_year}")
    click.echo(f"Total commits: {sched.total_commits}")
    click.echo(f"QRE commits:   {sched.total_qre_commits} ({sched.total_qre_commits/max(sched.total_commits,1)*100:.1f}%)")
    click.echo(f"Qualified wages estimate: ${sched.total_qualified_wages:,.2f}\n")
    click.echo("## By contributor")
    for c in sched.contributors:
        click.echo(f"  {c.name} <{c.email}>")
        click.echo(f"    {c.qre_commits}/{c.total_commits} QRE ({c.qre_pct}%)  "
                   f"wages=${c.qualified_wages_usd:,.0f}")


if __name__ == "__main__":
    cli()
