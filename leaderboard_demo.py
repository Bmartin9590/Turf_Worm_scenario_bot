"""
leaderboard_demo.py

Bridge the scoring module to:
- stored player responses
- generated scenario IDs
- simple leaderboard output files

Primary flow:
- load generated scenarios from generated_scenarios.json
- load player responses from player_responses.json
- score and rank players
- write JSON and Markdown leaderboard outputs
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Tuple

from scenario_generator import generate_scenario_record
from scoring import ScoredResponse, build_weekly_leaderboard, create_scored_response, print_leaderboard


BASE_DIR = Path(__file__).resolve().parent
GENERATED_SCENARIOS_JSON = BASE_DIR / "generated_scenarios.json"
PLAYER_RESPONSES_JSON = BASE_DIR / "player_responses.json"
SCENARIO_CATALOG_JSON = BASE_DIR / "scenario_catalog.json"
LEADERBOARD_JSON = BASE_DIR / "leaderboard_output.json"
LEADERBOARD_MD = BASE_DIR / "leaderboard_output.md"


def load_records_payload(path: Path, label: str) -> List[Dict]:
    if not path.exists():
        raise FileNotFoundError(f"Missing {label} file: {path}")

    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        records = payload.get("records", [])
    elif isinstance(payload, list):
        records = payload
    else:
        raise ValueError(f"{label} must contain a list or {{'records': [...]}} payload")

    if not isinstance(records, list):
        raise ValueError(f"{label} records must be a list")

    return records


def save_records_payload(path: Path, records: List[Dict], generated_at: str | None = None) -> None:
    payload = {
        "generated_at": generated_at or datetime.now().isoformat(timespec="seconds"),
        "records": records,
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def seed_generated_scenarios_if_missing(output_path: Path) -> List[Dict]:
    if output_path.exists():
        return load_records_payload(output_path, "generated scenarios")

    seeded_specs = [
        {"seed": 11, "position": "QB"},
        {"seed": 22, "position": "QB"},
        {"seed": 33, "position": "WR"},
        {"seed": 44, "position": "RB"},
    ]

    records: List[Dict] = []
    previous_state = random.getstate()
    try:
        for spec in seeded_specs:
            random.seed(spec["seed"])
            records.append(generate_scenario_record(position=spec["position"]))
    finally:
        random.setstate(previous_state)

    save_records_payload(output_path, records)
    return records


def build_scenario_indexes(scenarios: List[Dict]) -> Tuple[Dict[str, Dict], Dict[str, List[Dict]]]:
    by_id: Dict[str, Dict] = {}
    by_title: Dict[str, List[Dict]] = {}

    for scenario in scenarios:
        scenario_id = str(scenario.get("scenario_id", "")).strip()
        title = str(scenario.get("title", "")).strip()
        if not scenario_id or not title:
            continue

        by_id[scenario_id] = scenario
        by_title.setdefault(title, []).append(scenario)

    if not by_id:
        raise ValueError("No usable generated scenarios found")

    return by_id, by_title


def write_scenario_catalog(scenarios: List[Dict], output_path: Path) -> None:
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "scenario_count": len(scenarios),
        "scenarios": scenarios,
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def seed_player_responses_if_missing(output_path: Path, scenarios: List[Dict]) -> List[Dict]:
    if output_path.exists():
        return load_records_payload(output_path, "player responses")

    if len(scenarios) < 4:
        raise ValueError("Need at least 4 generated scenarios to seed player responses")

    seeded_records = [
        {
            "player_name": "Jake",
            "position": "QB",
            "scenario_title": scenarios[0]["title"],
            "scenario_id": scenarios[0]["scenario_id"],
            "response_text": "I want the cleanest answer to the pressure picture and I need the ball out on time.",
            "diagnosis_score": 3,
            "decision_score": 3,
            "reasoning_score": 2,
            "situation_awareness_score": 2,
            "completed_at": "2026-03-24T07:10:00",
            "coach_notes": "Strong pre-snap recognition.",
        },
        {
            "player_name": "Jake",
            "position": "QB",
            "scenario_title": scenarios[1]["title"],
            "scenario_id": scenarios[1]["scenario_id"],
            "response_text": "Clock and field position matter here, so I want a call that protects us from a negative play.",
            "diagnosis_score": 3,
            "decision_score": 2,
            "reasoning_score": 2,
            "situation_awareness_score": 2,
            "completed_at": "2026-03-28T07:14:00",
            "coach_notes": "Good game-management answer.",
        },
        {
            "player_name": "Marcus",
            "position": "WR",
            "scenario_title": scenarios[2]["title"],
            "scenario_id": scenarios[2]["scenario_id"],
            "response_text": "I am thinking leverage first and how to become the fast answer if the quarterback gets pressure.",
            "diagnosis_score": 2,
            "decision_score": 3,
            "reasoning_score": 2,
            "situation_awareness_score": 2,
            "completed_at": "2026-03-27T07:22:00",
            "coach_notes": "Understood coverage help.",
        },
        {
            "player_name": "Eli",
            "position": "RB",
            "scenario_title": scenarios[3]["title"],
            "scenario_id": scenarios[3]["scenario_id"],
            "response_text": "My job starts with sorting out whether protection or run fit gives the offense the safest answer.",
            "diagnosis_score": 2,
            "decision_score": 3,
            "reasoning_score": 2,
            "situation_awareness_score": 1,
            "completed_at": "2026-03-24T07:30:00",
            "coach_notes": "Protection logic is solid.",
        },
        {
            "player_name": "Eli",
            "position": "RB",
            "scenario_title": scenarios[1]["title"],
            "scenario_id": scenarios[1]["scenario_id"],
            "response_text": "I still need urgency here, but I cannot ignore the pressure problem if we want the play to survive.",
            "diagnosis_score": 2,
            "decision_score": 2,
            "reasoning_score": 2,
            "situation_awareness_score": 2,
            "completed_at": "2026-03-28T07:35:00",
            "coach_notes": "Balanced answer.",
        },
    ]

    save_records_payload(output_path, seeded_records)
    return seeded_records


def refresh_demo_player_responses(output_path: Path, scenarios: List[Dict]) -> List[Dict]:
    if output_path.exists():
        output_path.unlink()
    return seed_player_responses_if_missing(output_path, scenarios)


def resolve_scenario(record: Dict, scenarios_by_id: Dict[str, Dict], scenarios_by_title: Dict[str, List[Dict]]) -> Dict:
    scenario_id = str(record.get("scenario_id") or "").strip()
    scenario_title = str(record.get("scenario_title") or "").strip()

    if scenario_id:
        scenario = scenarios_by_id.get(scenario_id)
        if not scenario:
            raise ValueError(f"Unknown scenario_id '{scenario_id}' in player responses")
        return scenario

    if scenario_title:
        matches = scenarios_by_title.get(scenario_title, [])
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise ValueError(
                f"Scenario title '{scenario_title}' is ambiguous in generated scenarios. Use scenario_id instead."
            )
        raise ValueError(f"Unknown scenario_title '{scenario_title}' in player responses")

    raise ValueError("Each player response needs either scenario_id or scenario_title")


def build_scored_responses(
    records: List[Dict],
    scenarios_by_id: Dict[str, Dict],
    scenarios_by_title: Dict[str, List[Dict]],
) -> List[ScoredResponse]:
    scored_responses: List[ScoredResponse] = []

    for index, record in enumerate(records, start=1):
        scenario = resolve_scenario(record, scenarios_by_id, scenarios_by_title)

        try:
            scored_response = create_scored_response(
                player_name=str(record["player_name"]).strip(),
                position=str(record["position"]).strip(),
                scenario_id=str(scenario["scenario_id"]).strip(),
                scenario_title=str(scenario["title"]).strip(),
                response_text=str(record["response_text"]).strip(),
                diagnosis_score=int(record["diagnosis_score"]),
                decision_score=int(record["decision_score"]),
                reasoning_score=int(record["reasoning_score"]),
                situation_awareness_score=int(record["situation_awareness_score"]),
                completed_at=(str(record.get("completed_at") or "").strip() or None),
                coach_notes=(str(record.get("coach_notes") or "").strip() or None),
            )
        except KeyError as exc:
            raise ValueError(f"Missing field {exc} in player response #{index}") from exc

        scored_responses.append(scored_response)

    return scored_responses


def write_leaderboard_json(
    leaderboard: List[Dict],
    responses: List[ScoredResponse],
    reference_day: date,
    output_path: Path,
) -> None:
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "reference_day": reference_day.isoformat(),
        "total_responses_loaded": len(responses),
        "leaderboard": leaderboard,
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def write_leaderboard_markdown(
    leaderboard: List[Dict],
    reference_day: date,
    output_path: Path,
) -> None:
    lines = [
        "# Weekly Leaderboard",
        "",
        f"Reference day: {reference_day.isoformat()}",
        "",
        "| Rank | Player | Pos | Completed | Avg Score | Streak | Weekly Score | XP |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]

    if leaderboard:
        for rank, row in enumerate(leaderboard, start=1):
            lines.append(
                f"| {rank} | {row['player_name']} | {row['position']} | "
                f"{row['scenarios_completed']} | {row['average_score']} | "
                f"{row['streak_days']} | {row['weekly_score']} | {row['total_weekly_xp']} |"
            )
    else:
        lines.append("| - | No data | - | - | - | - | - | - |")

    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Load generated scenarios, score stored player responses, and build a weekly leaderboard."
    )
    parser.add_argument(
        "--reference-day",
        default=date.today().isoformat(),
        help="ISO date used to calculate the active week and streaks (default: today).",
    )
    parser.add_argument(
        "--responses-file",
        default=str(PLAYER_RESPONSES_JSON),
        help="Path to the stored player responses JSON file.",
    )
    parser.add_argument(
        "--scenarios-file",
        default=str(GENERATED_SCENARIOS_JSON),
        help="Path to the generated scenarios JSON registry.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    reference_day = date.fromisoformat(args.reference_day)
    responses_path = Path(args.responses_file)
    scenarios_path = Path(args.scenarios_file)

    scenarios = seed_generated_scenarios_if_missing(scenarios_path)
    scenarios_by_id, scenarios_by_title = build_scenario_indexes(scenarios)
    write_scenario_catalog(scenarios, SCENARIO_CATALOG_JSON)

    records = seed_player_responses_if_missing(responses_path, scenarios)
    try:
        responses = build_scored_responses(records, scenarios_by_id, scenarios_by_title)
    except ValueError as exc:
        if responses_path == PLAYER_RESPONSES_JSON and "Unknown scenario_id" in str(exc):
            records = refresh_demo_player_responses(responses_path, scenarios)
            responses = build_scored_responses(records, scenarios_by_id, scenarios_by_title)
        else:
            raise

    leaderboard = build_weekly_leaderboard(responses, reference_day=reference_day)
    write_leaderboard_json(leaderboard, responses, reference_day, LEADERBOARD_JSON)
    write_leaderboard_markdown(leaderboard, reference_day, LEADERBOARD_MD)

    print_leaderboard(leaderboard)
    print("")
    print(f"Generated scenarios source:  {scenarios_path}")
    print(f"Player responses source:     {responses_path}")
    print(f"Scenario catalog written to: {SCENARIO_CATALOG_JSON}")
    print(f"Leaderboard JSON written to: {LEADERBOARD_JSON}")
    print(f"Leaderboard MD written to:   {LEADERBOARD_MD}")


if __name__ == "__main__":
    main()
