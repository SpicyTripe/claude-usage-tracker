# -*- coding: utf-8 -*-
"""
Claude Code Token Usage Tracker

Analyzes local JSONL session transcripts to report token consumption
and estimated costs, with per-model breakdown and date range support.

Usage:
    python usage.py [--today | --date YYYY-MM-DD | --days N]
                    [--project-dir NAME] [--json]
"""
import json
import glob
import os
import sys
import io
import argparse
from datetime import datetime, timezone, timedelta
from collections import defaultdict

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Pricing Table (USD per million tokens)
# Keep in sync with references/pricing.md
PRICING = {
    "claude-opus-4-8": {"input": 15.00, "output": 75.00, "cache_read": 1.50, "cache_create": 18.75},
    "claude-opus-4-7": {"input": 15.00, "output": 75.00, "cache_read": 1.50, "cache_create": 18.75},
    "claude-opus-4-6": {"input": 15.00, "output": 75.00, "cache_read": 1.50, "cache_create": 18.75},
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00, "cache_read": 0.30, "cache_create": 3.75},
    "claude-haiku-4-5-20251001": {"input": 0.80, "output": 4.00, "cache_read": 0.08, "cache_create": 1.00},
    "default": {"input": 3.00, "output": 15.00, "cache_read": 0.30, "cache_create": 3.75},
}

DAILY_QUOTA_USD = 50.00
CLAUDE_HOME = os.path.expanduser("~/.claude")
PROJECTS_DIR = os.path.join(CLAUDE_HOME, "projects")
CACHE_FILE = os.path.join(CLAUDE_HOME, "usage_tracker.json")


def get_pricing(model_name):
    return PRICING.get(model_name, PRICING["default"])


def compute_cost(usage, model_name):
    p = get_pricing(model_name)
    ci = (usage.get("input_tokens", 0) / 1e6) * p["input"]
    co = (usage.get("output_tokens", 0) / 1e6) * p["output"]
    cr = (usage.get("cache_read_input_tokens", 0) / 1e6) * p["cache_read"]
    cc = (usage.get("cache_creation_input_tokens", 0) / 1e6) * p["cache_create"]
    return {"input": ci, "output": co, "cache_read": cr, "cache_create": cc, "total": ci + co + cr + cc}


def parse_args():
    parser = argparse.ArgumentParser(description="Analyze Claude Code token usage from JSONL transcripts")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--today", action="store_true", default=True, help="Scan today (default)")
    group.add_argument("--date", type=str, metavar="YYYY-MM-DD", help="Scan a specific date")
    group.add_argument("--days", type=int, metavar="N", help="Scan the last N days")
    parser.add_argument("--project-dir", type=str, metavar="NAME", help="Scan one project directory only")
    parser.add_argument("--json", action="store_true", dest="json_output", help="Output as JSON")
    return parser.parse_args()


def get_date_range(args):
    now = datetime.now(timezone.utc)
    end_date = now.date()
    if args.date:
        try:
            start_date = end_date = datetime.strptime(args.date, "%Y-%m-%d").date()
        except ValueError:
            print(f"Error: Invalid date '{args.date}'. Use YYYY-MM-DD.", file=sys.stderr)
            sys.exit(1)
    elif args.days:
        start_date = end_date - timedelta(days=args.days - 1)
    else:
        start_date = end_date
    return start_date, end_date


def discover_projects(project_dir_filter=None):
    if project_dir_filter:
        path = os.path.join(PROJECTS_DIR, project_dir_filter)
        if os.path.isdir(path):
            return [path]
        print(f"Warning: Project '{project_dir_filter}' not found.", file=sys.stderr)
        return []
    projects = []
    if os.path.isdir(PROJECTS_DIR):
        for entry in sorted(os.listdir(PROJECTS_DIR)):
            full = os.path.join(PROJECTS_DIR, entry)
            if os.path.isdir(full):
                projects.append(full)
    return projects


def find_jsonl_files(project_dirs):
    files = []
    for proj in project_dirs:
        files.extend(glob.glob(os.path.join(proj, "*.jsonl")))
        files.extend(glob.glob(os.path.join(proj, "*", "subagents", "*.jsonl")))
    return sorted(files)


def in_range(ts, start, end):
    if not ts:
        return False
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return start <= dt.date() <= end
    except (ValueError, TypeError):
        return False


def date_key(ts):
    if not ts:
        return "unknown"
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).date().isoformat()
    except (ValueError, TypeError):
        return "unknown"


def process_files(jsonl_files, start_date, end_date):
    per_model = defaultdict(lambda: {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "cache_create_tokens": 0, "cost_usd": 0.0})
    per_day = defaultdict(lambda: {"cost_usd": 0.0, "total_tokens": 0})
    sessions = 0
    for fpath in jsonl_files:
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                for line in f:
                    if "usage" not in line or "input_tokens" not in line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if rec.get("type") != "assistant":
                        continue
                    msg = rec.get("message", {})
                    model = msg.get("model", "unknown")
                    usage = msg.get("usage", {})
                    if (not usage.get("input_tokens") and not usage.get("output_tokens")
                            and not usage.get("cache_read_input_tokens") and not usage.get("cache_creation_input_tokens")):
                        continue
                    ts = rec.get("timestamp", "")
                    if not in_range(ts, start_date, end_date):
                        continue
                    if model in ("<synthetic>", "unknown"):
                        continue
                    dk = date_key(ts)
                    cost = compute_cost(usage, model)
                    per_model[model]["input_tokens"] += usage.get("input_tokens", 0)
                    per_model[model]["output_tokens"] += usage.get("output_tokens", 0)
                    per_model[model]["cache_read_tokens"] += usage.get("cache_read_input_tokens", 0)
                    per_model[model]["cache_create_tokens"] += usage.get("cache_creation_input_tokens", 0)
                    per_model[model]["cost_usd"] += cost["total"]
                    tt = sum(usage.get(k, 0) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                    per_day[dk]["cost_usd"] += cost["total"]
                    per_day[dk]["total_tokens"] += tt
                    sessions += 1
        except (IOError, OSError) as e:
            print(f"Warning: {fpath}: {e}", file=sys.stderr)
    return {"per_model": dict(per_model), "per_day": dict(per_day), "sessions_count": sessions}


def fmt(n):
    return f"{n:,}"


def print_human(results, start, end, proj_names):
    pm = results["per_model"]
    pd = results["per_day"]
    sc = results["sessions_count"]
    if start == end:
        print(f"Date: {start.isoformat()}  Sessions: {sc}")
    else:
        print(f"Date Range: {start.isoformat()} to {end.isoformat()}  Sessions: {sc}")
    print(f"Projects: {', '.join(proj_names)}\n")
    ti = to = tcr = tcc = tc = 0.0
    hdr = f"{'Model':<35} {'Input':>10} {'Output':>10} {'CacheR':>10} {'CacheW':>10} {'Cost':>10}"
    print(hdr)
    print("-" * len(hdr))
    for m in sorted(pm):
        d = pm[m]
        i, o, cr, cc, c = d["input_tokens"], d["output_tokens"], d["cache_read_tokens"], d["cache_create_tokens"], d["cost_usd"]
        ti += i; to += o; tcr += cr; tcc += cc; tc += c
        sn = m.replace("claude-", "").replace("-20251001", "")
        print(f"{sn:<35} {fmt(i):>10} {fmt(o):>10} {fmt(cr):>10} {fmt(cc):>10} ${c:>9.2f}")
    print("-" * len(hdr))
    tt = ti + to + tcr + tcc
    print(f"{'TOTAL':<35} {fmt(int(ti)):>10} {fmt(int(to)):>10} {fmt(int(tcr)):>10} {fmt(int(tcc)):>10} ${tc:>9.2f}\n")
    if pd and start != end:
        print("Daily Breakdown:")
        print(f"{'Date':<15} {'Tokens':>12} {'Cost (USD)':>12}")
        print("-" * 40)
        for ds in sorted(pd):
            tt_str = fmt(int(pd[ds]['total_tokens']))
            print(f"{ds:<15} {tt_str:>12} ${pd[ds]['cost_usd']:>11.2f}")
        print()
    rem = DAILY_QUOTA_USD - tc
    print(f"Total Cost:      ${tc:>9.2f}")
    print(f"Daily Quota:     ${DAILY_QUOTA_USD:>9.2f}")
    print(f"{'Over budget':>16}     ${abs(rem):>9.2f}" if rem < 0 else f"Remaining:       ${rem:>9.2f}")


def print_json(results, start, end, proj_names):
    pm = results["per_model"]
    pd = results["per_day"]
    totals = {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "cache_create_tokens": 0, "total_tokens": 0, "cost_usd": 0.0}
    pmo = {}
    for m in sorted(pm):
        d = pm[m]
        totals["input_tokens"] += d["input_tokens"]
        totals["output_tokens"] += d["output_tokens"]
        totals["cache_read_tokens"] += d["cache_read_tokens"]
        totals["cache_create_tokens"] += d["cache_create_tokens"]
        totals["cost_usd"] += d["cost_usd"]
        pmo[m] = {k: round(d[k], 4) if k == "cost_usd" else d[k] for k in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_create_tokens", "cost_usd")}
    totals["total_tokens"] = totals["input_tokens"] + totals["output_tokens"] + totals["cache_read_tokens"] + totals["cache_create_tokens"]
    totals["cost_usd"] = round(totals["cost_usd"], 4)
    pdo = {ds: {"cost_usd": round(pd[ds]["cost_usd"], 4), "total_tokens": pd[ds]["total_tokens"]} for ds in sorted(pd)}
    out = {"date_range": {"start": start.isoformat(), "end": end.isoformat()}, "projects_scanned": proj_names, "sessions_count": results["sessions_count"], "per_model": pmo, "per_day": pdo, "totals": totals, "daily_quota_usd": DAILY_QUOTA_USD, "remaining_usd": round(DAILY_QUOTA_USD - totals["cost_usd"], 4)}
    print(json.dumps(out, indent=2, ensure_ascii=False))


def update_cache(results, start, end):
    cache = {}
    if os.path.isfile(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cache = json.load(f)
        except (json.JSONDecodeError, IOError):
            cache = {}
    cache.setdefault("daily_quota_usd", DAILY_QUOTA_USD)
    cache.setdefault("currency", "USD")
    cache.setdefault("pricing_per_million_tokens", {m: p for m, p in PRICING.items() if m != "default"})
    cache.setdefault("records", {})
    ti = sum(d["input_tokens"] for d in results["per_model"].values())
    to = sum(d["output_tokens"] for d in results["per_model"].values())
    tcc = sum(d["cache_create_tokens"] for d in results["per_model"].values())
    tcr = sum(d["cache_read_tokens"] for d in results["per_model"].values())
    tc = sum(d["cost_usd"] for d in results["per_model"].values())
    if start == end:
        dk = start.isoformat()
        ms = ", ".join(sorted(results["per_model"].keys()))
        # Map data keys to pricing keys
        cost_map = [
            ("input", "input_tokens"),
            ("output", "output_tokens"),
            ("cache_create", "cache_create_tokens"),
            ("cache_read", "cache_read_tokens"),
        ]
        breakdown = {}
        for out_key, data_key, price_key in [
            ("input", "input_tokens", "input"),
            ("output", "output_tokens", "output"),
            ("cache_creation", "cache_create_tokens", "cache_create"),
            ("cache_read", "cache_read_tokens", "cache_read"),
        ]:
            breakdown[out_key] = round(
                sum((d[data_key] / 1e6) * get_pricing(m)[price_key]
                    for m, d in results["per_model"].items()), 2
            )
        cache["records"][dk] = {
            "input_tokens": ti, "output_tokens": to, "cache_creation_tokens": tcc, "cache_read_tokens": tcr,
            "cost_breakdown_usd": breakdown,
            "estimated_cost_usd": round(tc, 2), "models": ms, "sessions": results["sessions_count"],
            "note": "JSONL real data, auto-generated by usage skill",
        }
    else:
        rk = f"{start.isoformat()}__{end.isoformat()}"
        cache["records"][rk] = {"input_tokens": ti, "output_tokens": to, "cache_creation_tokens": tcc, "cache_read_tokens": tcr, "estimated_cost_usd": round(tc, 2), "sessions": results["sessions_count"], "note": f"JSONL real data, range {start} to {end}"}
    cache["last_updated"] = datetime.now(timezone.utc).isoformat()
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2, ensure_ascii=False)
    except IOError as e:
        print(f"Warning: Could not write cache: {e}", file=sys.stderr)


def main():
    args = parse_args()
    start, end = get_date_range(args)
    projs = discover_projects(args.project_dir)
    if not projs:
        print("No project directories found under ~/.claude/projects/", file=sys.stderr)
        sys.exit(1)
    pnames = [os.path.basename(p) for p in projs]
    files = find_jsonl_files(projs)
    if not files:
        print(f"No .jsonl files found in {', '.join(pnames)}", file=sys.stderr)
        sys.exit(1)
    results = process_files(files, start, end)
    if results["sessions_count"] == 0:
        if args.json_output:
            print(json.dumps({"error": "No usage data found", "date_range": {"start": start.isoformat(), "end": end.isoformat()}}, indent=2))
        else:
            print(f"No usage data found for {start.isoformat()} to {end.isoformat()}")
        sys.exit(0)
    if args.json_output:
        print_json(results, start, end, pnames)
    else:
        print_human(results, start, end, pnames)
    update_cache(results, start, end)


if __name__ == "__main__":
    main()
