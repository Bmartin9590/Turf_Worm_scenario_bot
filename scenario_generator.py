"""Generate realistic, coach-quality football scenarios programmatically"""

"""
scenario_generator.py

Smart football scenario generator with position-specific language.

This module:
- builds football-valid scenarios
- avoids impossible situations
- formats prompts differently for QB, WR, RB, and OL
- asks smarter questions based on the game situation

Internal field model:
- yards_to_goal = yards remaining to score
- 99 = own 1-yard line
- 75 = own 25-yard line
- 50 = midfield
- 38 = opponent's 38-yard line
- 5  = opponent's 5-yard line
"""

import random
import re
from datetime import datetime
from typing import Dict, List, Tuple


# --------------------------------------------------
# Generic helpers
# --------------------------------------------------
def ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}[n]


def quarter_text(quarter: int) -> str:
    return {
        1: "1st quarter",
        2: "2nd quarter",
        3: "3rd quarter",
        4: "4th quarter",
    }[quarter]


def score_text(score_diff: int) -> str:
    if score_diff == 0:
        return "game tied"
    if score_diff > 0:
        return f"leading by {score_diff}"
    return f"trailing by {abs(score_diff)}"


def weighted_choice(options: List[Tuple[str, int]]) -> str:
    values = [item[0] for item in options]
    weights = [item[1] for item in options]
    return random.choices(values, weights=weights, k=1)[0]


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "scenario"


def clamp_distance_to_goal(distance: int, yards_to_goal: int) -> int:
    return min(distance, yards_to_goal)


def is_goal_to_go(distance: int, yards_to_goal: int) -> bool:
    return distance >= yards_to_goal


def parse_clock_to_seconds(clock_str: str) -> int:
    """
    Convert MM:SS string to total seconds.
    Example: '1:48' -> 108
    """
    minutes, seconds = clock_str.split(":")
    return int(minutes) * 60 + int(seconds)


# --------------------------------------------------
# Field formatting
# --------------------------------------------------
def format_field_position(yards_to_goal: int) -> str:
    if yards_to_goal == 50:
        return "at midfield"

    if yards_to_goal > 50:
        own_yardline = 100 - yards_to_goal
        return f"on your own {own_yardline}-yard line"

    return f"on the opponent's {yards_to_goal}-yard line"


def format_down_distance(down: int, distance: int, yards_to_goal: int) -> str:
    if is_goal_to_go(distance, yards_to_goal):
        return f"{ordinal(down)} and goal from the {yards_to_goal}"
    return f"{ordinal(down)} and {distance} {format_field_position(yards_to_goal)}"


def infer_field_zone(yards_to_goal: int) -> str:
    """
    Categorize field position for smarter question building.
    """
    if yards_to_goal <= 10:
        return "goal_to_go_area"
    if yards_to_goal <= 20:
        return "red_zone"
    if yards_to_goal <= 35:
        return "fringe_red_zone"
    if yards_to_goal <= 50:
        return "plus_territory"
    if yards_to_goal <= 75:
        return "open_field"
    return "backed_up"


# --------------------------------------------------
# Scenario family selection
# --------------------------------------------------
def choose_family() -> str:
    return weighted_choice([
        ("open_field", 30),
        ("third_and_long", 20),
        ("red_zone", 18),
        ("goal_to_go", 17),
        ("two_minute", 15),
    ])


# --------------------------------------------------
# Family-specific generators
# --------------------------------------------------
def generate_open_field() -> Dict:
    down = random.choices([1, 2, 3], weights=[45, 30, 25])[0]
    yards_to_goal = random.randint(21, 75)

    if down == 1:
        distance = 10
    elif down == 2:
        distance = random.randint(3, 10)
    else:
        distance = random.randint(4, 12)

    return {
        "family": "open_field",
        "down": down,
        "distance": clamp_distance_to_goal(distance, yards_to_goal),
        "yards_to_goal": yards_to_goal,
        "quarter": random.choice([1, 2, 3, 4]),
        "clock": random.choice(["11:24", "9:41", "7:18", "5:52", "4:03"]),
        "score_diff": random.choice([-7, -3, 0, 3, 7]),
        "timeouts": random.randint(0, 3),
        "hash": random.choice(["left", "middle", "right"]),
        "defensive_shell": random.choice(["Cover 3", "two-high shell", "Cover 1"]),
        "pressure_indicator": random.choice([
            "the Rover apexed over #2",
            "stacked linebackers in the box",
            "the field safety cheated down pre-snap",
            "the boundary corner pressed over #1",
        ]),
    }


def generate_third_and_long() -> Dict:
    yards_to_goal = random.randint(18, 65)
    distance = random.randint(7, min(15, yards_to_goal))

    return {
        "family": "third_and_long",
        "down": 3,
        "distance": distance,
        "yards_to_goal": yards_to_goal,
        "quarter": random.choice([1, 2, 3, 4]),
        "clock": random.choice(["10:12", "6:44", "3:28", "1:51"]),
        "score_diff": random.choice([-10, -7, -4, 0, 3]),
        "timeouts": random.randint(0, 3),
        "hash": random.choice(["left", "middle", "right"]),
        "defensive_shell": random.choice(["Tampa 2", "Cover 3", "2-man", "two-high shell"]),
        "pressure_indicator": random.choice([
            "both linebackers mugged in the A-gaps",
            "a simulated pressure look from the field",
            "a dime package with soft corners",
            "the Rover threatening pressure off the edge",
        ]),
    }


def generate_red_zone() -> Dict:
    down = random.choices([1, 2, 3], weights=[35, 35, 30])[0]
    yards_to_goal = random.randint(6, 20)

    if down == 1:
        raw_distance = 10
    elif down == 2:
        raw_distance = random.randint(2, 8)
    else:
        raw_distance = random.randint(3, 10)

    distance = clamp_distance_to_goal(raw_distance, yards_to_goal)

    return {
        "family": "red_zone",
        "down": down,
        "distance": distance,
        "yards_to_goal": yards_to_goal,
        "quarter": random.choice([1, 2, 3, 4]),
        "clock": random.choice(["8:13", "4:57", "2:06", "0:48"]),
        "score_diff": random.choice([-7, -4, 0, 3, 7]),
        "timeouts": random.randint(0, 3),
        "hash": random.choice(["left", "middle", "right"]),
        "defensive_shell": random.choice(["Cover 1", "quarters", "Cover 0", "two-high shell"]),
        "pressure_indicator": random.choice([
            "corners pressed on all wide receivers",
            "the boundary safety rolled down late",
            "the linebackers crowding the interior gaps",
            "an overloaded look to the field",
        ]),
    }


def generate_goal_to_go() -> Dict:
    down = random.choices([1, 2, 3], weights=[40, 35, 25])[0]
    yards_to_goal = random.randint(1, 10)
    distance = random.randint(1, yards_to_goal)

    return {
        "family": "goal_to_go",
        "down": down,
        "distance": distance,
        "yards_to_goal": yards_to_goal,
        "quarter": random.choice([1, 2, 3, 4]),
        "clock": random.choice(["9:14", "5:11", "1:22", "0:36"]),
        "score_diff": random.choice([-4, -3, 0, 3, 7]),
        "timeouts": random.randint(0, 3),
        "hash": random.choice(["left", "middle", "right"]),
        "defensive_shell": random.choice(["Cover 0", "Cover 1", "quarters"]),
        "pressure_indicator": random.choice([
            "corners pressed with no cushion",
            "both backers mugged in the A-gaps",
            "the boundary safety rolled down into the fit",
            "a heavy six-man box with tight leverage outside",
        ]),
    }


def generate_two_minute() -> Dict:
    quarter = random.choice([2, 4])
    down = random.choices([1, 2, 3], weights=[30, 35, 35])[0]
    yards_to_goal = random.randint(12, 60)

    if down == 1:
        raw_distance = 10
    elif down == 2:
        raw_distance = random.randint(4, 10)
    else:
        raw_distance = random.randint(4, 12)

    distance = clamp_distance_to_goal(raw_distance, yards_to_goal)

    return {
        "family": "two_minute",
        "down": down,
        "distance": distance,
        "yards_to_goal": yards_to_goal,
        "quarter": quarter,
        "clock": random.choice(["1:48", "1:21", "0:59", "0:37", "0:24"]),
        "score_diff": random.choice([-8, -7, -4, -3, 0]),
        "timeouts": random.randint(0, 2),
        "hash": random.choice(["left", "middle", "right"]),
        "defensive_shell": random.choice(["two-high shell", "Cover 2", "quarters", "Cover 3"]),
        "pressure_indicator": random.choice([
            "corners playing outside leverage near the sticks",
            "the Rover widened over the slot",
            "both linebackers sugaring the A-gaps",
            "the safeties holding depth pre-snap",
        ]),
    }


# --------------------------------------------------
# Validation
# --------------------------------------------------
def validate_scenario(scenario: Dict) -> bool:
    down = scenario["down"]
    distance = scenario["distance"]
    yards_to_goal = scenario["yards_to_goal"]
    quarter = scenario["quarter"]
    timeouts = scenario["timeouts"]
    family = scenario["family"]

    if down not in [1, 2, 3, 4]:
        return False

    if not (1 <= yards_to_goal <= 99):
        return False

    if not (1 <= distance <= 20):
        return False

    if quarter not in [1, 2, 3, 4]:
        return False

    if not (0 <= timeouts <= 3):
        return False

    if family == "goal_to_go" and yards_to_goal > 10:
        return False

    if family == "two_minute" and quarter not in [2, 4]:
        return False

    if family == "third_and_long":
        if down != 3:
            return False
        if distance < 7:
            return False

    if family == "goal_to_go" and distance > yards_to_goal:
        return False

    return True


# --------------------------------------------------
# Scenario builder
# --------------------------------------------------
def build_scenario() -> Dict:
    for _ in range(25):
        family = choose_family()

        if family == "open_field":
            scenario = generate_open_field()
        elif family == "third_and_long":
            scenario = generate_third_and_long()
        elif family == "red_zone":
            scenario = generate_red_zone()
        elif family == "goal_to_go":
            scenario = generate_goal_to_go()
        elif family == "two_minute":
            scenario = generate_two_minute()
        else:
            continue

        if validate_scenario(scenario):
            return scenario

    raise ValueError("Could not generate a valid football scenario after multiple attempts.")


# --------------------------------------------------
# Position-specific language
# --------------------------------------------------
SUPPORTED_POSITIONS = {"QB", "WR", "RB", "OL", "TEAM"}


def normalize_position(position: str) -> str:
    value = (position or "QB").strip().upper()
    if value not in SUPPORTED_POSITIONS:
        raise ValueError(
            f"Unsupported position '{position}'. Use one of: {', '.join(sorted(SUPPORTED_POSITIONS))}"
        )
    return value


def infer_decision_focus(scenario: Dict, position: str) -> str:
    """
    Decide what kind of football question to ask based on the situation.
    """
    position = normalize_position(position)
    zone = infer_field_zone(scenario["yards_to_goal"])
    seconds_left = parse_clock_to_seconds(scenario["clock"])
    quarter = scenario["quarter"]
    score_diff = scenario["score_diff"]
    shell = scenario["defensive_shell"].lower()
    pressure = scenario["pressure_indicator"].lower()

    is_pressure_look = (
        "cover 0" in shell
        or "pressure" in pressure
        or "mugged" in pressure
        or "sugaring" in pressure
        or "threatening" in pressure
        or "overloaded" in pressure
    )

    is_late_game = quarter == 4 and seconds_left <= 180
    is_two_minute_style = quarter in [2, 4] and seconds_left <= 120
    is_red_zone = zone in ["goal_to_go_area", "red_zone"]

    if position == "QB":
        if is_red_zone and is_pressure_look:
            return "qb_red_zone_pressure_decision"
        if is_two_minute_style:
            return "qb_clock_and_call"
        if is_pressure_look:
            return "qb_pressure_answer"
        if is_red_zone:
            return "qb_red_zone_decision"
        if is_late_game and score_diff > 0:
            return "qb_game_management"
        return "qb_best_call"

    if position == "WR":
        if is_pressure_look:
            return "wr_hot_answer"
        if is_red_zone:
            return "wr_red_zone_spacing"
        return "wr_leverage"

    if position == "RB":
        if is_pressure_look:
            return "rb_protection"
        if is_red_zone:
            return "rb_run_or_release"
        return "rb_fit"

    if position == "OL":
        if is_pressure_look:
            return "ol_pressure_identification"
        if is_red_zone:
            return "ol_red_zone_box"
        return "ol_front_and_fit"

    if position == "TEAM":
        if is_red_zone and is_pressure_look:
            return "team_red_zone_pressure"
        if is_two_minute_style:
            return "team_clock_and_call"
        if is_pressure_look:
            return "team_pressure_answer"
        if is_red_zone:
            return "team_red_zone_decision"
        if is_late_game and score_diff > 0:
            return "team_game_management"
        return "team_best_call"

    return "generic"


def build_qb_question(scenario: Dict, focus: str) -> str:
    if focus == "qb_red_zone_pressure_decision":
        return (
            "Given the pressure look and field position, what kind of play do you like here and why? "
            "Do you feel better about running the ball, throwing it quickly, or taking a shot if you trust the matchup? "
            "Explain how the defense and game situation affect your decision."
        )

    if focus == "qb_clock_and_call":
        return (
            "What is the best type of call here based on the clock, score, and defensive look? "
            "Can you afford to run the ball, or does the situation push you toward a pass? "
            "Explain how you are balancing aggressiveness with clock awareness."
        )

    if focus == "qb_pressure_answer":
        return (
            "What does this defensive look tell you before the snap, and what is the safest way to attack it? "
            "Would you rather answer this with the run game, quick game, protection adjustment, or an aggressive throw? "
            "Explain why."
        )

    if focus == "qb_red_zone_decision":
        return (
            "What type of call gives you the best chance to score here without forcing the ball? "
            "What does the field spacing and defensive structure tell you about whether you should prefer run or pass?"
        )

    if focus == "qb_game_management":
        return (
            "Because of the score and game situation, what kind of decision-making should show up here? "
            "Do you want a conservative call, a calculated shot, or something that protects the possession while still creating scoring value? Explain why."
        )

    return (
        "Based on the defensive look, field position, and game situation, what do you think is the best call here and why? "
        "Explain whether you prefer run or pass, what the defense is giving you, and how the clock and score affect your decision."
    )


def build_wr_question(scenario: Dict, focus: str) -> str:
    """
    High school WR version:
    keep it simpler and more practical than clinic-style route language.
    """
    if focus == "wr_hot_answer":
        return (
            "If pressure comes, how can you help the quarterback right now? "
            "What should you recognize before the snap, and where do you think the ball could come out quickly?"
        )

    if focus == "wr_red_zone_spacing":
        return (
            "Because the field is tighter here, where is the best space for the offense to attack? "
            "What do you think your job is on this snap to help create a clean throwing window?"
        )

    return (
        "What does this defensive look tell you before the snap? "
        "Do you think this is more likely man or zone, and how should that affect the way you play this rep?"
    )


def build_rb_question(scenario: Dict, focus: str) -> str:
    """
    High school RB version:
    focus on protection, run value, and simple role clarity.
    """
    if focus == "rb_protection":
        return (
            "What pressure issue do you see here, and how could it affect your job? "
            "Do you think your biggest value on this snap is in protection, as a run threat, or as an outlet in the pass game? Explain why."
        )

    if focus == "rb_run_or_release":
        return (
            "Based on this look, do you think the offense has a better chance running the ball or throwing it? "
            "What would your job need to be to help the play succeed?"
        )

    return (
        "What do you notice about the box and second-level defenders here? "
        "How does that affect what you think your responsibility should be on this snap?"
    )


def build_ol_question(scenario: Dict, focus: str) -> str:
    """
    High school OL version:
    focus on identifying the problem, communication, and whether the look favors run/pass.
    """
    if focus == "ol_pressure_identification":
        return (
            "Where is the biggest pressure threat coming from, and what has to be communicated up front? "
            "What is the offensive line's biggest job here before the ball is snapped?"
        )

    if focus == "ol_red_zone_box":
        return (
            "With the field shortened down here, what do you notice about the front and box picture? "
            "Do you feel like this look is better for the run game or tougher on the run game? Explain why."
        )

    return (
        "What is the first thing you identify in this front, and what does the offensive line need to handle well here? "
        "Do you think this look is friendlier to the run or the pass?"
    )

def build_team_question(scenario: Dict, focus: str) -> str:
    """
    Generic team-wide version:
    good for mixed position groups or whole-team football IQ reps.
    """
    if focus == "team_red_zone_pressure":
        return (
            "Given the pressure look and field position, what kind of offensive answer makes the most sense here? "
            "Would you rather run it, throw it quickly, or take advantage of a one-on-one matchup? "
            "Explain why this is the best team decision."
        )

    if focus == "team_clock_and_call":
        return (
            "How do the clock, score, and defensive look affect what the offense should call here? "
            "Can you afford to run the ball, or does the situation favor a pass? "
            "Explain the smartest overall decision."
        )

    if focus == "team_pressure_answer":
        return (
            "What is the defense trying to do here, and what is the safest or smartest way for the offense to answer it? "
            "Explain whether this situation is better attacked with the run game, quick game, protection adjustment, or an aggressive throw."
        )

    if focus == "team_red_zone_decision":
        return (
            "With the field shortened here, what kind of offensive call gives the best chance to score without forcing a mistake? "
            "Explain what the defense is giving you and how you would try to exploit it."
        )

    if focus == "team_game_management":
        return (
            "Because of the score and game situation, what kind of overall decision-making should the offense show here? "
            "Should the offense be aggressive, conservative, or somewhere in between? Explain why."
        )

    return (
        "Based on the defensive look, field position, and game situation, what do you think is the best overall call here and why? "
        "Explain whether this feels more like a run situation or a pass situation, and what the defense is giving you."
    )

def smart_question_text(scenario: Dict, position: str) -> str:
    position = normalize_position(position)
    focus = infer_decision_focus(scenario, position)

    if position == "QB":
        return build_qb_question(scenario, focus)
    if position == "WR":
        return build_wr_question(scenario, focus)
    if position == "RB":
        return build_rb_question(scenario, focus)
    if position == "OL":
        return build_ol_question(scenario, focus)

    return "What is the best answer to this look and why?"


def position_detail_line(scenario: Dict, position: str) -> str:
    position = normalize_position(position)

    if position == "QB":
        return (
            f"Ball on the {scenario['hash']} hash. "
            f"The defense is showing {scenario['defensive_shell']} with {scenario['pressure_indicator']}."
        )

    if position == "WR":
        return (
            f"Ball on the {scenario['hash']} hash. "
            f"The defense is showing {scenario['defensive_shell']} with {scenario['pressure_indicator']}. "
            f"As a receiver, think about space, coverage structure, and how you can help the quarterback."
        )

    if position == "RB":
        return (
            f"Ball on the {scenario['hash']} hash. "
            f"The defense is showing {scenario['defensive_shell']} with {scenario['pressure_indicator']}. "
            f"As the back, think about the box picture, protection, and whether your value is bigger in the run or pass game."
        )

    if position == "OL":
        return (
            f"Ball on the {scenario['hash']} hash. "
            f"The defense is showing {scenario['defensive_shell']} with {scenario['pressure_indicator']}. "
            f"Up front, think about the front structure, pressure threats, and communication."
        )

    if position == "TEAM":
        return (
            f"Ball on the {scenario['hash']} hash. "
            f"The defense is showing {scenario['defensive_shell']} with {scenario['pressure_indicator']}. "
            f"Think about the situation from the offense's point of view and what gives the team the best answer here."
        )

    return (
        f"Ball on the {scenario['hash']} hash. "
        f"The defense is showing {scenario['defensive_shell']} with {scenario['pressure_indicator']}."
    )


def format_prompt(scenario: Dict, position: str = "QB") -> str:
    position = normalize_position(position)

    line1 = format_down_distance(
        scenario["down"],
        scenario["distance"],
        scenario["yards_to_goal"],
    )

    line2 = (
        f"{scenario['clock']} left in the {quarter_text(scenario['quarter'])}, "
        f"{score_text(scenario['score_diff'])}, with {scenario['timeouts']} timeout"
        f"{'' if scenario['timeouts'] == 1 else 's'} remaining."
    )

    line3 = position_detail_line(scenario, position)
    line4 = smart_question_text(scenario, position)

    return f"{line1}.\n{line2}\n{line3}\n\n{line4}"


def build_scenario_id(position: str, family: str, created_at: str) -> str:
    timestamp = datetime.fromisoformat(created_at).strftime("%Y%m%d%H%M%S")
    return f"{timestamp}-{position.lower()}-{slugify(family)}"


def generate_scenario_record(
    position: str = "QB",
    scenario_type: str = "QUESTION",
) -> Dict[str, object]:
    position = normalize_position(position)
    scenario = build_scenario()
    created_at = datetime.now().isoformat(timespec="seconds")

    family_titles = {
        "open_field": "Football IQ Scenario - Open Field",
        "third_and_long": "Football IQ Scenario - 3rd and Long",
        "red_zone": "Football IQ Scenario - Red Zone",
        "goal_to_go": "Football IQ Scenario - Goal to Go",
        "two_minute": "Football IQ Scenario - Two-Minute Drill",
    }
    title = f"{family_titles.get(scenario['family'], 'Football IQ Scenario')} ({position})"
    description = format_prompt(scenario, position)

    return {
        "scenario_id": build_scenario_id(position, scenario["family"], created_at),
        "created_at": created_at,
        "position": position,
        "type": scenario_type,
        "family": scenario["family"],
        "title": title,
        "description": description,
        "scenario_data": scenario,
    }


def generate_scenario_post(position: str = "QB") -> Dict[str, str]:
    scenario_record = generate_scenario_record(position=position)
    return {
        "scenario_id": str(scenario_record["scenario_id"]),
        "title": str(scenario_record["title"]),
        "description": str(scenario_record["description"]),
    }

if __name__ == "__main__":
    for pos in ["QB", "WR", "RB", "OL", "TEAM"]:
        print("=" * 70)
        print(f"POSITION: {pos}")
        generated = generate_scenario_post(pos)
        print(generated["title"])
        print()
        print(generated["description"])
        print()
