"""CLI: python -m agent.cli --request '{"lot_id":"STRAW-001"}'"""
import argparse
import json
from pathlib import Path
from .core import run_agent

def main():
    p = argparse.ArgumentParser(description="Reproducible Fresh Food Decision Agent")
    p.add_argument("--request", help="Request as JSON string")
    p.add_argument("--request-file", help="Request JSON file")
    p.add_argument("--version", choices=["v1", "v2"], default="v2")
    p.add_argument("--today", default="2026-11-01", help="Frozen evaluation date for repeatable demo")
    p.add_argument("--output", help="Write full JSON output to a file")
    args = p.parse_args()
    if bool(args.request) == bool(args.request_file):
        p.error("Provide exactly one of --request or --request-file")
    req = json.loads(args.request) if args.request else json.loads(Path(args.request_file).read_text(encoding="utf-8"))
    result = run_agent(req, version=args.version, today=args.today)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)

if __name__ == "__main__":
    main()
