"""
scoring.py

This module handles the competition / leaderboard side of Turf Worm.

What this module does:
- defines a simple scoring rubric
- calculates total score for a single response
- calculates XP for a single response
- calculates streak bonuses
- builds a weekly leaderboard from response records
- provides a sample data structure you can reuse later in a database or CSV

Why this matters:
- you want competition
- you want players to care about the reps
- you want a fair scoring system that rewards both quality and consistency

V1 design philosophy:
- keep it simple
- make it easy for a coach to understand
- avoid "black box" scoring
"""


from dataclasses import dataclass, asdict
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional
from collections import defaultdict


# -------------------------------------------------------------------
# 1) Rubric definitions
# -------------------------------------------------------------------
# We are scoring each response out of 10 points.
#
# Categories:
# - diagnosis: Did the player identify what the defense/situation is?
# - decision: Did the player choose a smart football answer?
# - reasoning: Did they explain WHY in a logical way?
# - situation_awareness: Did they account for clock, score, field position, etc.?
#
# This is better than "right/wrong only" because football often has more
# than one acceptable answer.
#
RUBRIC_MAX = {
    "diagnosis": 3,
    "decision": 3,
    "reasoning": 2,
    "situation_awareness": 2,
}

TOTAL_RESPONSE_POINTS = sum(RUBRIC_MAX.values())  # should equal 10


# -------------------------------------------------------------------
# 2) Dataclass for a scored response
# -------------------------------------------------------------------
# This is the shape of one player's response to one scenario.
#
# You can store this later in:
# - JSON
# - CSV
# - SQLite
# - Postgres
#
# For now, it gives us a clean structure.
#
@dataclass
class ScoredResponse:
    """
    Represents one graded player response to one scenario.
    """

    player_name: str
    position: str
    scenario_id: str
    scenario_title: str
    response_text: str

    # Rubric category scores
    diagnosis_score: int
    decision_score: int
    reasoning_score: int
    situation_awareness_score: int

    # Timestamp for when the response was completed/graded
    completed_at: str  # ISO format string, example: "2026-03-28T10:15:00"

    # Optional notes from the coach
    coach_notes: Optional[str] = None

    def total_score(self) -> int:
        """
        Return total score out of 10.
        """
        return (
            self.diagnosis_score
            + self.decision_score
            + self.reasoning_score
            + self.situation_awareness_score
        )

    def to_dict(self) -> Dict:
        """
        Convert the dataclass into a normal dictionary.
        Useful for JSON export or debugging.
        """
        data = asdict(self)
        data["total_score"] = self.total_score()
        return data


# -------------------------------------------------------------------
# 3) Validation helpers
# -------------------------------------------------------------------
def validate_rubric_scores(
    diagnosis_score: int,
    decision_score: int,
    reasoning_score: int,
    situation_awareness_score: int,
) -> None:
    """
    Validate that each rubric score stays inside allowed bounds.

    Raises:
        ValueError if any score is out of range.
    """
    if not (0 <= diagnosis_score <= RUBRIC_MAX["diagnosis"]):
        raise ValueError("diagnosis_score is out of range")

    if not (0 <= decision_score <= RUBRIC_MAX["decision"]):
        raise ValueError("decision_score is out of range")

    if not (0 <= reasoning_score <= RUBRIC_MAX["reasoning"]):
        raise ValueError("reasoning_score is out of range")

    if not (0 <= situation_awareness_score <= RUBRIC_MAX["situation_awareness"]):
        raise ValueError("situation_awareness_score is out of range")


def create_scored_response(
    player_name: str,
    position: str,
    scenario_id: str,
    scenario_title: str,
    response_text: str,
    diagnosis_score: int,
    decision_score: int,
    reasoning_score: int,
    situation_awareness_score: int,
    completed_at: Optional[str] = None,
    coach_notes: Optional[str] = None,
) -> ScoredResponse:
    """
    Convenience function to safely create a ScoredResponse.

    This validates the scores first so bad data does not get in.
    """
    validate_rubric_scores(
        diagnosis_score=diagnosis_score,
        decision_score=decision_score,
        reasoning_score=reasoning_score,
        situation_awareness_score=situation_awareness_score,
    )

    if completed_at is None:
        completed_at = datetime.now().isoformat(timespec="seconds")

    return ScoredResponse(
        player_name=player_name,
        position=position,
        scenario_id=scenario_id,
        scenario_title=scenario_title,
        response_text=response_text,
        diagnosis_score=diagnosis_score,
        decision_score=decision_score,
        reasoning_score=reasoning_score,
        situation_awareness_score=situation_awareness_score,
        completed_at=completed_at,
        coach_notes=coach_notes,
    )


# -------------------------------------------------------------------
# 4) XP logic
# -------------------------------------------------------------------
# XP is separate from the response score.
#
# Why?
# Because you want long-term progression in addition to weekly scoring.
#
# Example:
# - Completing a rep should matter
# - Strong answers should matter more
# - Streaks should matter
#
def calculate_response_xp(response: ScoredResponse) -> int:
    """
    Calculate XP earned from one scored response.

    V1 XP rules:
    - Complete a response: +10 XP
    - Score 7-8: +5 bonus XP
    - Score 9-10: +10 bonus XP

    This rewards:
    - participation
    - quality
    """
    score = response.total_score()
    xp = 10  # base XP for completing the rep

    if 7 <= score <= 8:
        xp += 5
    elif score >= 9:
        xp += 10

    return xp


def streak_bonus_xp(streak_days: int) -> int:
    """
    Bonus XP for longer streaks.

    V1 example:
    - 3+ days = +5 XP
    - 5+ days = +10 XP
    - 10+ days = +20 XP
    """
    if streak_days >= 10:
        return 20
    if streak_days >= 5:
        return 10
    if streak_days >= 3:
        return 5
    return 0


# -------------------------------------------------------------------
# 5) Streak calculation
# -------------------------------------------------------------------
def parse_iso_date(dt_str: str) -> datetime:
    """
    Convert ISO date string to datetime object.
    """
    return datetime.fromisoformat(dt_str)


def get_unique_completion_dates(responses: List[ScoredResponse]) -> List[date]:
    """
    Return sorted unique completion dates from a list of responses.

    Example:
    If a player answered twice on the same day, it still counts as one day
    for streak purposes.
    """
    unique_dates = {parse_iso_date(r.completed_at).date() for r in responses}
    return sorted(unique_dates)


def calculate_current_streak(responses: List[ScoredResponse], today: Optional[date] = None) -> int:
    """
    Calculate the player's current streak in days.

    Rules:
    - 1 or more completed responses on a day counts as one "active day"
    - streak counts consecutive days backward from today
    - if they did not respond today, this function also checks yesterday
      to avoid making the streak feel too harsh depending on when you run it

    Example:
    If they completed scenarios on:
    Mar 26, Mar 27, Mar 28
    streak = 3
    """
    if not responses:
        return 0

    if today is None:
        today = date.today()

    completion_dates = set(get_unique_completion_dates(responses))

    # Allow streak to continue if player completed either today or yesterday.
    if today in completion_dates:
        current_day = today
    elif (today - timedelta(days=1)) in completion_dates:
        current_day = today - timedelta(days=1)
    else:
        return 0

    streak = 0
    while current_day in completion_dates:
        streak += 1
        current_day -= timedelta(days=1)

    return streak


# -------------------------------------------------------------------
# 6) Weekly leaderboard calculation
# -------------------------------------------------------------------
# We want a weekly leaderboard that rewards:
# - good answers
# - steady participation
# - streak consistency
#
# Suggested weekly formula:
# weekly_score = (average_response_score * 10) + participation_bonus + streak_bonus
#
# Explanation:
# - average_response_score is out of 10
# - multiply by 10 to put it on a 100-like scale
# - participation bonus rewards showing up
# - streak bonus rewards consistency
#
def get_week_start(any_day: date) -> date:
    """
    Return the Monday of the week for a given date.
    """
    return any_day - timedelta(days=any_day.weekday())


def filter_responses_for_week(
    responses: List[ScoredResponse],
    reference_day: Optional[date] = None,
) -> List[ScoredResponse]:
    """
    Filter responses to only include the current week.

    Week starts on Monday.
    """
    if reference_day is None:
        reference_day = date.today()

    week_start = get_week_start(reference_day)
    week_end = week_start + timedelta(days=7)

    weekly = []
    for response in responses:
        response_day = parse_iso_date(response.completed_at).date()
        if week_start <= response_day < week_end:
            weekly.append(response)

    return weekly


def calculate_participation_bonus(num_responses: int) -> int:
    """
    Participation bonus for the week.

    V1 rule:
    - +2 points per completed scenario
    - capped at +10 per week
    """
    return min(num_responses * 2, 10)


def build_weekly_leaderboard(
    responses: List[ScoredResponse],
    reference_day: Optional[date] = None,
) -> List[Dict]:
    """
    Build a weekly leaderboard grouped by player.

    Output fields:
    - player_name
    - position
    - scenarios_completed
    - average_score
    - participation_bonus
    - streak_days
    - streak_bonus
    - weekly_score
    - total_weekly_xp

    The result is sorted from highest weekly_score to lowest.
    """
    if reference_day is None:
        reference_day = date.today()

    weekly_responses = filter_responses_for_week(responses, reference_day=reference_day)

    # Group by player name
    grouped = defaultdict(list)
    for response in weekly_responses:
        grouped[response.player_name].append(response)

    leaderboard = []

    for player_name, player_weekly_responses in grouped.items():
        scenarios_completed = len(player_weekly_responses)
        total_score_points = sum(r.total_score() for r in player_weekly_responses)
        average_score = total_score_points / scenarios_completed

        participation_bonus = calculate_participation_bonus(scenarios_completed)

        # To calculate streak, we use ALL responses for this player, not just this week
        all_player_responses = [r for r in responses if r.player_name == player_name]
        streak_days = calculate_current_streak(all_player_responses, today=reference_day)
        streak_bonus = min(streak_days, 10)  # simple V1 leaderboard streak bonus cap

        # Weekly score formula
        weekly_score = round((average_score * 10) + participation_bonus + streak_bonus, 2)

        total_weekly_xp = sum(calculate_response_xp(r) for r in player_weekly_responses)
        total_weekly_xp += streak_bonus_xp(streak_days)

        # Use the first response to capture position for display
        position = player_weekly_responses[0].position

        leaderboard.append({
            "player_name": player_name,
            "position": position,
            "scenarios_completed": scenarios_completed,
            "average_score": round(average_score, 2),  # still on 10-point scale
            "participation_bonus": participation_bonus,
            "streak_days": streak_days,
            "streak_bonus": streak_bonus,
            "weekly_score": weekly_score,
            "total_weekly_xp": total_weekly_xp,
        })

    # Sort highest to lowest weekly score, then by total XP
    leaderboard.sort(
        key=lambda row: (row["weekly_score"], row["total_weekly_xp"]),
        reverse=True
    )

    return leaderboard


# -------------------------------------------------------------------
# 7) Sample data
# -------------------------------------------------------------------
# This gives you example scored responses so you can test the leaderboard
# right away without needing a database yet.
#
def sample_scored_responses() -> List[ScoredResponse]:
    """
    Return example response data for testing.
    """
    return [
        create_scored_response(
            player_name="Jake",
            position="QB",
            scenario_id="2026-03-24-qb-001",
            scenario_title="Football IQ Scenario - Red Zone (QB)",
            response_text="They are bringing pressure and I like quick game or a smart one-on-one based on leverage.",
            diagnosis_score=3,
            decision_score=3,
            reasoning_score=2,
            situation_awareness_score=2,
            completed_at="2026-03-24T07:10:00",
        ),
        create_scored_response(
            player_name="Jake",
            position="QB",
            scenario_id="2026-03-26-qb-002",
            scenario_title="Football IQ Scenario - 3rd and Long (QB)",
            response_text="I would not force the ball. I want to identify where pressure is coming from and answer it.",
            diagnosis_score=3,
            decision_score=2,
            reasoning_score=2,
            situation_awareness_score=2,
            completed_at="2026-03-26T07:12:00",
        ),
        create_scored_response(
            player_name="Jake",
            position="QB",
            scenario_id="2026-03-28-qb-003",
            scenario_title="Football IQ Scenario - Two-Minute Drill (QB)",
            response_text="Clock matters here. I need a call that can stop the clock or create chunk yardage without taking a sack.",
            diagnosis_score=2,
            decision_score=3,
            reasoning_score=2,
            situation_awareness_score=2,
            completed_at="2026-03-28T07:14:00",
        ),
        create_scored_response(
            player_name="Marcus",
            position="WR",
            scenario_id="2026-03-25-wr-001",
            scenario_title="Football IQ Scenario - Open Field (WR)",
            response_text="Looks like man. I need to be ready for the ball quickly if pressure comes.",
            diagnosis_score=2,
            decision_score=2,
            reasoning_score=1,
            situation_awareness_score=1,
            completed_at="2026-03-25T07:20:00",
        ),
        create_scored_response(
            player_name="Marcus",
            position="WR",
            scenario_id="2026-03-27-wr-002",
            scenario_title="Football IQ Scenario - Red Zone (WR)",
            response_text="Field is tighter, so I need to help create space and be ready for the quick throw.",
            diagnosis_score=2,
            decision_score=3,
            reasoning_score=2,
            situation_awareness_score=2,
            completed_at="2026-03-27T07:22:00",
        ),
        create_scored_response(
            player_name="Eli",
            position="RB",
            scenario_id="2026-03-24-rb-001",
            scenario_title="Football IQ Scenario - Pressure Look (RB)",
            response_text="My biggest value might be helping in protection first before I think about releasing.",
            diagnosis_score=2,
            decision_score=3,
            reasoning_score=2,
            situation_awareness_score=1,
            completed_at="2026-03-24T07:30:00",
        ),
        create_scored_response(
            player_name="Eli",
            position="RB",
            scenario_id="2026-03-28-rb-002",
            scenario_title="Football IQ Scenario - Open Field (RB)",
            response_text="I need to understand the box and whether the offense has numbers for the run.",
            diagnosis_score=2,
            decision_score=2,
            reasoning_score=2,
            situation_awareness_score=2,
            completed_at="2026-03-28T07:35:00",
        ),
    ]


# -------------------------------------------------------------------
# 8) Utility to print leaderboard nicely
# -------------------------------------------------------------------
def print_leaderboard(leaderboard: List[Dict]) -> None:
    """
    Print the leaderboard in a readable console format.
    """
    if not leaderboard:
        print("No leaderboard data available.")
        return

    print("\nWEEKLY LEADERBOARD\n")
    for idx, row in enumerate(leaderboard, start=1):
        print(
            f"{idx}. {row['player_name']} ({row['position']}) | "
            f"Avg: {row['average_score']}/10 | "
            f"Completed: {row['scenarios_completed']} | "
            f"Streak: {row['streak_days']} | "
            f"Weekly Score: {row['weekly_score']} | "
            f"XP: {row['total_weekly_xp']}"
        )


# -------------------------------------------------------------------
# 9) Example usage
# -------------------------------------------------------------------
if __name__ == "__main__":
    # Example: use sample data and build a leaderboard for a specific date
    # so your output is predictable while testing.
    #
    # Change this date if you want to simulate a different week.
    test_reference_day = date(2026, 3, 28)

    responses = sample_scored_responses()

    # Print raw sample records if you want to see the data structure
    print("SAMPLE RESPONSE RECORDS\n")
    for response in responses:
        print(response.to_dict())

    # Build and print leaderboard
    leaderboard = build_weekly_leaderboard(
        responses=responses,
        reference_day=test_reference_day,
    )
    print_leaderboard(leaderboard)