---
name: usage
description: Analyze Claude Code token usage and estimated costs from local JSONL session transcripts. Use when the user asks about 用量, 今日用量, 花费, 费用, 配额, usage, token usage, daily cost, claude usage, cost tracking, how many tokens, token consumption, session costs, quota, remaining budget, or any question about how much Claude Code has been used or spent.
allowed-tools: [Bash, Read, Glob, Write]
---

# Usage Tracker

Analyze Claude Code's local JSONL transcript files to report token consumption and estimated costs with per-model breakdown.

## Quick Start

Run the usage analysis script:

```bash
python "<plugin-path>/skills/usage/scripts/usage.py"
```

The script auto-discovers all project directories under `~/.claude/projects/`.

## Script Options

| Flag | Description | Default |
|------|-------------|---------|
| `--today` | Scan today's UTC date | Enabled by default |
| `--date YYYY-MM-DD` | Scan a specific date | — |
| `--days N` | Scan the last N days | — |
| `--project-dir NAME` | Scan one project directory only | Scans all |
| `--json` | Output as JSON | Human-readable table |

### Examples

```bash
# Today's usage
python "scripts/usage.py"

# Specific date
python "scripts/usage.py" --date 2026-05-28

# Last 7 days
python "scripts/usage.py" --days 7

# One project, JSON output
python "scripts/usage.py" --project-dir C--Users-why --json
```

## Interpreting Results

The output includes per-model token breakdown (input, output, cache read, cache write) with costs, per-day breakdown for multi-day scans, and quota tracking. Costs are computed using the pricing table in `references/pricing.md`.

### JSON Output Structure

When `--json` is used, the output contains: `date_range`, `projects_scanned`, `sessions_count`, `per_model` (tokens + cost per model), `per_day` (tokens + cost per day), `totals`, `daily_quota_usd`, `remaining_usd`.

## Reference Files

- **Pricing**: `references/pricing.md` — per-model pricing table
- **Script**: `scripts/usage.py` — full implementation
