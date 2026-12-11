"""Run development and held-out public tool-discovery benchmarks."""

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from tool_hub.benchmark import evaluate
from tool_hub.catalog import build_registry


# These are the earlier development cases; ranking heuristics were tuned while
# reviewing their failures, so they are not reported as held-out evidence.
DEVELOPMENT_QUERIES = [
    ("find a school document about attendance", "search_documents"),
    ("look up a school handbook rule", "search_policies"),
    ("check the class timetable", "get_course_schedule"),
    ("show student progress", "get_student_progress"),
    ("create a staff meeting on the calendar", "create_calendar_event"),
    ("send a message to a parent", "send_message"),
    ("search documents for lab safety", "search_documents"),
    ("find the late work policy", "search_policies"),
    ("when is the next science class", "get_course_schedule"),
    ("look at learner grades", "get_student_progress"),
    ("add a meeting to the calendar", "create_calendar_event"),
    ("email a reminder to a parent", "send_message"),
    ("find a worksheet in school files", "search_documents"),
    ("look for an appointment in calendar", "search_calendar"),
    ("show the lesson schedule", "get_course_schedule"),
    ("read a learner report", "get_student_progress"),
    ("schedule an appointment with a parent", "create_calendar_event"),
    ("write a message to the science teacher", "send_message"),
    ("send a message to my teacher", "send_message"),
    ("reset student passwords", None),
]

# Disjoint frozen cases, including paraphrases of workflows in the public
# request. The held-out labels are not external acceptance evidence.
HELD_OUT_QUERIES = [
    ("find open tickets assigned to me across repositories", "search_issues"),
    ("read the changed files, review notes and diff for a pull request", "get_pull_request"),
    ("download the output logs from the failed workflow job", "download_job_logs"),
    ("show failed CI workflow executions for this repository", "get_workflow_runs"),
    ("check whether the repository has leaked secret alerts", "list_security_alerts"),
    ("put this pull request onto the project board", "add_project_item"),
    ("open a new repository issue describing the bug", "create_issue"),
    ("change the issue state and update its title", "update_issue"),
    ("search source files for the authentication handler", "find_code"),
    ("show repositories available in the organization", "list_repositories"),
]


def build_client_registry():
    """Return the complete approved 25-tool coursework catalog."""
    return build_registry()


def main() -> None:
    """Run both sets and save their per-query results separately."""
    registry = build_client_registry()
    report = {
        "public_requirement": "github/github-mcp-server#2996",
        "development": evaluate(
            registry, role="admin", queries=DEVELOPMENT_QUERIES
        ),
        "held_out": evaluate(
            registry, role="admin", queries=HELD_OUT_QUERIES
        ),
    }

    report_path = Path(__file__).with_name("benchmark.json")
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    summary = {
        key: {
            metric: value
            for metric, value in result.items()
            if metric != "rows"
        } if isinstance(result, dict) else result
        for key, result in report.items()
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Detailed cases saved to {report_path.name}")


if __name__ == "__main__":
    main()
