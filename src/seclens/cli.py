from __future__ import annotations

import argparse
from pathlib import Path

from .agents.analyzer import analyze_case
from .parsers.input_loader import load_case
from .report.markdown import render_markdown
from .web import run_web


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="seclens", description="SecLens-MSP phishing and fraud triage CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_parser = subparsers.add_parser("analyze", help="Analyze one case file and generate a Markdown report")
    analyze_parser.add_argument("input", help="Path to a JSON, TXT, LOG, MD, or EML file")
    analyze_parser.add_argument("--out", "-o", help="Output Markdown report path")

    web_parser = subparsers.add_parser("web", help="Run the local browser-based triage app")
    web_parser.add_argument("--host", default="127.0.0.1", help="Bind host")
    web_parser.add_argument("--port", type=int, default=8501, help="Bind port")

    args = parser.parse_args(argv)
    if args.command == "analyze":
        case = load_case(args.input)
        result = analyze_case(case)
        report = render_markdown(result)
        if args.out:
            output = Path(args.out)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(report, encoding="utf-8")
            print(f"Report written to {output}")
        else:
            print(report)
    elif args.command == "web":
        run_web(host=args.host, port=args.port)
