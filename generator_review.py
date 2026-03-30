"""
generator_review.py

Generate a batch of scenarios for coach review.

This gives you a practical Phase 1 testing loop:
- generate a batch across positions
- inspect the scenario family, focus, and wording
- review the prompts in one Markdown file
- tighten the generator based on what feels off
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from scenario_generator import SUPPORTED_POSITIONS, generate_scenario_record, normalize_position


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_MD_OUTPUT = BASE_DIR / "generator_review.md"
DEFAULT_JSON_OUTPUT = BASE_DIR / "generator_review.json"


def parse_positions(raw_positions: str) -> List[str]:
    positions = [normalize_position(item) for item in raw_positions.split(",") if item.strip()]
    if not positions:
        raise ValueError("At least one position is required.")
    return positions


def build_review_batch(positions: List[str], count_per_position: int) -> List[Dict[str, object]]:
    records: List[Dict[str, object]] = []

    for position in positions:
        for _ in range(count_per_position):
            records.append(generate_scenario_record(position=position))

    return records


def write_review_json(records: List[Dict[str, object]], output_path: Path) -> None:
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "scenario_count": len(records),
        "records": records,
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def write_review_markdown(records: List[Dict[str, object]], output_path: Path) -> None:
    lines = [
        "# Generator Review Packet",
        "",
        f"Generated at: {datetime.now().isoformat(timespec='seconds')}",
        "",
        "Use this pass to check:",
        "- does the football situation make sense?",
        "- does the wording sound like your coaching voice?",
        "- does the position focus fit the rep?",
        "- would a high school player understand exactly what you are asking?",
        "",
    ]

    for index, record in enumerate(records, start=1):
        scenario = record["scenario_data"]
        lines.extend([
            f"## {index}. {record['title']}",
            "",
            f"- Position: {record['position']}",
            f"- Family: {record['family']}",
            f"- Focus: {record['focus']}",
            f"- Down/Distance: {scenario['down']} / {scenario['distance']}",
            f"- Yards to goal: {scenario['yards_to_goal']}",
            f"- Quarter/Clock: {scenario['quarter']} / {scenario['clock']}",
            f"- Score diff: {scenario['score_diff']}",
            f"- Shell: {scenario['defensive_shell']}",
            f"- Pressure indicator: {scenario['pressure_indicator']}",
            "",
            record["description"],
            "",
            "Review notes:",
            "- realism:",
            "- wording:",
            "- coaching voice:",
            "- keep / revise:",
            "",
        ])

    output_path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a coach-review packet for scenario quality control."
    )
    parser.add_argument(
        "--positions",
        default="QB,WR,RB,OL,TEAM",
        help="Comma-separated list of positions. Default: QB,WR,RB,OL,TEAM",
    )
    parser.add_argument(
        "--count-per-position",
        type=int,
        default=5,
        help="Number of scenarios to generate for each position. Default: 5",
    )
    parser.add_argument(
        "--seed",
        type=int,
        help="Optional random seed for reproducible review packets.",
    )
    parser.add_argument(
        "--markdown-output",
        default=str(DEFAULT_MD_OUTPUT),
        help="Path to write the review packet markdown file.",
    )
    parser.add_argument(
        "--json-output",
        default=str(DEFAULT_JSON_OUTPUT),
        help="Path to write the review packet JSON file.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    positions = parse_positions(args.positions)

    if args.count_per_position <= 0:
        raise ValueError("--count-per-position must be greater than 0")

    if args.seed is not None:
        random.seed(args.seed)

    records = build_review_batch(positions, args.count_per_position)
    markdown_output = Path(args.markdown_output)
    json_output = Path(args.json_output)

    write_review_markdown(records, markdown_output)
    write_review_json(records, json_output)

    print(f"Generated {len(records)} scenarios across {len(positions)} positions.")
    print(f"Markdown review packet: {markdown_output}")
    print(f"JSON review packet:     {json_output}")


if __name__ == "__main__":
    main()
