"""Read a small, explicit queue. No workspace scan, background jobs or writes."""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
import sys

from check_blueprint import (ROOT, read_json, requirements_sha256, resolve_under,
                             sha256, validate_assignment)


def label(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError("Expected a nonempty single-line label")
    return value.strip()


def linked_file(root, value):
    path = resolve_under(root, value)
    if not path.is_file():
        raise ValueError("Missing local reference")
    return path


def record(root, value, kind):
    obj = read_json(linked_file(root, value))
    if obj.get("kind") != kind or obj.get("schema_version") != "1.0":
        raise ValueError("Unexpected record format")
    return obj


def check_handoff(folder, item, task):
    note = record(folder, item["handoff"], "handoff")
    history = record(folder, item["events"], "event_log")
    if (note.get("task_id") != task["id"] or history.get("task_id") != task["id"]
            or note.get("course_id") != task["course_id"]
            or history.get("course_id") != task["course_id"]):
        raise ValueError("Handoff or history belongs to another task")
    if note.get("task_sha256") != requirements_sha256(task):
        raise ValueError("Task changed since handoff")
    if note.get("events_sha256") != requirements_sha256(history):
        raise ValueError("History changed since handoff")
    events = history["events"]
    if not isinstance(events, list) or not events:
        raise ValueError("Expected events")
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("Malformed event")
        label(event["action"])
        label(event["observation"])
        linked_file(folder, event["evidence"])
    # A handoff can describe the last check. It never supplies a task status.
    return label(note["last_check"])


def project_item(root, item, as_of):
    if not isinstance(item, dict):
        raise ValueError("Expected a queue entry")
    path = linked_file(root, item["context"])
    task = read_json(path)
    if validate_assignment(task, path.parent):
        raise ValueError("Review task state, selected files and evidence")
    for source in task["sources"]:
        if not isinstance(source, dict):
            raise ValueError("Expected a source reference")
        if source.get("type") == "local":
            source_path = linked_file(path.parent, source["path"])
            if source.get("sha256") != sha256(source_path):
                raise ValueError("Source changed. Review requirements again.")
    if ("handoff" in item) != ("events" in item):
        raise ValueError("Supply both handoff and events")
    last = check_handoff(path.parent, item, task) if "handoff" in item else None
    deadline = task.get("due_on")
    timing = "unscheduled"
    if deadline is not None:
        due = date.fromisoformat(label(deadline))
        timing = "overdue" if due < as_of else "today" if due == as_of else "upcoming"
    if task["status"] in ("submitted", "archived"):
        timing = "closed"
    return {
        "task": label(task["course_id"]) + "/" + label(task["id"]),
        "state": task["status"],
        "due_on": deadline,
        "timing": timing,
        "next": label(task["next_actions"][0]) if task["next_actions"] else None,
        "last_check": last,
        "context": item["context"],
    }


def build_queue(root, as_of=None):
    index = record(root, "operations/queue.json", "work_queue")
    if not isinstance(index["items"], list):
        raise ValueError("Expected queue entries")
    day = as_of or date.fromisoformat(index["as_of"])
    rows, seen = [], set()
    for position, item in enumerate(index["items"], 1):
        try:
            row = project_item(root, item, day)
            if row["task"] in seen:
                raise ValueError("Duplicate task")
            seen.add(row["task"])
            rows.append(row)
        except (KeyError, TypeError, ValueError, OSError, UnicodeError):
            # Keep other tasks usable without printing private fields from a bad record.
            rows.append({"entry": position, "state": "recheck"})
    return {"as_of": day.isoformat(), "items": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "examples",
                        help="An explicit local example root, containing operations/queue.json")
    parser.add_argument("--as-of", type=date.fromisoformat, help="Override the example date (YYYY-MM-DD)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = build_queue(args.root.resolve(), args.as_of)
    except (KeyError, TypeError, ValueError, OSError):
        print("Cannot read the queue index. Check its path, date and format.", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("Work queue as of", result["as_of"])
        for row in result["items"]:
            if row["state"] == "recheck":
                print("RECHECK entry", row["entry"], "- inspect the task and its references")
                continue
            print(f'{row["task"]} | {row["state"]} | {row["timing"]}')
            if row["last_check"]:
                print("  Last check:", row["last_check"])
            print("  Next:", row["next"] or "No action recorded")
    return int(any(r["state"] == "recheck" for r in result["items"]))


if __name__ == "__main__":
    sys.exit(main())
