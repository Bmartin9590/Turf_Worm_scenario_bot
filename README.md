# Turf Worm Scenario Bot

Tools for generating football IQ scenarios, posting them to Google Classroom, and scoring player responses into a weekly leaderboard.

## Files

- `scenario_generator.py`: builds position-specific football scenarios and stable scenario IDs
- `turfWorm.py`: posts generated or CSV-based scenarios to Google Classroom
- `scoring.py`: grades responses and builds weekly leaderboard data
- `leaderboard_demo.py`: connects stored responses to generated scenarios and writes leaderboard output files

## Quick Start

Install dependencies:

```bash
pip install -r requirements.txt
```

Generate leaderboard demo output:

```bash
python3 leaderboard_demo.py
```

Post a generated scenario to Google Classroom:

```bash
python3 turfWorm.py --course-id YOUR_COURSE_ID --use-generated-scenario --position QB
```

Sensitive local auth files such as `.env`, `credentials.json`, and `token.json` are excluded via `.gitignore`.
