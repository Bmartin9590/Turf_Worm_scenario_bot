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
        return f"{ordinal(down)} and goal at the opponent's {yards_to_goal}-yard line"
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


def format_hash_location(hash_location: str) -> str:
    if hash_location == "middle":
        return "middle of the field"
    return f"{hash_location} hash"


def with_article(value: str) -> str:
    if value[:1].lower() in {"a", "e", "i", "o", "u"}:
        return f"an {value}"
    return f"a {value}"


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
        "clock": random.choice(["9:24", "8:41", "7:18", "5:52", "4:03"]),
        "score_diff": random.choice([-7, -3, 0, 3, 7]),
        "timeouts": random.randint(0, 3),
        "hash": random.choice(["left", "middle", "right"]),
        "defensive_shell": random.choice(["single-high shell", "two-high shell", "quarters shell"]),
        "defensive_front": random.choice(["even front", "odd front", "mint front", "four-down front"]),
        "corner_leverage": random.choice([
            "corners off with outside leverage",
            "corners pressed outside",
            "corners soft at 6 yards",
            "boundary corner pressed and field corner off",
        ]),
        "pressure_indicator": random.choice([
            "the Rover apexed over #2",
            "both inside linebackers stacked at 4 yards",
            "the field safety creeping toward the line of scrimmage pre-snap",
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
        "clock": random.choice(["9:12", "6:44", "3:28", "1:51"]),
        "score_diff": random.choice([-10, -7, -4, 0, 3]),
        "timeouts": random.randint(0, 3),
        "hash": random.choice(["left", "middle", "right"]),
        "defensive_shell": random.choice(["single-high shell", "two-high shell", "quarters shell"]),
        "defensive_front": random.choice(["odd front", "even front", "mint front", "four-down front"]),
        "corner_leverage": random.choice([
            "corners off at the sticks",
            "corners soft with inside leverage",
            "corners bailing with outside leverage",
            "corners pressed outside",
        ]),
        "pressure_indicator": random.choice([
            "both linebackers mugged in the A-gaps",
            "a simulated pressure look from the field",
            "the nickel walked up over the slot",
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
        "defensive_shell": random.choice(["single-high shell", "quarters shell", "Cover 0", "two-high shell"]),
        "defensive_front": random.choice(["even front", "odd front", "mint front", "goal-line front"]),
        "corner_leverage": random.choice([
            "corners pressed outside",
            "corners pressed inside",
            "corners sitting low and square",
            "corners tight with no cushion",
        ]),
        "pressure_indicator": random.choice([
            "corners pressed on all wide receivers",
            "the boundary safety rolled down late",
            "the linebackers crowding the interior gaps",
            "extra second-level pressure to the field",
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
        "defensive_shell": random.choice(["Cover 0", "single-high shell", "quarters shell"]),
        "defensive_front": random.choice(["goal-line front", "odd front", "even front"]),
        "corner_leverage": random.choice([
            "corners pressed outside",
            "corners pressed with inside leverage",
            "corners tight with no cushion",
        ]),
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
        "defensive_shell": random.choice(["two-high shell", "quarters shell", "single-high shell"]),
        "defensive_front": random.choice(["odd front", "even front", "mint front", "four-down front"]),
        "corner_leverage": random.choice([
            "corners off at the sticks",
            "corners outside with depth",
            "corners pressed outside",
            "corners soft with outside leverage",
        ]),
        "pressure_indicator": random.choice([
            "corners playing outside leverage near the sticks",
            "the Rover widened over the slot",
            "both linebackers sugaring the A-gaps",
            "the safeties holding depth pre-snap",
        ]),
        "next_possession": (
            random.choice(["you get the ball after halftime", "the defense gets the ball after halftime"])
            if quarter == 2 else None
        ),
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
        if scenario["down"] == 1 and scenario["distance"] == 10 and scenario["yards_to_goal"] >= 70:
            return "qb_drive_starter"
        if is_pressure_look:
            return "qb_pressure_answer"
        if is_red_zone:
            return "qb_red_zone_decision"
        if is_late_game and score_diff > 0:
            return "qb_game_management"
        return "qb_best_call"

    if position == "WR":
        if is_two_minute_style:
            return "wr_sideline_or_sticks"
        if is_pressure_look:
            return "wr_hot_answer"
        if is_red_zone:
            return "wr_red_zone_spacing"
        if scenario["down"] == 3 and scenario["distance"] >= 5:
            return "wr_sticks_and_leverage"
        return "wr_leverage"

    if position == "RB":
        if is_two_minute_style:
            return "rb_clock_and_protection"
        if is_pressure_look:
            return "rb_protection"
        if is_red_zone:
            return "rb_run_or_release"
        return "rb_fit"

    if position == "OL":
        if is_two_minute_style:
            return "ol_pass_set_alert"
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

    if focus == "qb_drive_starter":
        return (
            "You are backed up a little here, so what feels like a good drive starter? "
            "What call gives you a clean first play without putting the offense behind the chains, and what in the defensive look points you there?"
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
    if focus == "wr_sideline_or_sticks":
        return (
            "With the clock like this, where do you need to win first: at the sticks or on the sideline? "
            "What should you see before the snap about the coverage so you can get open fast and help the quarterback stay on schedule?"
        )

    if focus == "wr_hot_answer":
        return (
            "If pressure comes, how do you become the quarterback's fast answer? "
            "What should you see before the snap about leverage or pressure, and where can you get your eyes and body fast so the ball can come out now?"
        )

    if focus == "wr_red_zone_spacing":
        return (
            "Down here the field gets tight fast, so where is the cleanest space to win? "
            "What do you need to do on this rep to give the quarterback a clean window and stay away from extra defenders?"
        )

    if focus == "wr_sticks_and_leverage":
        return (
            "Where are the sticks and how should that change the way you run this rep? "
            "Do you feel like this look asks you to win with leverage, settle in space, or be strong through contact at the marker?"
        )

    return (
        "What does this look tell you before the snap? "
        "Do you think it is man or zone, and how should that change your release, your eyes, and how you expect the rep to play out?"
    )


def build_rb_question(scenario: Dict, focus: str) -> str:
    """
    High school RB version:
    focus on protection, run value, and simple role clarity.
    """
    if focus == "rb_clock_and_protection":
        return (
            "With the clock moving, what is your first job on this snap? "
            "Do you need to think protection first, checkdown value, or run threat, and how does the situation change your answer?"
        )

    if focus == "rb_protection":
        return (
            "What pressure issue do you see here, and how could it affect your job? "
            "Is your biggest value on this snap in protection, as a run threat, or as an outlet for the quarterback? Explain why."
        )

    if focus == "rb_run_or_release":
        return (
            "Based on this look, do you think the offense has a better chance running the ball or throwing it? "
            "If this were inside run, outside run, or play-action, which one feels cleanest and what would your job have to be to make it work?"
        )

    return (
        "What do you notice about the box count and the second level here? "
        "If this is a run, where does it feel clean or dirty, and if it turns into pass protection, what changes for you?"
    )


def build_ol_question(scenario: Dict, focus: str) -> str:
    """
    High school OL version:
    focus on identifying the problem, communication, and whether the look favors run/pass.
    """
    if focus == "ol_pass_set_alert":
        return (
            "With this clock situation, what has to be clean up front if the offense is throwing it? "
            "Where could the problem show up, and what has to be communicated before the snap so the quarterback can trust the pocket?"
        )

    if focus == "ol_pressure_identification":
        return (
            "Where is the biggest pressure threat coming from in this front, and what has to be communicated up front? "
            "What is the offensive line's biggest job here before the ball is snapped?"
        )

    if focus == "ol_red_zone_box":
        return (
            "With the field shortened down here, what do you notice about the front and box picture? "
            "Do you feel like this look is better for the run game or tougher on the run game? Explain why."
        )

    return (
        "What is the first thing you identify in this front, and what does the offensive line need to get right? "
        "Does this front help the run game, help the pass game, or make one of them harder?"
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
    if position == "TEAM":
        return build_team_question(scenario, focus)

    return "What is the best answer to this look and why?"


def position_detail_line(scenario: Dict, position: str) -> str:
    position = normalize_position(position)

    if position == "QB":
        return (
            f"Ball on the {format_hash_location(scenario['hash'])}. "
            f"The defense is presenting {with_article(scenario['defensive_shell'])} look from {with_article(scenario['defensive_front'])} with "
            f"{scenario['corner_leverage']} and {scenario['pressure_indicator']}."
        )

    if position == "WR":
        return (
            f"Ball on the {format_hash_location(scenario['hash'])}. "
            f"The defense is presenting {with_article(scenario['defensive_shell'])} look from {with_article(scenario['defensive_front'])} with "
            f"{scenario['corner_leverage']} and {scenario['pressure_indicator']}. "
            f"As a receiver, think about leverage, where the help is, and how fast you can give the quarterback an answer."
        )

    if position == "RB":
        return (
            f"Ball on the {format_hash_location(scenario['hash'])}. "
            f"The defense is presenting {with_article(scenario['defensive_shell'])} look from {with_article(scenario['defensive_front'])} with "
            f"{scenario['corner_leverage']} and {scenario['pressure_indicator']}. "
            f"As the back, think about the box count, protection picture, and whether your value is bigger in the run or pass game."
        )

    if position == "OL":
        return (
            f"Ball on the {format_hash_location(scenario['hash'])}. "
            f"The defense is presenting {with_article(scenario['defensive_shell'])} look from {with_article(scenario['defensive_front'])} with "
            f"{scenario['corner_leverage']} and {scenario['pressure_indicator']}. "
            f"Up front, think about the front, the pressure picture, and what has to be communicated before the ball is snapped."
        )

    if position == "TEAM":
        return (
            f"Ball on the {format_hash_location(scenario['hash'])}. "
            f"The defense is presenting {with_article(scenario['defensive_shell'])} look from {with_article(scenario['defensive_front'])} with "
            f"{scenario['corner_leverage']} and {scenario['pressure_indicator']}. "
            f"Think about the situation from the offense's point of view and what gives the team the best answer here."
        )

    return (
        f"Ball on the {format_hash_location(scenario['hash'])}. "
        f"The defense is presenting {with_article(scenario['defensive_shell'])} look from {with_article(scenario['defensive_front'])} with "
        f"{scenario['corner_leverage']} and {scenario['pressure_indicator']}."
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
    if scenario.get("next_possession"):
        line2 += f" {scenario['next_possession'].capitalize()}."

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
    focus = infer_decision_focus(scenario, position)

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
        "focus": focus,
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
