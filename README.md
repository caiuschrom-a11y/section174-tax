# section174-tax

Section 174 R&D tax-credit preparation. Reads a startup's GitHub
repos, classifies each commit as QRE-eligible (Qualified Research
Expense) or not, drafts a Section 174 schedule for the company's CPA.

## Why this exists

Post-TCJA, Section 174 forces R&D capitalization (5/15-year amortization)
unless companies properly document QRE allocation per employee. Most
software startups *can* claim significant R&D credit but don't because
the prep work is too painful to do manually.

CPAs charge $5-25K to do this. We do the heavy lifting (commit-by-commit
classification + schedule draft) at $2-10K, then the CPA reviews and signs.

## Pricing

- $2,000 one-time per fiscal year — single repo, up to 50 contributors
- $5,000 — multi-repo (up to 5), 50-200 contributors
- $10,000+ — enterprise, 5+ repos, 200+ contributors, full work-papers
- $499/mo retainer — quarterly schedule prep + Q&A access

## Architecture

```
GitHub repo + fiscal year
        │
        ▼
classify.py      Qwen classifies each commit (is_qre, confidence, rationale)
        │
        ▼
schedule.py      Roll up by author × category × salary
        │
        ▼
CLI emits        Section174Schedule for CPA review
```

## Run

```powershell
cd C:\openclaw-products\section174-tax
python -m venv .venv
.\.venv\Scripts\activate
pip install -e .

# 1. Walk repo (operator wires PyGithub commit iteration)
sec174 classify-repo --repo myco/app --year 2025 --out classifications.jsonl

# 2. Build the schedule
sec174 build-schedule classifications.jsonl --year 2025 \
       --salaries salaries.json
```

## Compliance notes

- We are NOT giving tax advice. Output is a *draft* for the CPA who
  signs the return.
- Classification is conservative-leaning to reduce audit risk.
- Each QRE flag includes a rationale string suitable for inclusion in
  the work-paper (auditable trail).
- Contributors flagged QRE need contemporaneous documentation
  (commit messages count) per IRS requirements.

## Roadmap

- [ ] PyGithub commit iteration (live wiring)
- [ ] Per-author QRE-percentage time-allocation reports
- [ ] PDF generation of work-papers
- [ ] Multi-repo aggregation
- [ ] Integration with Gusto/Rippling for salary auto-pull
