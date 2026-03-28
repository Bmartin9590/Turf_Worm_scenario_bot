import argparse
import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google.auth.external_account_authorized_user import Credentials as ExternalCredentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from scenario_generator import generate_scenario_record

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
TOKEN_FILE = BASE_DIR / "token.json"
CREDENTIALS_FILE = BASE_DIR / "credentials.json"

DEFAULT_COURSE_ID = os.getenv("DEFAULT_COURSE_ID", "").strip()
DEFAULT_TOPIC_ID = os.getenv("DEFAULT_TOPIC_ID", "").strip()
POST_STATE = os.getenv("POST_STATE", "PUBLISHED").strip().upper()
SCENARIOS_CSV = os.getenv("SCENARIOS_CSV", "scenarios.csv").strip()
GENERATED_SCENARIOS_FILE = BASE_DIR / "generated_scenarios.json"

SCOPES = [
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.coursework.students",
    "https://www.googleapis.com/auth/classroom.courseworkmaterials",
]


def get_credentials() -> Union[Credentials, ExternalCredentials]:
    creds: Optional[Union[Credentials, ExternalCredentials]] = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    elif not creds or not creds.valid:
        if not CREDENTIALS_FILE.exists():
            raise FileNotFoundError(
                f"Missing credentials.json at {CREDENTIALS_FILE}\n"
                "Download OAuth client credentials from Google Cloud Console."
            )

        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE),
            SCOPES,
        )
        creds = flow.run_local_server(port=0)

        TOKEN_FILE.write_text(creds.to_json())

    if creds is None:
        raise RuntimeError("Could not create Google credentials.")

    return creds


def get_classroom_service() -> Any:
    creds = get_credentials()
    return build("classroom", "v1", credentials=creds)


def normalize_type(raw_type: str) -> str:
    value = (raw_type or "").strip().upper()
    allowed = {"QUESTION", "ASSIGNMENT", "MATERIAL"}
    if value not in allowed:
        raise ValueError(f"Invalid type '{raw_type}'. Must be one of: {', '.join(sorted(allowed))}")
    return value


def read_scenarios(csv_path: str) -> List[Dict[str, str]]:
    path = BASE_DIR / csv_path
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    rows = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"title", "description", "type"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(
                f"CSV must contain these headers: {', '.join(sorted(required))}"
            )

        for row in reader:
            if not row.get("title") or not row.get("description") or not row.get("type"):
                continue
            rows.append(row)

    if not rows:
        raise ValueError("No usable scenario rows found in CSV.")
    return rows


def pick_next_scenario(csv_path: str) -> Dict[str, str]:
    path = BASE_DIR / csv_path
    rows = read_scenarios(csv_path)
    scenario = rows[0]
    rotated = rows[1:] + [scenario]

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rotated)

    return scenario


def append_generated_scenario_record(
    record: Dict[str, Any],
    output_path: Path = GENERATED_SCENARIOS_FILE,
) -> None:
    if output_path.exists():
        payload = json.loads(output_path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            records = payload.get("records", [])
        elif isinstance(payload, list):
            records = payload
            payload = {}
        else:
            records = []
            payload = {}
    else:
        payload = {}
        records = []

    if not isinstance(records, list):
        records = []

    records.append(record)
    payload["generated_at"] = payload.get("generated_at") or datetime.now().isoformat(timespec="seconds")
    payload["records"] = records
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def list_courses(service: Any) -> List[Dict[str, Any]]:
    courses: List[Dict[str, Any]] = []
    page_token = None

    while True:
        response = (
            service.courses()
            .list(pageToken=page_token, courseStates=["ACTIVE"])
            .execute()
        )
        courses.extend(response.get("courses", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return courses


def print_courses(courses: List[Dict[str, Any]]) -> None:
    if not courses:
        print("No active courses found.")
        return

    print("\nActive Google Classroom courses:\n")
    for c in courses:
        print(f"- Name: {c.get('name')}")
        print(f"  ID:   {c.get('id')}")
        print(f"  Section: {c.get('section', '')}")
        print(f"  Room:    {c.get('room', '')}")
        print("")


def build_materials(link_url: Optional[str], link_title: Optional[str]) -> List[Dict[str, Any]]:
    if not link_url:
        return []

    return [
        {
            "link": {
                "url": link_url,
                "title": link_title or link_url,
            }
        }
    ]


def create_material_post(
    service: Any,
    course_id: str,
    title: str,
    description: str,
    topic_id: Optional[str] = None,
    link_url: Optional[str] = None,
    link_title: Optional[str] = None,
) -> Dict[str, Any]:
    body: Dict[str, Any] = {
        "title": title,
        "description": description,
        "state": POST_STATE,
    }

    materials = build_materials(link_url, link_title)
    if materials:
        body["materials"] = materials

    if topic_id:
        body["topicId"] = topic_id

    return (
        service.courses()
        .courseWorkMaterials()
        .create(courseId=course_id, body=body)
        .execute()
    )


def create_question_post(
    service: Any,
    course_id: str,
    title: str,
    description: str,
    topic_id: Optional[str] = None,
    points: int = 100,
    link_url: Optional[str] = None,
    link_title: Optional[str] = None,
) -> Dict[str, Any]:
    body: Dict[str, Any] = {
        "title": title,
        "description": description,
        "workType": "SHORT_ANSWER_QUESTION",
        "state": POST_STATE,
        "maxPoints": points,
    }

    materials = build_materials(link_url, link_title)
    if materials:
        body["materials"] = materials

    if topic_id:
        body["topicId"] = topic_id

    return (
        service.courses()
        .courseWork()
        .create(courseId=course_id, body=body)
        .execute()
    )


def create_assignment_post(
    service: Any,
    course_id: str,
    title: str,
    description: str,
    topic_id: Optional[str] = None,
    points: int = 100,
    link_url: Optional[str] = None,
    link_title: Optional[str] = None,
) -> Dict[str, Any]:
    body: Dict[str, Any] = {
        "title": title,
        "description": description,
        "workType": "ASSIGNMENT",
        "state": POST_STATE,
        "maxPoints": points,
    }

    materials = build_materials(link_url, link_title)
    if materials:
        body["materials"] = materials

    if topic_id:
        body["topicId"] = topic_id

    return (
        service.courses()
        .courseWork()
        .create(courseId=course_id, body=body)
        .execute()
    )


def create_post(
    service: Any,
    course_id: str,
    scenario_type: str,
    title: str,
    description: str,
    topic_id: Optional[str] = None,
    points: int = 100,
    link_url: Optional[str] = None,
    link_title: Optional[str] = None,
) -> Dict[str, Any]:
    scenario_type = normalize_type(scenario_type)

    if scenario_type == "MATERIAL":
        return create_material_post(
            service=service,
            course_id=course_id,
            title=title,
            description=description,
            topic_id=topic_id,
            link_url=link_url,
            link_title=link_title,
        )

    if scenario_type == "QUESTION":
        return create_question_post(
            service=service,
            course_id=course_id,
            title=title,
            description=description,
            topic_id=topic_id,
            points=points,
            link_url=link_url,
            link_title=link_title,
        )

    if scenario_type == "ASSIGNMENT":
        return create_assignment_post(
            service=service,
            course_id=course_id,
            title=title,
            description=description,
            topic_id=topic_id,
            points=points,
            link_url=link_url,
            link_title=link_title,
        )

    raise ValueError(f"Unsupported scenario type: {scenario_type}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Post football scenarios to Google Classroom."
    )

    parser.add_argument(
        "--list-courses",
        action="store_true",
        help="List active Google Classroom courses available to this account.",
    )

    parser.add_argument(
        "--course-id",
        default=DEFAULT_COURSE_ID,
        help="Google Classroom course ID. Falls back to DEFAULT_COURSE_ID in .env.",
    )

    parser.add_argument(
        "--topic-id",
        default=DEFAULT_TOPIC_ID,
        help="Optional topic ID in the course.",
    )

    parser.add_argument(
        "--type",
        choices=["QUESTION", "ASSIGNMENT", "MATERIAL"],
        help="Post type.",
    )

    parser.add_argument(
        "--title",
        help="Title of the post.",
    )

    parser.add_argument(
        "--description",
        help="Description/body of the post.",
    )

    parser.add_argument(
        "--points",
        type=int,
        default=100,
        help="Max points for QUESTION or ASSIGNMENT. Default: 100",
    )

    parser.add_argument(
        "--csv",
        default=SCENARIOS_CSV,
        help="CSV file path for scenario rotation. Default comes from .env",
    )

    parser.add_argument(
        "--use-next-from-csv",
        action="store_true",
        help="Take the next scenario from the CSV and rotate it to the bottom.",
    )

    parser.add_argument(
        "--use-generated-scenario",
        action="store_true",
        help="Generate a smart football scenario instead of reading from CSV.",
    )

    parser.add_argument(
        "--position",
        default="QB",
        choices=["QB", "WR", "RB", "OL", "TEAM"],
        help="Position group for generated scenario language. Default: QB",
    )

    parser.add_argument(
        "--link-url",
        help="Optional link to attach to the post.",
    )

    parser.add_argument(
        "--link-title",
        help="Optional title for attached link.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()
    generated: Optional[Dict[str, Any]] = None

    try:
        service = get_classroom_service()

        if args.list_courses:
            courses = list_courses(service)
            print_courses(courses)
            return

        if not args.course_id:
            raise ValueError(
                "Missing course ID. Use --course-id or set DEFAULT_COURSE_ID in .env"
            )

        if args.use_generated_scenario:
            generated = generate_scenario_record(position=args.position)
            scenario_type = "QUESTION"
            title = str(generated["title"])
            description = str(generated["description"])
            points = args.points

        elif args.use_next_from_csv:
            scenario = pick_next_scenario(args.csv)
            scenario_type = normalize_type(scenario.get("type", "QUESTION"))
            title = scenario["title"].strip()
            description = scenario["description"].strip()
            points = int((scenario.get("points") or "100").strip())

        else:
            if not args.type or not args.title or not args.description:
                raise ValueError(
                    "For manual posting, provide --type, --title, and --description.\n"
                    "Or use --use-generated-scenario or --use-next-from-csv."
                )
            scenario_type = normalize_type(args.type)
            title = args.title.strip()
            description = args.description.strip()
            points = args.points

        created = create_post(
            service=service,
            course_id=args.course_id,
            scenario_type=scenario_type,
            title=title,
            description=description,
            topic_id=args.topic_id or None,
            points=points,
            link_url=args.link_url,
            link_title=args.link_title,
        )

        post_id = str(created.get("id", "N/A"))
        alt_link = str(created.get("alternateLink", "") or "")

        if args.use_generated_scenario and generated is not None:
            generated["course_id"] = args.course_id
            generated["topic_id"] = args.topic_id or None
            generated["post_id"] = post_id
            generated["alternate_link"] = alt_link
            append_generated_scenario_record(generated)

        print("\n✅ Successfully created Google Classroom post")
        print(f"Type:   {scenario_type}")
        print(f"Title:  {title}")
        if args.use_generated_scenario and generated is not None:
            print(f"Scenario ID: {generated['scenario_id']}")
        print(f"Post ID: {post_id}")
        if alt_link:
            print(f"Link:   {alt_link}")

    except HttpError as e:
        print("\n❌ Google API error")
        try:
            error_json = json.loads(e.content.decode("utf-8"))
            print(json.dumps(error_json, indent=2))
        except Exception:
            print(str(e))
        sys.exit(1)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
