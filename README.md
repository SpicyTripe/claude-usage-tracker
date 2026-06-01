# Claude Usage Tracker

A Claude Code skill that analyzes local JSONL session transcripts to report token consumption and estimated costs, with per-model breakdown and date range support.

## Features

- **Auto-detects models** — each assistant message is priced by its actual model (Opus, Sonnet, Haiku)
- **Date range scanning** — today, specific date (`--date`), or last N days (`--days`)
- **Per-model cost breakdown** — see exactly how much each model costs
- **Per-day breakdown** — when scanning multiple days
- **Project directory filtering** — scan all or a specific one with `--project-dir`
- **JSON output** — programmatic mode with `--json` for scripting
- **Session caching** — results saved to `~/.claude/usage_tracker.json`
- **Quota tracking** — configurable daily quota with remaining budget display
- **Subagent support** — automatically scans `subagents/` directories

## Installation

### Option A: Git Clone

```bash
git clone https://github.com/malamaodu/claude-usage-tracker.git ~/.claude/plugins/external_plugins/claude-usage-tracker
```

### Option B: Manual Copy

Copy all files into `~/.claude/plugins/external_plugins/claude-usage-tracker/` maintaining the directory structure.

### Option C: Direct Skill Install

```bash
cp -r skills/usage/ ~/.claude/skills/usage/
```

## Usage

### As a Claude Code Skill

The skill triggers automatically on usage-related topics:

```
/usage
Show me today's usage
今日用量
How much did Claude cost me yesterday?
```

### Running the Script Directly

```bash
python ~/.claude/plugins/external_plugins/claude-usage-tracker/skills/usage/scripts/usage.py
python .../scripts/usage.py --date 2026-05-28
python .../scripts/usage.py --days 7
python .../scripts/usage.py --project-dir C--Users-why --json
```

## Example Output

```
Date: 2026-06-01  Sessions: 35
Projects: C--Users-why

Model                               Input     Output     CacheR     CacheW       Cost
---------------------------------------------------------------------------
opus-4-8                         461,263     16,458    127,572    236,245 $     8.99
---------------------------------------------------------------------------
TOTAL                            461,263     16,458    127,572    236,245 $     8.99

Total Cost:      $     8.99
Daily Quota:     $    50.00
Remaining:       $    41.01
```

## Project Structure

```
claude-usage-tracker/
├── .claude-plugin/
│   └── plugin.json
├── skills/
│   └── usage/
│       ├── SKILL.md
│       ├── scripts/
│       │   └── usage.py
│       └── references/
│           └── pricing.md
├── .gitignore
├── LICENSE
└── README.md
```

## Configuration

- **Daily quota**: Edit `DAILY_QUOTA_USD` in `scripts/usage.py`
- **Pricing**: Edit both the `PRICING` dict in `usage.py` and `references/pricing.md`

## License

MIT
