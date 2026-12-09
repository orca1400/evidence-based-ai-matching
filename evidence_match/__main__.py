"""Command-line entry point. Run from the repository root."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .data import EXAMPLES, load_inputs, load_labels
from .evaluation import benchmark
from .matching import REQUIREMENTS, verify


def main():
    parser = argparse.ArgumentParser(description="Review traceable claims in a synthetic depot pilot.")
    parser.add_argument("--data-dir", type=Path, default=EXAMPLES)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="inspect decisions, citations and rejected proposals")
    demo.add_argument("profile", nargs="?", default="bay-01")
    commands.add_parser("benchmark", help="evaluate all three methods against the labeled matrix")
    args = parser.parse_args()
    try:
        profiles, proposals = load_inputs(args.data_dir)
        if args.command == "benchmark":
            output = benchmark(profiles, proposals, load_labels(args.data_dir, profiles))
        else:
            if args.profile not in profiles:
                parser.error("Choose a profile from: " + ", ".join(sorted(profiles)))
            decisions = verify(args.profile, profiles[args.profile], proposals)
            output = {"profile": args.profile, "decisions": {
                key: {"requirement": REQUIREMENTS[key].statement, **asdict(value)}
                for key, value in decisions.items()
            }}
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"Input error: {error}\n")
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
